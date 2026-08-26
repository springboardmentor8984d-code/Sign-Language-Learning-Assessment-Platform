"""
select_deployable_classes.py

Reads models/wlasl/metrics.json (from evaluate_wlasl.py) and writes
processed/wlasl/deployable_classes.json - the glosses that tested SOLID
(recall >= 0.5 on the real held-out test set). Only these are exposed
in the Practice UI. The model still technically outputs all 20 classes
internally, but the frontend will only let users practice/select from
this deployable list, since presenting a class the model hasn't
actually learned would show confidently wrong results to a learner.

Usage:
    py -3.13 preprocessing\\select_deployable_classes.py
"""

import json
from pathlib import Path

PROJECT_ROOT = Path(r"C:\Users\Hi\Desktop\SignLanguagePlatform2")
METRICS_PATH = PROJECT_ROOT / "models" / "wlasl" / "metrics.json"
OUT_PATH = PROJECT_ROOT / "processed" / "wlasl" / "deployable_classes.json"

RECALL_THRESHOLD = 0.5


def main():
    if not METRICS_PATH.exists():
        print(f"!! {METRICS_PATH} not found. Run evaluate_wlasl.py first.")
        return

    with open(METRICS_PATH, "r", encoding="utf-8") as f:
        metrics = json.load(f)

    per_class = metrics["per_class"]
    deployable = []
    excluded = []

    for gloss, stats in per_class.items():
        if gloss in ("accuracy", "macro avg", "weighted avg"):
            continue
        recall = stats.get("recall", 0)
        if recall >= RECALL_THRESHOLD:
            deployable.append({"gloss": gloss, "recall": recall, "precision": stats.get("precision", 0)})
        else:
            excluded.append({"gloss": gloss, "recall": recall})

    deployable.sort(key=lambda x: -x["recall"])

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump({
            "recall_threshold": RECALL_THRESHOLD,
            "deployable_classes": [d["gloss"] for d in deployable],
            "deployable_detail": deployable,
            "excluded_classes": [e["gloss"] for e in excluded],
        }, f, indent=2)

    print(f"Deployable (recall >= {RECALL_THRESHOLD}): {len(deployable)}")
    for d in deployable:
        print(f"  {d['gloss']:15s} recall={d['recall']:.2f} precision={d['precision']:.2f}")
    print(f"\nExcluded: {len(excluded)}")
    for e in excluded:
        print(f"  {e['gloss']:15s} recall={e['recall']:.2f}")
    print(f"\nWritten: {OUT_PATH}")


if __name__ == "__main__":
    main()
