"""
evaluate_wlasl.py

Evaluates the trained WLASL LSTM (models/wlasl/wlasl_model_best.pt) on
the REAL held-out test split (processed/wlasl/landmarks_manifest.csv,
split == "test") - 40 real video landmark sequences never used in
training or validation.

Saves:
  models/wlasl/metrics.json
  models/wlasl/classification_report.txt
  models/wlasl/confusion_matrix.png

Usage:
    py -3.13 training\\evaluate_wlasl.py
"""

import csv
import json
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn

from sklearn.metrics import (
    accuracy_score, precision_recall_fscore_support,
    classification_report, confusion_matrix
)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# ---- PATHS ---------------------------------------------------------------
PROJECT_ROOT = Path(r"C:\Users\Hi\Desktop\SignLanguagePlatform2")
PROCESSED_DIR = PROJECT_ROOT / "processed" / "wlasl"
MODELS_DIR = PROJECT_ROOT / "models" / "wlasl"
LANDMARKS_MANIFEST = PROCESSED_DIR / "landmarks_manifest.csv"
BEST_MODEL_PATH = MODELS_DIR / "wlasl_model_best.pt"
# ---------------------------------------------------------------------------


class LandmarkLSTM(nn.Module):
    def __init__(self, input_size, hidden_size, num_layers, num_classes, dropout=0.0):
        super().__init__()
        self.lstm = nn.LSTM(input_size, hidden_size, num_layers, batch_first=True)
        self.dropout = nn.Dropout(dropout)
        self.classifier = nn.Linear(hidden_size, num_classes)

    def forward(self, x):
        _, (h_n, _) = self.lstm(x)
        return self.classifier(self.dropout(h_n[-1]))


def load_model():
    checkpoint = torch.load(str(BEST_MODEL_PATH), map_location="cpu")
    class_names = checkpoint["class_names"]
    model = LandmarkLSTM(
        checkpoint["feature_dim"], checkpoint["hidden_size"],
        checkpoint["num_layers"], len(class_names)
    )
    model.load_state_dict(checkpoint["model_state"])
    model.eval()
    return model, class_names, checkpoint["sequence_length"]


def load_test_rows():
    with open(LANDMARKS_MANIFEST, "r", encoding="utf-8") as f:
        return [row for row in csv.DictReader(f) if row["split"] == "test"]


def main():
    if not BEST_MODEL_PATH.exists():
        print(f"!! {BEST_MODEL_PATH} not found. Run training\\train_wlasl.py first.")
        return

    model, class_names, seq_len = load_model()
    class_to_idx = {name: i for i, name in enumerate(class_names)}
    print(f"Loaded model. Classes: {len(class_names)}  Sequence length: {seq_len}")

    test_rows = load_test_rows()
    print(f"Test sequences: {len(test_rows)}")

    all_preds, all_labels, per_video_results = [], [], []

    with torch.no_grad():
        for row in test_rows:
            seq = np.load(row["landmark_path"]).astype(np.float32)
            tensor = torch.from_numpy(seq).unsqueeze(0)  # (1, seq_len, feature_dim)
            outputs = model(tensor)
            probs = torch.softmax(outputs, dim=1)[0]
            pred_idx = probs.argmax().item()
            true_idx = class_to_idx[row["gloss"]]

            all_preds.append(pred_idx)
            all_labels.append(true_idx)

            top3_idx = torch.topk(probs, k=min(3, len(class_names))).indices.tolist()
            per_video_results.append({
                "video_id": row["video_id"],
                "expected": row["gloss"],
                "predicted": class_names[pred_idx],
                "confidence": round(probs[pred_idx].item(), 4),
                "correct": pred_idx == true_idx,
                "top3": [{"gloss": class_names[i], "confidence": round(probs[i].item(), 4)} for i in top3_idx],
            })

    print("\n" + "=" * 60)
    print("PER-VIDEO RESULTS (real held-out test set)")
    print("=" * 60)
    for r in per_video_results:
        mark = "OK " if r["correct"] else "XX "
        print(f"  {mark} {r['video_id']:10s} expected={r['expected']:15s} "
              f"predicted={r['predicted']:15s} confidence={r['confidence']:.4f}")

    accuracy = accuracy_score(all_labels, all_preds)
    precision, recall, f1, _ = precision_recall_fscore_support(
        all_labels, all_preds, average="macro", zero_division=0
    )
    report_str = classification_report(
        all_labels, all_preds, target_names=class_names, zero_division=0
    )
    report_dict = classification_report(
        all_labels, all_preds, target_names=class_names, zero_division=0, output_dict=True
    )
    cm = confusion_matrix(all_labels, all_preds, labels=list(range(len(class_names))))

    print("\n" + "=" * 60)
    print("AGGREGATE METRICS")
    print("=" * 60)
    print(f"Test accuracy:     {accuracy:.4f}  ({sum(p==l for p,l in zip(all_preds, all_labels))}/{len(all_labels)})")
    print(f"Precision (macro): {precision:.4f}")
    print(f"Recall (macro):    {recall:.4f}")
    print(f"F1 (macro):        {f1:.4f}")
    print(f"\n{report_str}")

    # Which classes are actually working vs not
    print("=" * 60)
    print("PER-CLASS: SOLID vs STRUGGLING")
    print("=" * 60)
    for gloss in class_names:
        d = report_dict.get(gloss, {})
        recall_g = d.get("recall", 0)
        tag = "SOLID" if recall_g >= 0.5 else ("PARTIAL" if recall_g > 0 else "NOT LEARNED")
        print(f"  {gloss:15s} recall={recall_g:.2f}  [{tag}]")

    fig, ax = plt.subplots(figsize=(10, 9))
    im = ax.imshow(cm, cmap="Blues")
    ax.set_xticks(range(len(class_names)))
    ax.set_yticks(range(len(class_names)))
    ax.set_xticklabels(class_names, rotation=90, fontsize=8)
    ax.set_yticklabels(class_names, fontsize=8)
    ax.set_xlabel("Predicted")
    ax.set_ylabel("True")
    ax.set_title(f"WLASL Confusion Matrix (test accuracy={accuracy:.4f}, n={len(all_labels)})")
    fig.colorbar(im, ax=ax)
    plt.tight_layout()
    cm_path = MODELS_DIR / "confusion_matrix.png"
    plt.savefig(cm_path, dpi=150)
    plt.close()

    metrics = {
        "test_accuracy": accuracy,
        "precision_macro": precision,
        "recall_macro": recall,
        "f1_macro": f1,
        "num_test_samples": len(all_labels),
        "per_class": report_dict,
        "per_video_results": per_video_results,
    }
    with open(MODELS_DIR / "metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)
    with open(MODELS_DIR / "classification_report.txt", "w", encoding="utf-8") as f:
        f.write(report_str)

    print(f"\nSaved: {MODELS_DIR / 'metrics.json'}")
    print(f"Saved: {MODELS_DIR / 'classification_report.txt'}")
    print(f"Saved: {cm_path}")


if __name__ == "__main__":
    main()
