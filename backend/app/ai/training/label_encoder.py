import os
import json

from sklearn.preprocessing import LabelEncoder


class GestureLabelEncoder:

    def __init__(self):

        self.encoder = LabelEncoder()

        project_root = os.path.abspath(
            os.path.join(
                os.path.dirname(__file__),
                "../../../../"
            )
        )

        self.mapping_path = os.path.join(
            project_root,
            "backend",
            "app",
            "ai",
            "data",
            "label_mapping.json"
        )

    def encode_labels(self, labels):

        encoded_labels = self.encoder.fit_transform(labels)

        return encoded_labels

    def save_mapping(self):

        mapping = {}

        for index, label in enumerate(self.encoder.classes_):

            mapping[label] = int(index)

        with open(
            self.mapping_path,
            "w"
        ) as file:

            json.dump(
                mapping,
                file,
                indent=4
            )

        print("\nLabel Mapping Saved")
        print(self.mapping_path)

        return mapping

    def print_mapping(self, mapping):

        print("\nLabel Encoding")
        print("-" * 50)

        for label, number in mapping.items():

            print(f"{label:<10} -> {number}")