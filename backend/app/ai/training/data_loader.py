import os

import pandas as pd


class DataLoader:

    def __init__(self):

        project_root = os.path.abspath(
            os.path.join(
                os.path.dirname(__file__),
                "../../../../"
            )
        )

        self.csv_path = os.path.join(
            project_root,
            "backend",
            "app",
            "ai",
            "data",
            "landmarks.csv"
        )

    def load_dataset(self):

        print("\nLoading Dataset...")
        print("-" * 50)

        dataframe = pd.read_csv(self.csv_path)

        print("Dataset Loaded Successfully")
        print(f"Location : {self.csv_path}")

        return dataframe

    def split_features_labels(self, dataframe):

        X = dataframe.drop("label", axis=1)

        Y = dataframe["label"]

        return X, Y

    def print_dataset_info(self, dataframe, X, Y):

        print("\nDataset Information")
        print("-" * 50)

        print(f"Total Samples      : {len(dataframe)}")
        print(f"Number of Features : {X.shape[1]}")
        print(f"Number of Classes  : {Y.nunique()}")

        print("\nClass Distribution")
        print("-" * 50)

        print(Y.value_counts().sort_index())