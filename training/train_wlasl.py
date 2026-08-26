"""
train_wlasl.py

Trains an LSTM classifier on the REAL landmark sequences extracted by
extract_landmarks.py (processed/wlasl/landmarks_manifest.csv).

Dataset reality check: only ~194 training videos across 20 classes
(~9-10 per class average). That's small, so:
  - the model itself is kept deliberately small (single-layer LSTM,
    dropout) to reduce overfitting risk
  - training-time augmentation (small coordinate jitter + frame
    dropout/resample) is applied to the sequences
  - we track val loss for early stopping rather than just running a
    fixed epoch count, since with this little data validation loss can
    start rising quickly once the model starts memorizing

Usage:
    python training\\train_wlasl.py
"""

import csv
import json
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# ---- PATHS ---------------------------------------------------------------
PROJECT_ROOT = Path(r"C:\Users\Hi\Desktop\SignLanguagePlatform2")
PROCESSED_DIR = PROJECT_ROOT / "processed" / "wlasl"
MODELS_DIR = PROJECT_ROOT / "models" / "wlasl"
LANDMARKS_MANIFEST = PROCESSED_DIR / "landmarks_manifest.csv"
CLASS_NAMES_PATH = PROCESSED_DIR / "class_names.json"
# ---------------------------------------------------------------------------

SEQUENCE_LENGTH = 30
FEATURE_DIM = 225  # pose(99) + left_hand(63) + right_hand(63), matches extract_landmarks.py
HIDDEN_SIZE = 96
NUM_LSTM_LAYERS = 1
DROPOUT = 0.4

BATCH_SIZE = 8
MAX_EPOCHS = 150
LR = 1e-3
WEIGHT_DECAY = 1e-4
EARLY_STOP_PATIENCE = 20

# Augmentation (train split only)
COORD_NOISE_STD = 0.01
FRAME_DROPOUT_PROB = 0.15


class LandmarkSequenceDataset(Dataset):
    def __init__(self, rows, class_to_idx, augment: bool):
        self.rows = rows
        self.class_to_idx = class_to_idx
        self.augment = augment

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, idx):
        row = self.rows[idx]
        seq = np.load(row["landmark_path"]).astype(np.float32)  # (30, 225)

        if self.augment:
            seq = self._augment(seq)

        label = self.class_to_idx[row["gloss"]]
        return torch.from_numpy(seq), label

    def _augment(self, seq: np.ndarray) -> np.ndarray:
        seq = seq.copy()

        noise = np.random.normal(0, COORD_NOISE_STD, seq.shape).astype(np.float32)
        nonzero_mask = (seq != 0)
        seq = seq + noise * nonzero_mask

        n = seq.shape[0]
        for i in range(n):
            if np.random.random() < FRAME_DROPOUT_PROB:
                neighbor = min(n - 1, max(0, i + np.random.choice([-1, 1])))
                seq[i] = seq[neighbor]

        return seq


class LandmarkLSTM(nn.Module):
    def __init__(self, input_size, hidden_size, num_layers, num_classes, dropout):
        super().__init__()
        self.lstm = nn.LSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=0.0,
        )
        self.dropout = nn.Dropout(dropout)
        self.classifier = nn.Linear(hidden_size, num_classes)

    def forward(self, x):
        _, (h_n, _) = self.lstm(x)
        last_hidden = h_n[-1]
        out = self.dropout(last_hidden)
        return self.classifier(out)


def load_manifest_rows(split):
    with open(LANDMARKS_MANIFEST, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return [row for row in reader if row["split"] == split]


def run_epoch(model, loader, criterion, optimizer, device, train: bool):
    model.train() if train else model.eval()
    total_loss, correct, total = 0.0, 0, 0
    context = torch.enable_grad() if train else torch.no_grad()

    with context:
        for seqs, labels in loader:
            seqs, labels = seqs.to(device), labels.to(device)
            if train:
                optimizer.zero_grad()
            outputs = model(seqs)
            loss = criterion(outputs, labels)
            if train:
                loss.backward()
                optimizer.step()

            total_loss += loss.item() * seqs.size(0)
            preds = outputs.argmax(dim=1)
            correct += (preds == labels).sum().item()
            total += labels.size(0)

    return total_loss / total, correct / total


def plot_curve(values, title, ylabel, out_path):
    plt.figure(figsize=(6, 4))
    plt.plot(range(1, len(values) + 1), values, marker="o", markersize=3)
    plt.title(title)
    plt.xlabel("Epoch")
    plt.ylabel(ylabel)
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(out_path)
    plt.close()


def main():
    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    if not LANDMARKS_MANIFEST.exists():
        print(f"!! {LANDMARKS_MANIFEST} not found. Run extract_landmarks.py first.")
        return

    with open(CLASS_NAMES_PATH, "r", encoding="utf-8") as f:
        class_names = json.load(f)
    class_to_idx = {name: i for i, name in enumerate(class_names)}
    num_classes = len(class_names)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Device: {device}")
    print(f"Classes ({num_classes}): {class_names}")

    train_rows = load_manifest_rows("train")
    val_rows = load_manifest_rows("val")
    print(f"Train sequences: {len(train_rows)}   Val sequences: {len(val_rows)}")

    train_ds = LandmarkSequenceDataset(train_rows, class_to_idx, augment=True)
    val_ds = LandmarkSequenceDataset(val_rows, class_to_idx, augment=False)

    train_loader = DataLoader(train_ds, batch_size=BATCH_SIZE, shuffle=True)
    val_loader = DataLoader(val_ds, batch_size=BATCH_SIZE, shuffle=False)

    model = LandmarkLSTM(FEATURE_DIM, HIDDEN_SIZE, NUM_LSTM_LAYERS, num_classes, DROPOUT).to(device)
    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=LR, weight_decay=WEIGHT_DECAY)

    history = {"train_loss": [], "train_acc": [], "val_loss": [], "val_acc": []}
    best_val_loss = float("inf")
    best_val_acc = 0.0
    epochs_without_improvement = 0
    best_model_path = MODELS_DIR / "wlasl_model_best.pt"

    print(f"\nTraining (max {MAX_EPOCHS} epochs, early stop patience={EARLY_STOP_PATIENCE})...")
    start = time.time()

    for epoch in range(1, MAX_EPOCHS + 1):
        train_loss, train_acc = run_epoch(model, train_loader, criterion, optimizer, device, train=True)
        val_loss, val_acc = run_epoch(model, val_loader, criterion, optimizer, device, train=False)

        history["train_loss"].append(train_loss)
        history["train_acc"].append(train_acc)
        history["val_loss"].append(val_loss)
        history["val_acc"].append(val_acc)

        improved = val_loss < best_val_loss
        if improved:
            best_val_loss = val_loss
            best_val_acc = val_acc
            epochs_without_improvement = 0
            torch.save({
                "model_state": model.state_dict(),
                "class_names": class_names,
                "sequence_length": SEQUENCE_LENGTH,
                "feature_dim": FEATURE_DIM,
                "hidden_size": HIDDEN_SIZE,
                "num_layers": NUM_LSTM_LAYERS,
            }, best_model_path)
        else:
            epochs_without_improvement += 1

        if epoch % 5 == 0 or epoch == 1 or improved:
            marker = " -> best" if improved else ""
            print(f"  epoch {epoch:3d}/{MAX_EPOCHS}  train_loss={train_loss:.4f} train_acc={train_acc:.4f}  "
                  f"val_loss={val_loss:.4f} val_acc={val_acc:.4f}{marker}")

        if epochs_without_improvement >= EARLY_STOP_PATIENCE:
            print(f"\nEarly stopping at epoch {epoch} (no val improvement for {EARLY_STOP_PATIENCE} epochs)")
            break

    elapsed = time.time() - start

    history_path = MODELS_DIR / "training_history.json"
    with open(history_path, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2)

    plot_curve(history["train_acc"], "WLASL Training Accuracy", "Accuracy", MODELS_DIR / "training_accuracy.png")
    plot_curve(history["val_acc"], "WLASL Validation Accuracy", "Accuracy", MODELS_DIR / "validation_accuracy.png")
    plot_curve(history["train_loss"], "WLASL Training Loss", "Loss", MODELS_DIR / "training_loss.png")
    plot_curve(history["val_loss"], "WLASL Validation Loss", "Loss", MODELS_DIR / "validation_loss.png")

    print("\n" + "=" * 60)
    print("TRAINING COMPLETE")
    print("=" * 60)
    print(f"Best val loss: {best_val_loss:.4f}   Best val accuracy: {best_val_acc:.4f}")
    print(f"Total time: {elapsed:.1f}s")
    print(f"\nSaved: {best_model_path}")
    print(f"Saved: {history_path}")
    print(f"Saved 4 training curve PNGs to {MODELS_DIR}")
    print(f"\nReality check: with ~{len(train_rows)} training videos across {num_classes} classes, "
          f"expect meaningfully lower accuracy than the ASL alphabet model - this is a genuinely "
          f"harder, data-scarce problem, not a bug.")
    print("Next: run training\\evaluate_wlasl.py for precision/recall/F1/confusion matrix on the test set.")


if __name__ == "__main__":
    main()
