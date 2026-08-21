"""
compare_classifiers.py
------------------------
Task 2: Compare Three Classifiers.

Trains Random Forest, Decision Tree, and SVM on the exact same
train/test split and produces comparison_report.csv with:
  Algorithm, Training Time, Accuracy, Precision, Recall, F1 Score
"""

import argparse
import csv
import time
from pathlib import Path

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier


def load_split(reports_dir: Path):
    train_df = pd.read_csv(reports_dir / "train.csv")
    test_df = pd.read_csv(reports_dir / "test.csv")
    feature_cols = [c for c in train_df.columns if c != "label"]
    X_train, y_train = train_df[feature_cols], train_df["label"]
    X_test, y_test = test_df[feature_cols], test_df["label"]
    return X_train, y_train, X_test, y_test


def evaluate_model(name, model, X_train, y_train, X_test, y_test):
    start = time.perf_counter()
    model.fit(X_train, y_train)
    training_time = time.perf_counter() - start

    y_pred = model.predict(X_test)

    return {
        "Algorithm": name,
        "Training Time": round(training_time, 4),
        "Accuracy": round(accuracy_score(y_test, y_pred), 4),
        "Precision": round(precision_score(y_test, y_pred, average="macro", zero_division=0), 4),
        "Recall": round(recall_score(y_test, y_pred, average="macro", zero_division=0), 4),
        "F1 Score": round(f1_score(y_test, y_pred, average="macro", zero_division=0), 4),
    }, model


def main():
    parser = argparse.ArgumentParser(description="Compare Random Forest, Decision Tree, and SVM.")
    parser.add_argument("--reports-dir", type=str, default=None)
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parents[5]
    reports_dir = Path(args.reports_dir) if args.reports_dir else project_root / "reports"
    output_csv = Path(args.output) if args.output else reports_dir / "comparison_report.csv"

    X_train, y_train, X_test, y_test = load_split(reports_dir)
    print(f"Train: {len(X_train)} samples | Test: {len(X_test)} samples | Classes: {sorted(y_train.unique())}\n")

    models = {
        "Random Forest": RandomForestClassifier(n_estimators=100, random_state=42),
        "Decision Tree": DecisionTreeClassifier(random_state=42),
        "Support Vector Machine": SVC(kernel="rbf", random_state=42),
    }

    results = []
    for name, model in models.items():
        print(f"Training {name}...")
        metrics, _ = evaluate_model(name, model, X_train, y_train, X_test, y_test)
        results.append(metrics)
        print(f"  {metrics}")

    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with open(output_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["Algorithm", "Training Time", "Accuracy", "Precision", "Recall", "F1 Score"])
        writer.writeheader()
        writer.writerows(results)

    print(f"\nSaved -> {output_csv}")
    best = max(results, key=lambda r: r["F1 Score"])
    print(f"Best F1 Score: {best['Algorithm']} ({best['F1 Score']})")


if __name__ == "__main__":
    main()
