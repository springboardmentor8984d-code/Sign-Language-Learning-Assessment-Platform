import os
import csv
import json


class DatasetValidator:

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

        self.report_path = os.path.join(
            project_root,
            "backend",
            "app",
            "ai",
            "data",
            "dataset_report.json"
        )

    def validate(self):

        if not os.path.exists(self.csv_path):
            raise FileNotFoundError("landmarks.csv not found.")

        total_samples = 0
        invalid_rows = 0
        class_count = {}

        with open(self.csv_path, "r", newline="") as file:

            reader = csv.reader(file)

            header = next(reader)

            for row in reader:

                total_samples += 1

                if len(row) != 64:

                    invalid_rows += 1
                    continue

                if "" in row:

                    invalid_rows += 1
                    continue

                label = row[-1]

                class_count[label] = (
                    class_count.get(label, 0) + 1
                )

        report = {

            "total_samples": total_samples,

            "invalid_rows": invalid_rows,

            "valid_rows": total_samples - invalid_rows,

            "number_of_classes": len(class_count),

            "samples_per_class": class_count

        }

        with open(self.report_path, "w") as file:

            json.dump(
                report,
                file,
                indent=4
            )

        print("\nValidation Complete")

        print(report)

        print("\nReport Saved")

        print(self.report_path)