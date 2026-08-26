"""
train_asl.py

Trains a REAL MobileNetV3-Small transfer-learning classifier on the ASL
Alphabet manifests produced by prepare_asl.py.

Confirmed on this machine: CPU only (no NVIDIA GPU), 7.91 GB RAM.
So: small image size, frozen-backbone warmup phase, then a short fine-tune
phase, modest batch size.

Usage:
    python training\train_asl.py
"""

import csv
import json
import time
from pathlib import Path

import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms, models
from torchvision.models import MobileNet_V3_Small_Weights
from PIL import Image, UnidentifiedImageError

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# ---- PATHS ---------------------------------------------------------------
PROJECT_ROOT = Path(r"C:\Users\Hi\Desktop\SignLanguagePlatform")
PROCESSED_DIR = PROJECT_ROOT / "processed" / "asl"
MODELS_DIR = PROJECT_ROOT / "models" / "asl"
TRAIN_MANIFEST = PROCESSED_DIR / "train_manifest.csv"
VAL_MANIFEST = PROCESSED_DIR / "val_manifest.csv"
CLASS_NAMES_PATH = PROCESSED_DIR / "class_names.json"
# ---------------------------------------------------------------------------

# ---- HYPERPARAMETERS (tuned for CPU / 7.91GB RAM) -------------------------
IMG_SIZE = 96
BATCH_SIZE = 32
NUM_WORKERS = 2          # keep modest given 7.91GB RAM
FROZEN_EPOCHS = 5        # backbone frozen, train classifier head only
FINE_TUNE_EPOCHS = 3     # backbone unfrozen, train everything at low LR
HEAD_LR = 1e-3
FINE_TUNE_LR = 1e-4
LOG_EVERY_N_BATCHES = 50
# ---------------------------------------------------------------------------

IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]


class ManifestDataset(Dataset):
    """Reads (filepath,label) rows from a CSV manifest. Skips unreadable
    images at load time (logs them) instead of crashing the whole run -
    real datasets sometimes have a handful of corrupt files."""

    def __init__(self, manifest_path, class_to_idx, transform):
        self.rows = []
        with open(manifest_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                self.rows.append((row["filepath"], row["label"]))
        self.class_to_idx = class_to_idx
        self.transform = transform
        self.skipped = 0

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, idx):
        path, label = self.rows[idx]
        try:
            img = Image.open(path).convert("RGB")
        except (UnidentifiedImageError, OSError):
            self.skipped += 1
            # fall back to a neighboring sample so a bad file doesn't crash training
            return self.__getitem__((idx + 1) % len(self.rows))
        img = self.transform(img)
        label_idx = self.class_to_idx[label]
        return img, label_idx


def get_device():
    if torch.cuda.is_available():
        device = torch.device("cuda")
        print(f"Device: CUDA ({torch.cuda.get_device_name(0)})")
    else:
        device = torch.device("cpu")
        n_threads = torch.get_num_threads()
        print(f"Device: CPU (torch using {n_threads} threads)")
    return device


def build_model(num_classes):
    weights = MobileNet_V3_Small_Weights.DEFAULT
    model = models.mobilenet_v3_small(weights=weights)
    in_features = model.classifier[-1].in_features
    model.classifier[-1] = nn.Linear(in_features, num_classes)
    return model


def set_backbone_trainable(model, trainable: bool):
    for name, param in model.named_parameters():
        if "classifier" not in name:
            param.requires_grad = trainable


def run_epoch(model, loader, criterion, optimizer, device, train: bool):
    model.train() if train else model.eval()
    total_loss = 0.0
    correct = 0
    total = 0
    start = time.time()

    context = torch.enable_grad() if train else torch.no_grad()
    with context:
        for batch_idx, (imgs, labels) in enumerate(loader):
            imgs, labels = imgs.to(device), labels.to(device)

            if train:
                optimizer.zero_grad()

            outputs = model(imgs)
            loss = criterion(outputs, labels)

            if train:
                loss.backward()
                optimizer.step()

            total_loss += loss.item() * imgs.size(0)
            preds = outputs.argmax(dim=1)
            correct += (preds == labels).sum().item()
            total += labels.size(0)

            if train and (batch_idx + 1) % LOG_EVERY_N_BATCHES == 0:
                elapsed = time.time() - start
                print(f"    batch {batch_idx + 1}/{len(loader)}  "
                      f"running_loss={total_loss / total:.4f}  "
                      f"running_acc={correct / total:.4f}  "
                      f"elapsed={elapsed:.1f}s")

    avg_loss = total_loss / total
    avg_acc = correct / total
    return avg_loss, avg_acc


def plot_curve(values, title, ylabel, out_path):
    plt.figure(figsize=(6, 4))
    plt.plot(range(1, len(values) + 1), values, marker="o")
    plt.title(title)
    plt.xlabel("Epoch")
    plt.ylabel(ylabel)
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(out_path)
    plt.close()


def main():
    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    if not TRAIN_MANIFEST.exists() or not VAL_MANIFEST.exists():
        print(f"!! Manifest files not found in {PROCESSED_DIR}")
        print("!! Run preprocessing\\prepare_asl.py first.")
        return

    with open(CLASS_NAMES_PATH, "r", encoding="utf-8") as f:
        class_names = json.load(f)
    class_to_idx = {name: i for i, name in enumerate(class_names)}
    num_classes = len(class_names)
    print(f"Classes ({num_classes}): {class_names}")

    device = get_device()
    torch.manual_seed(42)

    train_transform = transforms.Compose([
        transforms.Resize((IMG_SIZE, IMG_SIZE)),
        transforms.RandomRotation(10),
        transforms.ColorJitter(brightness=0.2, contrast=0.2),
        transforms.ToTensor(),
        transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
    ])
    val_transform = transforms.Compose([
        transforms.Resize((IMG_SIZE, IMG_SIZE)),
        transforms.ToTensor(),
        transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
    ])

    print("\nLoading manifests...")
    train_ds = ManifestDataset(TRAIN_MANIFEST, class_to_idx, train_transform)
    val_ds = ManifestDataset(VAL_MANIFEST, class_to_idx, val_transform)
    print(f"Train samples: {len(train_ds)}   Val samples: {len(val_ds)}")

    train_loader = DataLoader(train_ds, batch_size=BATCH_SIZE, shuffle=True,
                               num_workers=NUM_WORKERS)
    val_loader = DataLoader(val_ds, batch_size=BATCH_SIZE, shuffle=False,
                             num_workers=NUM_WORKERS)

    model = build_model(num_classes).to(device)
    criterion = nn.CrossEntropyLoss()

    history = {"train_loss": [], "train_acc": [], "val_loss": [], "val_acc": [],
               "phase": []}
    best_val_acc = 0.0
    best_model_path = MODELS_DIR / "asl_model_best.pt"
    last_model_path = MODELS_DIR / "asl_model_last.pt"

    # ---------------- PHASE A: frozen backbone, train classifier head ----------------
    print("\n" + "=" * 60)
    print(f"PHASE A - frozen backbone, {FROZEN_EPOCHS} epoch(s), lr={HEAD_LR}")
    print("=" * 60)
    set_backbone_trainable(model, trainable=False)
    optimizer = torch.optim.Adam(
        filter(lambda p: p.requires_grad, model.parameters()), lr=HEAD_LR
    )

    for epoch in range(1, FROZEN_EPOCHS + 1):
        ep_start = time.time()
        print(f"\nEpoch {epoch}/{FROZEN_EPOCHS} (frozen backbone)")
        train_loss, train_acc = run_epoch(model, train_loader, criterion, optimizer, device, train=True)
        val_loss, val_acc = run_epoch(model, val_loader, criterion, optimizer, device, train=False)

        history["train_loss"].append(train_loss)
        history["train_acc"].append(train_acc)
        history["val_loss"].append(val_loss)
        history["val_acc"].append(val_acc)
        history["phase"].append("frozen")

        print(f"  train_loss={train_loss:.4f} train_acc={train_acc:.4f}  "
              f"val_loss={val_loss:.4f} val_acc={val_acc:.4f}  "
              f"({time.time() - ep_start:.1f}s)")

        if val_acc > best_val_acc:
            best_val_acc = val_acc
            torch.save({"model_state": model.state_dict(),
                        "class_names": class_names,
                        "img_size": IMG_SIZE}, best_model_path)
            print(f"  -> new best model saved (val_acc={val_acc:.4f})")

    # ---------------- PHASE B: unfreeze, fine-tune whole network ----------------
    print("\n" + "=" * 60)
    print(f"PHASE B - fine-tuning full network, {FINE_TUNE_EPOCHS} epoch(s), lr={FINE_TUNE_LR}")
    print("=" * 60)
    set_backbone_trainable(model, trainable=True)
    optimizer = torch.optim.Adam(model.parameters(), lr=FINE_TUNE_LR)

    for epoch in range(1, FINE_TUNE_EPOCHS + 1):
        ep_start = time.time()
        print(f"\nEpoch {epoch}/{FINE_TUNE_EPOCHS} (fine-tune)")
        train_loss, train_acc = run_epoch(model, train_loader, criterion, optimizer, device, train=True)
        val_loss, val_acc = run_epoch(model, val_loader, criterion, optimizer, device, train=False)

        history["train_loss"].append(train_loss)
        history["train_acc"].append(train_acc)
        history["val_loss"].append(val_loss)
        history["val_acc"].append(val_acc)
        history["phase"].append("fine_tune")

        print(f"  train_loss={train_loss:.4f} train_acc={train_acc:.4f}  "
              f"val_loss={val_loss:.4f} val_acc={val_acc:.4f}  "
              f"({time.time() - ep_start:.1f}s)")

        if val_acc > best_val_acc:
            best_val_acc = val_acc
            torch.save({"model_state": model.state_dict(),
                        "class_names": class_names,
                        "img_size": IMG_SIZE}, best_model_path)
            print(f"  -> new best model saved (val_acc={val_acc:.4f})")

    torch.save({"model_state": model.state_dict(),
                "class_names": class_names,
                "img_size": IMG_SIZE}, last_model_path)

    # ---------------- Save history + plots ----------------
    history_path = MODELS_DIR / "training_history.json"
    with open(history_path, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2)

    plot_curve(history["train_acc"], "Training Accuracy", "Accuracy", MODELS_DIR / "training_accuracy.png")
    plot_curve(history["val_acc"], "Validation Accuracy", "Accuracy", MODELS_DIR / "validation_accuracy.png")
    plot_curve(history["train_loss"], "Training Loss", "Loss", MODELS_DIR / "training_loss.png")
    plot_curve(history["val_loss"], "Validation Loss", "Loss", MODELS_DIR / "validation_loss.png")

    print("\n" + "=" * 60)
    print("TRAINING COMPLETE")
    print("=" * 60)
    print(f"Best val accuracy: {best_val_acc:.4f}")
    print(f"Skipped/corrupt train images: {train_ds.skipped}")
    print(f"Skipped/corrupt val images:   {val_ds.skipped}")
    print(f"\nSaved:")
    print(f"  {best_model_path}   (best checkpoint - use this for inference)")
    print(f"  {last_model_path}   (final epoch checkpoint)")
    print(f"  {history_path}")
    print(f"  {MODELS_DIR / 'training_accuracy.png'}")
    print(f"  {MODELS_DIR / 'validation_accuracy.png'}")
    print(f"  {MODELS_DIR / 'training_loss.png'}")
    print(f"  {MODELS_DIR / 'validation_loss.png'}")
    print("\nNext: run training\\evaluate_asl.py to get precision/recall/F1/confusion matrix.")


if __name__ == "__main__":
    main()
