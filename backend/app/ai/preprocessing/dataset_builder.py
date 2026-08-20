import os
import csv

from tqdm import tqdm

from backend.app.ai.preprocessing.extract_landmarks import LandmarkExtractor


class DatasetBuilder:

    def __init__(self):

        project_root = os.path.abspath(
            os.path.join(
                os.path.dirname(__file__),
                "../../../../"
            )
        )

        self.dataset_path = os.path.join(
            project_root,
            "datasets",
            "asl_alphabet",
            "asl_alphabet_train"
        )

        self.output_path = os.path.join(
            project_root,
            "backend",
            "app",
            "ai",
            "data"
        )

        os.makedirs(
            self.output_path,
            exist_ok=True
        )

        self.csv_path = os.path.join(
            self.output_path,
            "landmarks.csv"
        )

        self.extractor = LandmarkExtractor()

    def build(self):

        header = []

        for i in range(21):

            header.extend([
                f"x{i}",
                f"y{i}",
                f"z{i}"
            ])

        header.append("label")

        with open(
            self.csv_path,
            "w",
            newline=""
        ) as csv_file:

            writer = csv.writer(csv_file)

            writer.writerow(header)

            classes = sorted(

                folder

                for folder in os.listdir(self.dataset_path)

                if os.path.isdir(
                    os.path.join(
                        self.dataset_path,
                        folder
                    )
                )

            )

            total_saved = 0

            for class_name in classes:

                class_path = os.path.join(
                    self.dataset_path,
                    class_name
                )

                images = [

                    image

                    for image in os.listdir(class_path)

                    if image.lower().endswith(
                        (
                            ".jpg",
                            ".jpeg",
                            ".png"
                        )
                    )

                ]

                print(f"\nProcessing {class_name}")

                for image_name in tqdm(images):

                    image_path = os.path.join(
                        class_path,
                        image_name
                    )

                    landmarks = self.extractor.extract(
                        image_path
                    )

                    if landmarks is None:
                        continue

                    landmarks.append(class_name)

                    writer.writerow(landmarks)

                    total_saved += 1

        print("\nDataset Created Successfully")

        print(self.csv_path)

        print(f"Samples Saved : {total_saved}")