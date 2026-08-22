import pandas as pd
import json
from collections import Counter
from sklearn.model_selection import train_test_split

def split_and_report(input_csv):
    print(f"Loading dataset from {input_csv}...")
    df = pd.read_csv(input_csv)

    # 1. Automatically remove classes with fewer than 10 samples (e.g. 'nothing')
    class_counts = df.iloc[:, -1].value_counts()
    valid_classes = class_counts[class_counts >= 10].index
    
    removed_classes = set(class_counts.index) - set(valid_classes)
    if removed_classes:
        print(f"Removing low-sample classes (MediaPipe found no hands): {list(removed_classes)}")
        df = df[df.iloc[:, -1].isin(valid_classes)].reset_index(drop=True)

    X = df.iloc[:, :-1]
    y = df.iloc[:, -1]

    # 2. First Split: 70% Train, 30% Temp (Val + Test)
    X_train, X_temp, y_train, y_temp = train_test_split(
        X, y, test_size=0.30, random_state=42, stratify=y
    )

    # 3. Second Split: Divide the 30% equally into Val (15%) and Test (15%)
    X_val, X_test, y_val, y_test = train_test_split(
        X_temp, y_temp, test_size=0.50, random_state=42, stratify=y_temp
    )

    # 4. Save to CSV files
    train_df = pd.concat([X_train, y_train], axis=1)
    val_df = pd.concat([X_val, y_val], axis=1)
    test_df = pd.concat([X_test, y_test], axis=1)

    train_df.to_csv('train.csv', index=False)
    val_df.to_csv('validation.csv', index=False)
    test_df.to_csv('test.csv', index=False)

    # 5. Save Training Report
    counts = dict(Counter(y))
    report = {
        "dataset_version": "1.0",
        "total_samples": len(df),
        "number_of_classes": len(counts),
        "number_of_features": X.shape[1],
        "training_set_size": len(train_df),
        "validation_set_size": len(val_df),
        "test_set_size": len(test_df),
        "samples_per_class": counts
    }

    with open('training_report.json', 'w') as f:
        json.dump(report, f, indent=4)

    print("\n--- Pipeline Complete ---")
    print(f"Train: {len(train_df)} | Val: {len(val_df)} | Test: {len(test_df)}")
    print("Report saved to training_report.json")

if __name__ == "__main__":
    split_and_report("normalized_landmarks.csv")