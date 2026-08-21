"""
hyperparameter_study.py
--------------------------
Task 3: Hyperparameter Study.

A hyperparameter is a configuration value chosen BEFORE training that
controls how the learning algorithm behaves (as opposed to a
parameter, which the algorithm learns from data). For Random Forest,
n_estimators (number of trees), max_depth, and min_samples_leaf are
all hyperparameters.

This script trains Random Forest with 50, 100, and 200 trees and
reports whether more trees actually help, in terms of training time,
accuracy, and F1 score.
"""

import argparse
import csv
import time
from pathlib import Path

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score


def main():
    parser = argparse.ArgumentParser(description="Hyperparameter study: Random Forest tree count.")
    parser.add_argument("--reports-dir", type=str, default=None)
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parents[5]
    reports_dir = Path(args.reports_dir) if args.reports_dir else project_root / "reports"
    output_csv = Path(args.output) if args.output else reports_dir / "hyperparameter_study.csv"

    train_df = pd.read_csv(reports_dir / "train.csv")
    test_df = pd.read_csv(reports_dir / "test.csv")
    feature_cols = [c for c in train_df.columns if c != "label"]
    X_train, y_train = train_df[feature_cols], train_df["label"]
    X_test, y_test = test_df[feature_cols], test_df["label"]

    tree_counts = [50, 100, 200]
    results = []

    for n_trees in tree_counts:
        model = RandomForestClassifier(n_estimators=n_trees, random_state=42)

        start = time.perf_counter()
        model.fit(X_train, y_train)
        training_time = time.perf_counter() - start

        y_pred = model.predict(X_test)
        accuracy = accuracy_score(y_test, y_pred)
        f1 = f1_score(y_test, y_pred, average="macro", zero_division=0)

        result = {
            "n_estimators": n_trees,
            "training_time_seconds": round(training_time, 4),
            "accuracy": round(accuracy, 4),
            "f1_score": round(f1, 4),
        }
        results.append(result)
        print(f"  {result}")

    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with open(output_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["n_estimators", "training_time_seconds", "accuracy", "f1_score"])
        writer.writeheader()
        writer.writerows(results)

    print(f"\nSaved -> {output_csv}")

    # Simple conclusion logic: did going from 50->200 trees meaningfully improve F1?
    f1_50, f1_200 = results[0]["f1_score"], results[-1]["f1_score"]
    time_50, time_200 = results[0]["training_time_seconds"], results[-1]["training_time_seconds"]
    improvement = f1_200 - f1_50
    print("\nConclusion:")
    if improvement < 0.01:
        print(f"  Going from 50 to 200 trees changed F1 by only {improvement:+.4f}, "
              f"while training time went from {time_50}s to {time_200}s "
              f"({time_200/time_50:.1f}x slower). More trees did NOT meaningfully help here.")
    else:
        print(f"  Going from 50 to 200 trees improved F1 by {improvement:+.4f}, "
              f"at the cost of {time_200/time_50:.1f}x more training time. "
              "Judge whether that tradeoff is worth it for this application.")


if __name__ == "__main__":
    main()
