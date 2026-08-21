"""
split_dataset.py
------------------
Task 2: Split the Dataset.

Reads reports/normalized_landmarks.csv and produces train.csv,
validation.csv, test.csv using a STRATIFIED split, so every gesture
class is proportionally represented in each split (important - a
random split could leave a rare class entirely out of the test set).

Default ratios: 70% train / 15% validation / 15% test.
"""

import argparse
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split


def stratified_split(df: pd.DataFrame, train_size=0.70, val_size=0.15, test_size=0.15, random_state=42):
    assert abs(train_size + val_size + test_size - 1.0) < 1e-6, "Split ratios must sum to 1.0"

    train_df, temp_df = train_test_split(
        df, train_size=train_size, stratify=df["label"], random_state=random_state
    )
    # temp_df now holds val+test; split it proportionally between them
    relative_val_size = val_size / (val_size + test_size)
    val_df, test_df = train_test_split(
        temp_df, train_size=relative_val_size, stratify=temp_df["label"], random_state=random_state
    )
    return train_df, val_df, test_df


def verify_distribution(name: str, full_df: pd.DataFrame, split_df: pd.DataFrame):
    full_pct = full_df["label"].value_counts(normalize=True).sort_index()
    split_pct = split_df["label"].value_counts(normalize=True).sort_index()
    print(f"\n{name} ({len(split_df)} rows) - class proportions vs full dataset:")
    for label in full_pct.index:
        f = full_pct.get(label, 0) * 100
        s = split_pct.get(label, 0) * 100
        print(f"  {label:<6} full={f:5.1f}%   {name.lower()}={s:5.1f}%")


def main():
    parser = argparse.ArgumentParser(description="Stratified train/validation/test split of normalized_landmarks.csv.")
    parser.add_argument("--input", type=str, default=None)
    parser.add_argument("--output-dir", type=str, default=None)
    parser.add_argument("--train-size", type=float, default=0.70)
    parser.add_argument("--val-size", type=float, default=0.15)
    parser.add_argument("--test-size", type=float, default=0.15)
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parents[1]
    input_csv = Path(args.input) if args.input else project_root / "reports" / "normalized_landmarks.csv"
    output_dir = Path(args.output_dir) if args.output_dir else project_root / "reports"

    if not input_csv.exists():
        raise FileNotFoundError(f"{input_csv} not found. Run normalize_landmarks.py first.")

    df = pd.read_csv(input_csv)
    print(f"Loaded {len(df)} rows, {df['label'].nunique()} classes from {input_csv}")

    class_counts = df["label"].value_counts()
    too_small = class_counts[class_counts < 2]
    if not too_small.empty:
        raise ValueError(
            f"These classes have fewer than 2 samples and cannot be stratified: "
            f"{too_small.to_dict()}. Collect more samples for them first."
        )

    train_df, val_df, test_df = stratified_split(
        df, train_size=args.train_size, val_size=args.val_size, test_size=args.test_size
    )

    output_dir.mkdir(parents=True, exist_ok=True)
    train_path = output_dir / "train.csv"
    val_path = output_dir / "validation.csv"
    test_path = output_dir / "test.csv"

    train_df.to_csv(train_path, index=False)
    val_df.to_csv(val_path, index=False)
    test_df.to_csv(test_path, index=False)

    print(f"\nWrote:")
    print(f"  {train_path}  ({len(train_df)} rows)")
    print(f"  {val_path}  ({len(val_df)} rows)")
    print(f"  {test_path}  ({len(test_df)} rows)")

    verify_distribution("Train", df, train_df)
    verify_distribution("Validation", df, val_df)
    verify_distribution("Test", df, test_df)


if __name__ == "__main__":
    main()
