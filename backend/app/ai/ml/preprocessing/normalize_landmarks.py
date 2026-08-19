import os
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

INPUT_CSV = os.path.join(
    PROJECT_ROOT,
    "backend",
    "app",
    "ai",
    "data",
    "landmarks.csv"
)

OUTPUT_CSV = os.path.join(
    PROJECT_ROOT,
    "backend",
    "app",
    "ai",
    "data",
    "normalized_landmarks.csv"
)


# --------------------------------------------------
# Landmark Normalizer
# --------------------------------------------------

class LandmarkNormalizer:

    def __init__(self):
        self.dataset = None

    # ----------------------------------------------

    def load_dataset(self):

        print("\nLoading Landmark Dataset...")
        print("-" * 50)

        self.dataset = pd.read_csv(INPUT_CSV)

        print("Dataset Loaded Successfully")
        print(f"Location : {INPUT_CSV}")
        print(f"Samples : {len(self.dataset)}")

    # ----------------------------------------------

    def normalize(self):

        print("\nNormalizing Landmarks...")
        print("-" * 50)

        normalized_dataset = self.dataset.copy()

        # Wrist-relative normalization
        for index, row in normalized_dataset.iterrows():

            wrist_x = row["x0"]
            wrist_y = row["y0"]
            wrist_z = row["z0"]

            for i in range(21):

                normalized_dataset.at[index, f"x{i}"] = (
                    row[f"x{i}"] - wrist_x
                )

                normalized_dataset.at[index, f"y{i}"] = (
                    row[f"y{i}"] - wrist_y
                )

                normalized_dataset.at[index, f"z{i}"] = (
                    row[f"z{i}"] - wrist_z
                )

        normalized_dataset.to_csv(
            OUTPUT_CSV,
            index=False
        )

        print("\nNormalization Completed")
        print(f"Saved : {OUTPUT_CSV}")

    # ----------------------------------------------

    def run(self):

        self.load_dataset()

        self.normalize()


# --------------------------------------------------
# Main
# --------------------------------------------------

if __name__ == "__main__":

    normalizer = LandmarkNormalizer()

    normalizer.run()