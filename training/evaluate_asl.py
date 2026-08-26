"""
evaluate_asl.py

Evaluates the trained ASL model (models/asl/asl_model_best.pt) on:
  1. The held-out validation manifest (processed/asl/val_manifest.csv)
  2. The REAL official test folder (asl_alphabet_test/, 28 flat images,
     one per class, filenames like "A_test.jpg") as an independent spot check.

Saves:
  models/asl/metrics.json
  models/asl/classification_report.txt
  models/asl/confusion_matrix.png
  models/asl/test_folder_spotcheck.json

Usage:
    python training\\evaluate_asl.py
"""

import csv
import json
from pathlib import Path

import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms, models
from PIL import Image, UnidentifiedImageError

from sklearn.metrics import (
    accuracy_score, precision_recall_fscore_support,
    classification_report, confusion_matrix
)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# ---- PATHS ---------------------------------------------------------------
PROJECT_ROOT = Path(r"C:\Users\Hi\Desktop\SignLanguagePlatform")
PROCESSED_DIR = PROJECT_ROOT / "processed" / "asl"
MODELS_DIR = PROJECT_ROOT / "models" / "asl"
VAL_MANIFEST = PROCESSED_DIR / "val_manifest.csv"
BEST_MODEL_PATH = MODELS_DIR / "asl_model_best.pt"
ASL_ROOT = PROJECT_ROOT / "datasets" / "asl_alphabet" / "ASL_Alphabet_Dataset"
TEST_DIR = ASL_ROOT / "asl_alphabet_test"
# ---------------------------------------------------------------------------

IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]


class ManifestDataset(Dataset):
    def __init__(self, manifest_path, class_to_idx, transform):
        self.rows = []
        with open(manifest_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                self.rows.append((row["filepath"], row["label"]))
        self.class_to_idx = class_to_idx
        self.transform = transform

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, idx):
        path, label = self.rows[idx]
        img = Image.open(path).convert("RGB")
        img = self.transform(img)
        return img, self.class_to_idx[label]


def build_model(num_classes):
    model = models.mobilenet_v3_small(weights=None)
    in_features = model.classifier[-1].in_features
    model.classifier[-1] = nn.Linear(in_features, num_classes)
    return model


def load_model():
    checkpoint = torch.load(BEST_MODEL_PATH, map_location="cpu")
    class_names = checkpoint["class_names"]
    img_size = checkpoint["img_size"]
    model = build_model(len(class_names))
    model.load_state_dict(checkpoint["model_state"])
    model.eval()
    return model, class_names, img_size


def evaluate_val_set(model, class_names, img_size, device):
    print("\n" + "=" * 60)
    print("EVALUATING ON HELD-OUT VALIDATION SET")
    print("=" * 60)

    class_to_idx = {name: i for i, name in enumerate(class_names)}
    transform = transforms.Compose([
        transforms.Resize((img_size, img_size)),
        transforms.ToTensor(),
        transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
    ])

    ds = ManifestDataset(VAL_MANIFEST, class_to_idx, transform)
    loader = DataLoader(ds, batch_size=32, shuffle=False, num_workers=2)
    print(f"Validation samples: {len(ds)}")

    all_preds, all_labels = [], []
    with torch.no_grad():
        for batch_idx, (imgs, labels) in enumerate(loader):
            imgs = imgs.to(device)
            outputs = model(imgs)
            preds = outputs.argmax(dim=1).cpu().numpy()
            all_preds.extend(preds.tolist())
            all_labels.extend(labels.numpy().tolist())
            if (batch_idx + 1) % 50 == 0:
                print(f"  batch {batch_idx + 1}/{len(loader)}")

    accuracy = accuracy_score(all_labels, all_preds)
    precision_macro, recall_macro, f1_macro, _ = precision_recall_fscore_support(
        all_labels, all_preds, average="macro", zero_division=0
    )
    precision_weighted, recall_weighted, f1_weighted, _ = precision_recall_fscore_support(
        all_labels, all_preds, average="weighted", zero_division=0
    )

    report_str = classification_report(
        all_labels, all_preds, target_names=class_names, zero_division=0
    )
    report_dict = classification_report(
        all_labels, all_preds, target_names=class_names, zero_division=0, output_dict=True
    )

    cm = confusion_matrix(all_labels, all_preds)

    print(f"\nAccuracy:            {accuracy:.4f}")
    print(f"Precision (macro):    {precision_macro:.4f}")
    print(f"Recall (macro):       {recall_macro:.4f}")
    print(f"F1 (macro):           {f1_macro:.4f}")
    print(f"Precision (weighted): {precision_weighted:.4f}")
    print(f"Recall (weighted):    {recall_weighted:.4f}")
    print(f"F1 (weighted):        {f1_weighted:.4f}")
    print("\nFull classification report:\n")
    print(report_str)

    # Save confusion matrix plot
    fig, ax = plt.subplots(figsize=(14, 12))
    im = ax.imshow(cm, cmap="Blues")
    ax.set_xticks(range(len(class_names)))
    ax.set_yticks(range(len(class_names)))
    ax.set_xticklabels(class_names, rotation=90, fontsize=8)
    ax.set_yticklabels(class_names, fontsize=8)
    ax.set_xlabel("Predicted")
    ax.set_ylabel("True")
    ax.set_title(f"ASL Confusion Matrix (val accuracy={accuracy:.4f})")
    fig.colorbar(im, ax=ax)
    plt.tight_layout()
    cm_path = MODELS_DIR / "confusion_matrix.png"
    plt.savefig(cm_path, dpi=150)
    plt.close()
    print(f"\nConfusion matrix saved: {cm_path}")

    metrics = {
        "accuracy": accuracy,
        "precision_macro": precision_macro,
        "recall_macro": recall_macro,
        "f1_macro": f1_macro,
        "precision_weighted": precision_weighted,
        "recall_weighted": recall_weighted,
        "f1_weighted": f1_weighted,
        "num_val_samples": len(ds),
        "per_class": report_dict,
    }

    metrics_path = MODELS_DIR / "metrics.json"
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)
    print(f"Metrics saved: {metrics_path}")

    report_path = MODELS_DIR / "classification_report.txt"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report_str)
    print(f"Classification report saved: {report_path}")

    return metrics


def spot_check_real_test_folder(model, class_names, img_size, device):
    print("\n" + "=" * 60)
    print("SPOT-CHECK: REAL OFFICIAL asl_alphabet_test/ FOLDER")
    print("(28 images, one per class, never used in training or validation)")
    print("=" * 60)

    if not TEST_DIR.exists():
        print(f"Test dir not found: {TEST_DIR} - skipping spot check.")
        return None

    class_to_idx = {name: i for i, name in enumerate(class_names)}
    transform = transforms.Compose([
        transforms.Resize((img_size, img_size)),
        transforms.ToTensor(),
        transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
    ])

    results = []
    correct = 0
    total = 0

    for f in sorted(TEST_DIR.iterdir()):
        if not f.is_file() or f.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
            continue
        # filenames look like "A_test.jpg" -> expected label "A"
        expected = f.stem.replace("_test", "").strip()
        if expected not in class_to_idx:
            print(f"  Skipping {f.name}: label '{expected}' not in known classes")
            continue

        try:
            img = Image.open(f).convert("RGB")
        except (UnidentifiedImageError, OSError) as e:
            print(f"  Could not open {f.name}: {e}")
            continue

        tensor = transform(img).unsqueeze(0).to(device)
        with torch.no_grad():
            outputs = model(tensor)
            probs = torch.softmax(outputs, dim=1)[0]
            top5_idx = torch.topk(probs, k=min(5, len(class_names))).indices.tolist()

        pred_idx = top5_idx[0]
        pred_label = class_names[pred_idx]
        confidence = probs[pred_idx].item()
        is_correct = (pred_label == expected)
        correct += int(is_correct)
        total += 1

        top5 = [{"label": class_names[i], "confidence": round(probs[i].item(), 4)} for i in top5_idx]

        result = {
            "file": f.name,
            "expected": expected,
            "predicted": pred_label,
            "confidence": round(confidence, 4),
            "correct": is_correct,
            "top5": top5,
        }
        results.append(result)

        mark = "OK " if is_correct else "XX "
        print(f"  {mark} {f.name:15s} expected={expected:8s} predicted={pred_label:8s} "
              f"confidence={confidence:.4f}")

    spotcheck_acc = correct / total if total else 0.0
    print(f"\nSpot-check accuracy: {correct}/{total} = {spotcheck_acc:.4f}")

    out = {"accuracy": spotcheck_acc, "correct": correct, "total": total, "results": results}
    out_path = MODELS_DIR / "test_folder_spotcheck.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(f"Saved: {out_path}")
    return out


def main():
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Device: {device}")

    if not BEST_MODEL_PATH.exists():
        print(f"!! Model not found at {BEST_MODEL_PATH}")
        print("!! Run training\\train_asl.py first.")
        return

    model, class_names, img_size = load_model()
    model = model.to(device)
    print(f"Loaded model. Classes: {len(class_names)}  Image size: {img_size}")

    evaluate_val_set(model, class_names, img_size, device)
    spot_check_real_test_folder(model, class_names, img_size, device)

    print("\n" + "=" * 60)
    print("EVALUATION COMPLETE")
    print("=" * 60)
    print("All results saved in models/asl/")


if __name__ == "__main__":
    main()
