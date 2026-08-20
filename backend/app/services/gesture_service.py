from fastapi import UploadFile

import cv2

import numpy as np

from backend.app.ai.engine.ai_engine import AIEngine

from backend.app.schemas.prediction import (
    PredictionResponse
)


class GestureService:


    def __init__(self):

        self.ai_engine = AIEngine()


    # --------------------------------------------------
    # PREDICT FROM IMAGE
    # --------------------------------------------------

    async def predict(

        self,

        file: UploadFile

    ) -> PredictionResponse:


        # ----------------------------------------------
        # READ UPLOADED IMAGE
        # ----------------------------------------------

        image_bytes = await file.read()


        # ----------------------------------------------
        # CONVERT BYTES TO NUMPY ARRAY
        # ----------------------------------------------

        image_array = np.frombuffer(

            image_bytes,

            np.uint8

        )


        # ----------------------------------------------
        # DECODE IMAGE
        # ----------------------------------------------

        frame = cv2.imdecode(

            image_array,

            cv2.IMREAD_COLOR

        )


        if frame is None:

            raise ValueError(

                "Unable to decode image"

            )


        # ----------------------------------------------
        # REAL AI PREDICTION
        # ----------------------------------------------

        prediction = (

            self.ai_engine.predict(

                frame

            )

        )


        # ----------------------------------------------
        # RETURN PREDICTION
        # ----------------------------------------------

        return PredictionResponse(

            predicted_letter=(

                prediction.gesture

            ),

            confidence=(

                prediction.confidence

            ),

            processing_time=(

                prediction.inference_time_ms

            )

        )