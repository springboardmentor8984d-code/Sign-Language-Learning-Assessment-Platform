import os
import pandas as pd

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)

from backend.app.ai.engine.model_manager import ModelManager


# --------------------------------------------------
# Paths
# --------------------------------------------------

PROJECT_ROOT = os.path.abspath(
    os.path.join(
        os.path.dirname(__file__),
        "../"
    )
)

TEST_CSV = os.path.join(
    PROJECT_ROOT,
    "backend",
    "app",
    "ai",
    "data",
    "test.csv"
)


# --------------------------------------------------
# Main
# --------------------------------------------------

def main():

    print("\nMODEL EVALUATION")
    print("=" * 60)

    # --------------------------------------------------
    # Load Dataset
    # --------------------------------------------------

    print("\nLoading Test Dataset...")
    print("-" * 60)

    test_df = pd.read_csv(TEST_CSV)

    print(f"Test Samples : {len(test_df)}")

    # --------------------------------------------------
    # Separate Features and Labels
    # --------------------------------------------------

    X_test = test_df.drop(
        columns=["label"]
    )

    y_test = test_df["label"]

    # --------------------------------------------------
    # Load Model
    # --------------------------------------------------

    print("\nLoading Model...")
    print("-" * 60)

    model_manager = ModelManager()

    model = model_manager.load_model()

    print(
        f"Model Version : "
        f"{model_manager.get_model_version()}"
    )

    # --------------------------------------------------
    # Predictions
    # --------------------------------------------------

    print("\nRunning Predictions...")
    print("-" * 60)

    predictions = model.predict(
        X_test
    )

    probabilities = model.predict_proba(
        X_test
    )

    confidences = probabilities.max(
        axis=1
    )

    # --------------------------------------------------
    # Overall Accuracy
    # --------------------------------------------------

    accuracy = accuracy_score(
        y_test,
        predictions
    )

    average_confidence = confidences.mean()

    correct_predictions = (
        predictions == y_test
    ).sum()

    incorrect_predictions = (
        predictions != y_test
    ).sum()

    # --------------------------------------------------
    # Overall Results
    # --------------------------------------------------

    print("\nOVERALL RESULTS")
    print("=" * 60)

    print(
        f"Total Samples       : {len(y_test)}"
    )

    print(
        f"Correct Predictions : "
        f"{correct_predictions}"
    )

    print(
        f"Incorrect Predictions : "
        f"{incorrect_predictions}"
    )

    print(
        f"Accuracy            : "
        f"{accuracy * 100:.2f}%"
    )

    print(
        f"Average Confidence  : "
        f"{average_confidence:.4f}"
    )

    # --------------------------------------------------
    # Per-Class Accuracy
    # --------------------------------------------------

    print("\nPER-ALPHABET ACCURACY")
    print("=" * 60)

    labels = sorted(
        y_test.unique()
    )

    for label in labels:

        mask = (
            y_test == label
        )

        class_accuracy = accuracy_score(

            y_test[mask],

            predictions[mask]

        )

        total = mask.sum()

        correct = (
            predictions[mask]
            == y_test[mask]
        ).sum()

        print(

            f"{label:>5} : "

            f"{class_accuracy * 100:6.2f}% "

            f"({correct}/{total})"

        )

    # --------------------------------------------------
    # Classification Report
    # --------------------------------------------------

    print("\nCLASSIFICATION REPORT")
    print("=" * 60)

    print(

        classification_report(

            y_test,

            predictions,

            zero_division=0

        )

    )

    # --------------------------------------------------
    # Most Confused Classes
    # --------------------------------------------------

    print("\nCONFUSION MATRIX")
    print("=" * 60)

    matrix = confusion_matrix(

        y_test,

        predictions,

        labels=labels

    )

    confusion_df = pd.DataFrame(

        matrix,

        index=labels,

        columns=labels

    )

    print(
        confusion_df
    )


# --------------------------------------------------
# Entry Point
# --------------------------------------------------

if __name__ == "__main__":

    main()