from backend.app.ai.preprocessing.dataset_builder import DatasetBuilder
from backend.app.ai.preprocessing.validator import DatasetValidator


class PreprocessingService:

    def __init__(self):

        self.builder = DatasetBuilder()
        self.validator = DatasetValidator()

    def build_dataset(self):

        self.builder.build()

        self.validator.validate()

        return {

            "message": "Dataset preprocessing completed successfully."

        }