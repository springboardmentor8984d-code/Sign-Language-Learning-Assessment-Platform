import os
import pandas as pd

from sklearn.model_selection import train_test_split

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

INPUT_CSV = os.path.join(
    DATA_PATH,
    "normalized_landmarks.csv"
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


# --------------------------------------------------
# Dataset Splitter
# --------------------------------------------------

class DatasetSplitter:

    def __init__(self):

        self.dataset = None

    # --------------------------------------------------

    def load_dataset(self):

        print("\nLoading Normalized Dataset...")
        print("-" * 50)

        self.dataset = pd.read_csv(INPUT_CSV)

        print("Dataset Loaded Successfully")
        print(f"Location : {INPUT_CSV}")
        print(f"Samples  : {len(self.dataset)}")

    # --------------------------------------------------

    def split_dataset(self):

        # ---------------------------------------
        # Check class distribution
        # ---------------------------------------

        class_counts = self.dataset["label"].value_counts()

        print("\nOriginal Class Distribution")
        print("-" * 50)
        print(class_counts.sort_index())

        # ---------------------------------------
        # Remove very small classes
        # ---------------------------------------

        small_classes = class_counts[class_counts < 10].index.tolist()

        if small_classes:

            print("\nRemoving Classes With Fewer Than 10 Samples")
            print("-" * 50)

            for class_name in small_classes:
                print(class_name)

            self.dataset = self.dataset[
                ~self.dataset["label"].isin(small_classes)
            ]

        # ---------------------------------------
        # Features and Labels
        # ---------------------------------------

        X = self.dataset.drop("label", axis=1)

        Y = self.dataset["label"]

        # ---------------------------------------
        # First Split
        # 80% Train
        # 20% Remaining
        # ---------------------------------------

        X_train, X_temp, Y_train, Y_temp = train_test_split(

            X,

            Y,

            test_size=0.20,

            random_state=42,

            stratify=Y

        )

        # ---------------------------------------
        # Second Split
        # Remaining 20%
        # into
        # 10% Validation
        # 10% Testing
        # ---------------------------------------

        X_validation, X_test, Y_validation, Y_test = train_test_split(

            X_temp,

            Y_temp,

            test_size=0.50,

            random_state=42,

            stratify=Y_temp

        )

        # ---------------------------------------
        # Create DataFrames
        # ---------------------------------------

        train_df = X_train.copy()
        train_df["label"] = Y_train

        validation_df = X_validation.copy()
        validation_df["label"] = Y_validation

        test_df = X_test.copy()
        test_df["label"] = Y_test

        # ---------------------------------------
        # Save CSV Files
        # ---------------------------------------

        train_df.to_csv(
            TRAIN_CSV,
            index=False
        )

        validation_df.to_csv(
            VALIDATION_CSV,
            index=False
        )

        test_df.to_csv(
            TEST_CSV,
            index=False
        )

        # ---------------------------------------
        # Print Summary
        # ---------------------------------------

        print("\nDataset Split Completed")
        print("-" * 50)

        print(f"Training Samples   : {len(train_df)}")
        print(f"Validation Samples : {len(validation_df)}")
        print(f"Testing Samples    : {len(test_df)}")

        print("\nFiles Saved")
        print(TRAIN_CSV)
        print(VALIDATION_CSV)
        print(TEST_CSV)

        # ---------------------------------------
        # Verification of Class Distribution
        # ---------------------------------------

        print("\nTraining Set Class Distribution")
        print("-" * 50)
        print(train_df["label"].value_counts().sort_index())

        print("\nValidation Set Class Distribution")
        print("-" * 50)
        print(validation_df["label"].value_counts().sort_index())

        print("\nTesting Set Class Distribution")
        print("-" * 50)
        print(test_df["label"].value_counts().sort_index())

    # --------------------------------------------------

    def run(self):

        self.load_dataset()

        self.split_dataset()


# --------------------------------------------------
# Main
# --------------------------------------------------

if __name__ == "__main__":

    splitter = DatasetSplitter()

    splitter.run()

    