"""
run_experiment.py
--------------------
Task 1: Experiment Tracking - runner.

Experiment Tracking is the systematic recording of every training run
so results can be reproduced and compared. This script reads an
experiment_config.json (dataset version, feature version, model,
hyperparameters, date, engineer), trains that exact model, and writes
results.json with the metrics - so experiments/experiment_XXX/ becomes
a complete, reproducible record instead of just a folder name.

Usage:
    python run_experiment.py --experiment-dir ../../../../../experiments/experiment_001
"""

import argparse
import json
import time
from pathlib import Path

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

MODEL_REGISTRY = {
    "RandomForestClassifier": RandomForestClassifier,
    "DecisionTreeClassifier": DecisionTreeClassifier,
    "SVC": SVC,
}


def run_experiment(experiment_dir: Path, reports_dir: Path) -> dict:
    config_path = experiment_dir / "experiment_config.json"
    with open(config_path, "r", encoding="utf-8") as f:
        config = json.load(f)

    model_class = MODEL_REGISTRY.get(config["model_used"])
    if model_class is None:
        raise ValueError(f"Unknown model_used '{config['model_used']}'. Known: {list(MODEL_REGISTRY)}")

    train_df = pd.read_csv(reports_dir / "train.csv")
    test_df = pd.read_csv(reports_dir / "test.csv")
    feature_cols = [c for c in train_df.columns if c != "label"]
    X_train, y_train = train_df[feature_cols], train_df["label"]
    X_test, y_test = test_df[feature_cols], test_df["label"]

    model = model_class(**config.get("parameters", {}))

    start = time.perf_counter()
    model.fit(X_train, y_train)
    training_time = time.perf_counter() - start

    y_pred = model.predict(X_test)

    metrics = {
        "training_time_seconds": round(training_time, 4),
        "accuracy": round(accuracy_score(y_test, y_pred), 4),
        "precision": round(precision_score(y_test, y_pred, average="macro", zero_division=0), 4),
        "recall": round(recall_score(y_test, y_pred, average="macro", zero_division=0), 4),
        "f1_score": round(f1_score(y_test, y_pred, average="macro", zero_division=0), 4),
        "train_samples": len(X_train),
        "test_samples": len(X_test),
    }

    results = {
        "experiment_id": config["experiment_id"],
        "config": config,
        "metrics": metrics,
    }

    results_path = experiment_dir / "results.json"
    with open(results_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    return results


def main():
    parser = argparse.ArgumentParser(description="Run an experiment from its experiment_config.json.")
    parser.add_argument("--experiment-dir", type=str, required=False, default=None)
    parser.add_argument("--reports-dir", type=str, default=None)
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parents[5]
    experiment_dir = Path(args.experiment_dir) if args.experiment_dir else project_root / "experiments" / "experiment_001"
    reports_dir = Path(args.reports_dir) if args.reports_dir else project_root / "reports"

    print(f"Running {experiment_dir.name} using config from {experiment_dir / 'experiment_config.json'}")
    results = run_experiment(experiment_dir, reports_dir)

    print("\nResults:")
    for k, v in results["metrics"].items():
        print(f"  {k}: {v}")
    print(f"\nSaved -> {experiment_dir / 'results.json'}")


if __name__ == "__main__":
    main()
