"""
error_analysis.py
-------------------
Task 4: Error Analysis.

Trains a Random Forest (the winning classifier from Task 2's
comparison), generates a confusion matrix, finds the top 5 most
confused gesture PAIRS, and writes error_analysis.md documenting
likely causes for each.
"""

import argparse
from pathlib import Path

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import confusion_matrix


POSSIBLE_CAUSES = [
    "Similar finger positions between the two signs",
    "Poor dataset quality (blurry, cropped, or inconsistent images) for one or both classes",
    "Occlusion (fingers hidden behind the palm or each other) in some samples",
    "Incorrect labels in the source dataset",
    "Background noise or inconsistent lighting affecting landmark detection",
]


def top_confused_pairs(cm, labels, top_n=5):
    """Returns the top_n (true_label, predicted_label, count) off-diagonal cells, largest first."""
    pairs = []
    for i, true_label in enumerate(labels):
        for j, pred_label in enumerate(labels):
            if i != j and cm[i][j] > 0:
                pairs.append((true_label, pred_label, int(cm[i][j])))
    pairs.sort(key=lambda p: p[2], reverse=True)
    return pairs[:top_n]


def main():
    parser = argparse.ArgumentParser(description="Confusion matrix + top confused gesture pairs.")
    parser.add_argument("--reports-dir", type=str, default=None)
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parents[5]
    reports_dir = Path(args.reports_dir) if args.reports_dir else project_root / "reports"

    train_df = pd.read_csv(reports_dir / "train.csv")
    test_df = pd.read_csv(reports_dir / "test.csv")
    feature_cols = [c for c in train_df.columns if c != "label"]
    X_train, y_train = train_df[feature_cols], train_df["label"]
    X_test, y_test = test_df[feature_cols], test_df["label"]

    model = RandomForestClassifier(n_estimators=100, random_state=42)
    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)

    labels = sorted(y_test.unique())
    cm = confusion_matrix(y_test, y_pred, labels=labels)

    print("Confusion matrix (rows=true, cols=predicted):")
    print("      " + " ".join(f"{l:>5}" for l in labels))
    for i, label in enumerate(labels):
        print(f"{label:>5} " + " ".join(f"{cm[i][j]:>5}" for j in range(len(labels))))

    confused = top_confused_pairs(cm, labels, top_n=5)

    print("\nTop confused pairs:")
    for true_l, pred_l, count in confused:
        print(f"  {true_l} mistaken for {pred_l}: {count} times")

    md_lines = [
        "# Error Analysis",
        "",
        "## Confusion Matrix",
        "",
        "| True \\ Pred | " + " | ".join(labels) + " |",
        "|---" * (len(labels) + 1) + "|",
    ]
    for i, label in enumerate(labels):
        row = " | ".join(str(cm[i][j]) for j in range(len(labels)))
        md_lines.append(f"| **{label}** | {row} |")

    md_lines += ["", "## Top 5 Most Confused Gesture Pairs", ""]
    if not confused:
        md_lines.append("No confusion found - every test sample was classified correctly on this run. "
                         "This is expected on the current synthetic smoke-test data; rerun this script "
                         "against the real, normalized landmark dataset once it is available to get "
                         "meaningful confusion pairs.")
    else:
        for idx, (true_l, pred_l, count) in enumerate(confused, start=1):
            md_lines.append(f"### {idx}. `{true_l}` mistaken for `{pred_l}` ({count} times)")
            md_lines.append("")
            md_lines.append("Possible reasons to investigate:")
            for cause in POSSIBLE_CAUSES:
                md_lines.append(f"- {cause}")
            md_lines.append("")

    output_path = reports_dir / "error_analysis.md"
    output_path.write_text("\n".join(md_lines), encoding="utf-8")
    print(f"\nSaved -> {output_path}")


if __name__ == "__main__":
    main()
