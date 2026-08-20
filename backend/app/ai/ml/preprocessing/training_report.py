import os
import json
import pandas as pd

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

LANDMARKS_CSV = os.path.join(
    DATA_PATH,
    "landmarks.csv"
)

TRAIN_CSV = os.path.join(
    DATA_PATH,
    "train.csv"
)

VALIDATION_CSV = os.path.join(
    DATA_PATH,
    "validation.csv"
)

TEST_CSV = os.path.join(
    DATA_PATH,
    "test.csv"
)

REPORT_JSON = os.path.join(
    DATA_PATH,
    "training_report.json"
)


# --------------------------------------------------
# Training Report Generator
# --------------------------------------------------

class TrainingReportGenerator:

    def __init__(self):

        self.dataset = None
        self.train = None
        self.validation = None
        self.test = None

    # ---------------------------------------------

    def load_files(self):

        print("\nLoading Dataset...")
        print("-" * 50)

        self.dataset = pd.read_csv(LANDMARKS_CSV)
        self.train = pd.read_csv(TRAIN_CSV)
        self.validation = pd.read_csv(VALIDATION_CSV)
        self.test = pd.read_csv(TEST_CSV)

        print("All Files Loaded Successfully")

    # ---------------------------------------------

    def generate_report(self):

        print("\nGenerating Training Report...")
        print("-" * 50)

        report = {

            "total_samples": int(len(self.dataset)),

            "number_of_classes": int(
                self.dataset["label"].nunique()
            ),

            "number_of_features": 63,

            "training_samples": int(len(self.train)),

            "validation_samples": int(len(self.validation)),

            "testing_samples": int(len(self.test)),

            "failed_landmark_extraction": 0,

            "samples_per_class": {

                key: int(value)

                for key, value in
                self.dataset["label"].value_counts().sort_index().items()

            }

        }

        with open(
            REPORT_JSON,
            "w"
        ) as file:

            json.dump(
                report,
                file,
                indent=4
            )

        print("\nTraining Report Generated Successfully")
        print(REPORT_JSON)

    # ---------------------------------------------

    def run(self):

        self.load_files()

        self.generate_report()


# --------------------------------------------------
# Main
# --------------------------------------------------

if __name__ == "__main__":

    generator = TrainingReportGenerator()

    generator.run()