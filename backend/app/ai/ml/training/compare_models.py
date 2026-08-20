import os
import time
import pandas as pd

from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score
)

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

OUTPUT_CSV = os.path.join(
    DATA_PATH,
    "comparison_report.csv"
)

# --------------------------------------------------
# Model Comparison Class
# --------------------------------------------------

class ModelComparison:

    def __init__(self):

        self.train_df = None
        self.test_df = None

        self.X_train = None
        self.Y_train = None

        self.X_test = None
        self.Y_test = None

        self.results = []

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
        print(f"Training Samples : {len(self.train_df)}")
        print(f"Testing Samples  : {len(self.test_df)}")

    # --------------------------------------------------

    def evaluate_model(
        self,
        model,
        algorithm_name
    ):

        print(f"\nTraining {algorithm_name}...")
        print("-" * 50)

        start_time = time.time()

        model.fit(
            self.X_train,
            self.Y_train
        )

        end_time = time.time()

        training_time = end_time - start_time

        predictions = model.predict(
            self.X_test
        )

        accuracy = accuracy_score(
            self.Y_test,
            predictions
        )

        precision = precision_score(
            self.Y_test,
            predictions,
            average="weighted",
            zero_division=0
        )

        recall = recall_score(
            self.Y_test,
            predictions,
            average="weighted",
            zero_division=0
        )

        f1 = f1_score(
            self.Y_test,
            predictions,
            average="weighted",
            zero_division=0
        )

        self.results.append({

            "Algorithm": algorithm_name,

            "Training Time (Seconds)": round(
                training_time,
                4
            ),

            "Accuracy": round(
                accuracy,
                4
            ),

            "Precision": round(
                precision,
                4
            ),

            "Recall": round(
                recall,
                4
            ),

            "F1 Score": round(
                f1,
                4
            )

        })

        print(f"Accuracy      : {accuracy:.4f}")
        print(f"Precision     : {precision:.4f}")
        print(f"Recall        : {recall:.4f}")
        print(f"F1 Score      : {f1:.4f}")
        print(f"Training Time : {training_time:.4f} seconds")

    # --------------------------------------------------
    # Decision Tree
    # --------------------------------------------------

    def train_decision_tree(self):

        model = DecisionTreeClassifier(
            random_state=42
        )

        self.evaluate_model(
            model,
            "Decision Tree"
        )

    # --------------------------------------------------
    # Random Forest
    # --------------------------------------------------

    def train_random_forest(self):

        model = RandomForestClassifier(
            n_estimators=100,
            random_state=42
        )

        self.evaluate_model(
            model,
            "Random Forest"
        )

    # --------------------------------------------------
    # Support Vector Machine
    # --------------------------------------------------

    def train_svm(self):

        model = SVC(
            kernel="rbf",
            random_state=42
        )

        self.evaluate_model(
            model,
            "Support Vector Machine"
        )

    # --------------------------------------------------

    def save_report(self):

        report = pd.DataFrame(
            self.results
        )

        report.to_csv(
            OUTPUT_CSV,
            index=False
        )

        print("\nComparison Report Saved")
        print("-" * 50)
        print(OUTPUT_CSV)

        print("\nComparison Results")
        print("-" * 50)
        print(report)

    # --------------------------------------------------

    def run(self):

        self.load_dataset()

        self.train_decision_tree()

        self.train_random_forest()

        self.train_svm()

        self.save_report()

# --------------------------------------------------
# Main
# --------------------------------------------------

if __name__ == "__main__":

    comparison = ModelComparison()

    comparison.run()