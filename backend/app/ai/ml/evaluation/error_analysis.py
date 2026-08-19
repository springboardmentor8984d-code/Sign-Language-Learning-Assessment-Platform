import os
import pandas as pd

from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import confusion_matrix

# --------------------------------------------------
# Project Paths
# --------------------------------------------------

PROJECT_ROOT = os.path.abspath(
    os.path.join(
        os.path.dirname(__file__),
        "../../../../../"
    )
)

DATA_PATH = os.path.join(
    PROJECT_ROOT,
    "backend",
    "app",
    "ai",
    "data"
)

TRAIN_CSV = os.path.join(
    DATA_PATH,
    "train.csv"
)

TEST_CSV = os.path.join(
    DATA_PATH,
    "test.csv"
)

CONFUSION_MATRIX_CSV = os.path.join(
    DATA_PATH,
    "confusion_matrix.csv"
)

ERROR_ANALYSIS_MD = os.path.join(
    DATA_PATH,
    "error_analysis.md"
)


# --------------------------------------------------
# Error Analysis
# --------------------------------------------------

class ErrorAnalysis:

    def __init__(self):

        self.train_df = None
        self.test_df = None

        self.X_train = None
        self.Y_train = None

        self.X_test = None
        self.Y_test = None

        self.model = None

    # --------------------------------------------------

    def load_dataset(self):

        print("\nLoading Dataset...")
        print("-" * 50)

        self.train_df = pd.read_csv(TRAIN_CSV)
        self.test_df = pd.read_csv(TEST_CSV)

        self.X_train = self.train_df.drop(
            "label",
            axis=1
        )

        self.Y_train = self.train_df["label"]

        self.X_test = self.test_df.drop(
            "label",
            axis=1
        )

        self.Y_test = self.test_df["label"]

        print("Datasets Loaded Successfully")

    # --------------------------------------------------

    def train_model(self):

        print("\nTraining Random Forest...")
        print("-" * 50)

        self.model = RandomForestClassifier(
            n_estimators=100,
            random_state=42
        )

        self.model.fit(
            self.X_train,
            self.Y_train
        )

        print("Training Completed")

    # --------------------------------------------------

    def analyze_errors(self):

        print("\nGenerating Confusion Matrix...")
        print("-" * 50)

        predictions = self.model.predict(
            self.X_test
        )

        labels = sorted(
            self.Y_test.unique()
        )

        matrix = confusion_matrix(
            self.Y_test,
            predictions,
            labels=labels
        )

        matrix_df = pd.DataFrame(
            matrix,
            index=labels,
            columns=labels
        )

        matrix_df.to_csv(
            CONFUSION_MATRIX_CSV
        )

        print("Confusion Matrix Saved")
        print(CONFUSION_MATRIX_CSV)

        # ------------------------------------------
        # Find Top 5 Errors
        # ------------------------------------------

        errors = []

        for i, actual in enumerate(labels):

            for j, predicted in enumerate(labels):

                if i == j:
                    continue

                count = matrix[i][j]

                if count > 0:

                    errors.append(

                        (
                            actual,
                            predicted,
                            count
                        )

                    )

        errors.sort(
            key=lambda x: x[2],
            reverse=True
        )

        top_errors = errors[:5]

        print("\nTop 5 Most Confused Gestures")
        print("-" * 50)

        for actual, predicted, count in top_errors:

            print(
                f"{actual} -> {predicted} : {count}"
            )

        # ------------------------------------------
        # Save Markdown Report
        # ------------------------------------------

        with open(
            ERROR_ANALYSIS_MD,
            "w",
            encoding="utf-8"
        ) as file:

            file.write("# Error Analysis\n\n")

            file.write(
                "## Top 5 Most Confused Gestures\n\n"
            )

            for actual, predicted, count in top_errors:

                file.write(
                    f"- **Actual:** {actual}, "
                    f"**Predicted:** {predicted}, "
                    f"**Count:** {count}\n"
                )

            file.write("\n")

            file.write("## Possible Reasons\n\n")

            file.write(
                "- Similar finger positions\n"
            )

            file.write(
                "- Occlusion of fingers\n"
            )

            file.write(
                "- Similar landmark patterns\n"
            )

            file.write(
                "- Dataset imbalance\n"
            )

            file.write(
                "- Incorrect labels in the dataset\n"
            )

        print("\nError Analysis Report Saved")
        print(ERROR_ANALYSIS_MD)

    # --------------------------------------------------

    def run(self):

        self.load_dataset()

        self.train_model()

        self.analyze_errors()


# --------------------------------------------------
# Main
# --------------------------------------------------

if __name__ == "__main__":

    analysis = ErrorAnalysis()

    analysis.run()