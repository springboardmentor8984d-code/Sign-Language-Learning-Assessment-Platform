import os
import json
import numpy as np
import pandas as pd

from backend.app.ai.engine.model_manager import (
    ModelManager
)


class PredictionService:

    def __init__(self):

        self.model_manager = ModelManager()

        self.model = (
            self.model_manager.load_model()
        )

        self.confidence_threshold = 0.70

        # ----------------------------------------------
        # LOAD LABEL MAPPING
        # ----------------------------------------------

        project_root = os.path.abspath(
            os.path.join(
                os.path.dirname(__file__),
                "../../../../"
            )
        )

        mapping_path = os.path.join(
            project_root,
            "backend",
            "app",
            "ai",
            "data",
            "label_mapping.json"
        )

        with open(
            mapping_path,
            "r"
        ) as file:

            label_mapping = json.load(file)

        # JSON:
        # {
        #     "A": 0,
        #     "B": 1,
        #     ...
        # }

        # Reverse:
        # {
        #     0: "A",
        #     1: "B",
        #     ...
        # }

        self.reverse_mapping = {

            int(value): key

            for key, value in (

                label_mapping.items()

            )

        }

    # --------------------------------------------------
    # PREDICT GESTURE
    # --------------------------------------------------

    def predict(self, feature_vector):

        # ----------------------------------------------
        # CONVERT NUMPY ARRAY
        # ----------------------------------------------

        if isinstance(

            feature_vector,

            np.ndarray

        ):

            feature_vector = pd.DataFrame(

                [feature_vector],

                columns=(

                    self.model

                    .feature_names_in_

                )

            )

        # ----------------------------------------------
        # CONVERT LIST
        # ----------------------------------------------

        elif isinstance(

            feature_vector,

            list

        ):

            feature_vector = pd.DataFrame(

                [feature_vector],

                columns=(

                    self.model

                    .feature_names_in_

                )

            )

        # ----------------------------------------------
        # CONVERT SERIES
        # ----------------------------------------------

        elif isinstance(

            feature_vector,

            pd.Series

        ):

            feature_vector = (

                feature_vector

                .to_frame()

                .T

            )

        # ----------------------------------------------
        # RAW NUMERIC PREDICTION
        # ----------------------------------------------

        numeric_prediction = (

            self.model

            .predict(

                feature_vector

            )[0]

        )

        # ----------------------------------------------
        # PROBABILITIES
        # ----------------------------------------------

        probabilities = (

            self.model

            .predict_proba(

                feature_vector

            )[0]

        )

        # ----------------------------------------------
        # CONVERT NUMERIC ID TO LABEL
        # ----------------------------------------------

        predicted_gesture = (

            self.reverse_mapping.get(

                int(numeric_prediction),

                "Unknown"

            )

        )

        # ----------------------------------------------
        # TOP 5 PREDICTIONS
        # ----------------------------------------------

        class_probabilities = dict(

            zip(

                self.model.classes_,

                probabilities

            )

        )

        top_predictions = sorted(

            class_probabilities.items(),

            key=lambda item: item[1],

            reverse=True

        )[:5]

        print(

            "\nTop 5 Predictions"

        )

        print(

            "-" * 30

        )

        for numeric_class, probability in (

            top_predictions

        ):

            gesture = (

                self.reverse_mapping.get(

                    int(numeric_class),

                    "Unknown"

                )

            )

            print(

                f"{gesture}: "

                f"{probability:.4f}"

            )

        # ----------------------------------------------
        # CONFIDENCE
        # ----------------------------------------------

        confidence = float(

            np.max(

                probabilities

            )

        )

        # ----------------------------------------------
        # CONFIDENCE THRESHOLD
        # ----------------------------------------------

        if (

            confidence

            <

            self.confidence_threshold

        ):

            predicted_gesture = "Unknown"

        # ----------------------------------------------
        # RETURN RESULT
        # ----------------------------------------------

        return {

            "gesture": predicted_gesture,

            "confidence": confidence,

            "model_version": (

                self.model_manager

                .get_model_version()

            )

        }