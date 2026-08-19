import numpy as np


class FeaturePreprocessor:

    def __init__(self):

        pass

    # --------------------------------------------------
    # Validate Landmarks
    # --------------------------------------------------

    def validate_landmarks(

        self,

        landmarks

    ):

        if landmarks is None:

            raise ValueError(

                "No landmarks received."

            )

        if len(landmarks) != 21:

            raise ValueError(

                f"Expected 21 landmarks, "

                f"received {len(landmarks)}."

            )

        return True

    # --------------------------------------------------
    # Normalize Landmarks
    # --------------------------------------------------

    def normalize_landmarks(

        self,

        landmarks

    ):

        landmarks = np.array(

            landmarks,

            dtype=np.float32

        )

        # ----------------------------------------------
        # IMPORTANT
        # Same normalization used during training
        # Wrist-relative normalization only
        # ----------------------------------------------

        wrist = landmarks[0].copy()

        normalized = (

            landmarks - wrist

        )

        # ----------------------------------------------
        # Flatten
        # ----------------------------------------------

        feature_vector = (

            normalized.flatten()

        )

        return feature_vector.astype(

            np.float32

        )

    # --------------------------------------------------
    # Preprocess
    # --------------------------------------------------

    def preprocess(

        self,

        landmarks

    ):

        self.validate_landmarks(

            landmarks

        )

        return self.normalize_landmarks(

            landmarks

        )