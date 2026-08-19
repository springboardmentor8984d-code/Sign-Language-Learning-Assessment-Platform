import cv2
import numpy as np

from backend.app.ai.hand_tracking.hand_detector import HandDetector


class LandmarkExtractor:
    """
    Extracts and normalizes 21 hand landmarks from one image.

    Output:
        List[float] -> 63 normalized values (x, y, z)
        None -> if no hand is detected
    """

    def __init__(self):

        self.detector = HandDetector()

    def extract(self, image_path: str):

        # --------------------------------------------------
        # READ IMAGE
        # --------------------------------------------------

        image = cv2.imread(
            image_path
        )

        if image is None:

            return None

        # --------------------------------------------------
        # DETECT HAND
        # --------------------------------------------------

        results = self.detector.process(
            image
        )

        if not results.multi_hand_landmarks:

            return None

        # --------------------------------------------------
        # GET FIRST HAND
        # --------------------------------------------------

        hand = (

            results
            .multi_hand_landmarks[0]

        )

        # --------------------------------------------------
        # EXTRACT 21 LANDMARKS
        # --------------------------------------------------

        landmarks = []

        for point in hand.landmark:

            landmarks.append(

                [

                    point.x,

                    point.y,

                    point.z

                ]

            )

        # --------------------------------------------------
        # CONVERT TO NUMPY ARRAY
        # --------------------------------------------------

        landmarks = np.array(

            landmarks,

            dtype=np.float32

        )

        # --------------------------------------------------
        # WRIST-RELATIVE NORMALIZATION
        # --------------------------------------------------

        wrist = landmarks[0].copy()

        normalized = (

            landmarks - wrist

        )

        # --------------------------------------------------
        # FLATTEN TO 63 FEATURES
        # --------------------------------------------------

        feature_vector = (

            normalized.flatten()

        )

        return feature_vector.tolist()