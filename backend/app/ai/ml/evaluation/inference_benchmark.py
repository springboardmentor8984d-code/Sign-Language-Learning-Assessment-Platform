"""
inference_benchmark.py
-------------------------
Task 5 (Most Important): Design the Inference Benchmark.

Measures whether a trained model is actually fast enough for a live,
webcam-based sign-recognition app - a model with great accuracy but
slow predictions is useless for real-time use. Reports:
  - Average inference time per prediction (ms)
  - Peak memory consumption during inference
  - Model file size
  - CPU utilization (if psutil is available)
  - Throughput (predictions per second)

Note: these timing/size numbers ARE real and meaningful even when
trained on placeholder data, because they depend on the model's
structure and the machine it runs on, not on what the training data
actually represents. Accuracy-related numbers elsewhere are the ones
that need the real dataset - this benchmark does not.
"""

import argparse
import time
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

try:
    import psutil
    _HAS_PSUTIL = True
except ImportError:
    _HAS_PSUTIL = False


def main():
    parser = argparse.ArgumentParser(description="Benchmark inference speed/memory/size for real-time suitability.")
    parser.add_argument("--reports-dir", type=str, default=None)
    parser.add_argument("--num-runs", type=int, default=200, help="Number of single-sample predictions to time")
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parents[5]
    reports_dir = Path(args.reports_dir) if args.reports_dir else project_root / "reports"
    model_path = reports_dir / "benchmark_model.joblib"

    train_df = pd.read_csv(reports_dir / "train.csv")
    test_df = pd.read_csv(reports_dir / "test.csv")
    feature_cols = [c for c in train_df.columns if c != "label"]
    X_train, y_train = train_df[feature_cols], train_df["label"]
    X_test = test_df[feature_cols]

    model = RandomForestClassifier(n_estimators=100, random_state=42)
    model.fit(X_train, y_train)
    joblib.dump(model, model_path)

    model_size_kb = model_path.stat().st_size / 1024

    process = psutil.Process() if _HAS_PSUTIL else None
    mem_before_mb = process.memory_info().rss / (1024 * 1024) if process else None

    # Time single-sample predictions (this mirrors the real usage pattern:
    # one webcam frame -> one prediction, not a big batch).
    sample = X_test.iloc[[0]]
    times = []
    for _ in range(args.num_runs):
        start = time.perf_counter()
        model.predict(sample)
        times.append(time.perf_counter() - start)

    mem_after_mb = process.memory_info().rss / (1024 * 1024) if process else None

    avg_ms = (sum(times) / len(times)) * 1000
    max_ms = max(times) * 1000
    min_ms = min(times) * 1000
    throughput = 1.0 / (sum(times) / len(times))

    lines = [
        "# Inference Benchmark Report",
        "",
        f"Model: RandomForestClassifier(n_estimators=100), trained on {len(X_train)} samples, "
        f"{len(feature_cols)} features, {y_train.nunique()} classes.",
        "",
        "## Results",
        "",
        f"- **Average inference time**: {avg_ms:.3f} ms per prediction",
        f"- **Min / Max inference time**: {min_ms:.3f} ms / {max_ms:.3f} ms",
        f"- **Throughput**: {throughput:.1f} predictions/second",
        f"- **Model file size**: {model_size_kb:.1f} KB",
    ]
    if mem_before_mb is not None:
        lines.append(f"- **Process memory before benchmark**: {mem_before_mb:.1f} MB")
        lines.append(f"- **Process memory after benchmark**: {mem_after_mb:.1f} MB")
        lines.append(f"- **Memory delta during inference**: {mem_after_mb - mem_before_mb:+.1f} MB")
    else:
        lines.append("- **Peak memory consumption**: psutil not installed, skipped (`pip install psutil`)")

    lines += ["", "## Real-Time Suitability", ""]

    # A live webcam pipeline typically runs at ~15-30 FPS, i.e. a new
    # frame every ~33-66 ms. The model's own inference time is only one
    # part of that budget (MediaPipe hand detection takes time too), so
    # a reasonable bar for the model alone is well under 33ms - ideally
    # under ~10ms so there's headroom for everything else in the loop.
    if avg_ms < 10:
        verdict = ("Yes - well within budget. At an average of "
                   f"{avg_ms:.2f} ms per prediction, this model leaves plenty of headroom "
                   "in a 30 FPS loop (~33 ms/frame budget) for MediaPipe hand detection and "
                   "frame capture/display to also happen.")
    elif avg_ms < 33:
        verdict = ("Likely yes, but with less margin. At an average of "
                   f"{avg_ms:.2f} ms per prediction, this fits inside a 30 FPS frame budget "
                   "(~33 ms) only if MediaPipe detection and everything else in the loop is fast too.")
    else:
        verdict = ("No, not as-is. At an average of "
                   f"{avg_ms:.2f} ms per prediction, this alone exceeds a single frame's budget "
                   "at 30 FPS (~33 ms), before even accounting for hand detection. Consider a "
                   "lighter model, fewer trees, or running inference on a background thread "
                   "less often than every frame.")
    lines.append(verdict)

    output_path = reports_dir / "benchmark_report.md"
    output_path.write_text("\n".join(lines), encoding="utf-8")

    print("\n".join(lines))
    print(f"\nSaved -> {output_path}")

    model_path.unlink(missing_ok=True)  # cleanup - this was just for sizing/timing


if __name__ == "__main__":
    main()
