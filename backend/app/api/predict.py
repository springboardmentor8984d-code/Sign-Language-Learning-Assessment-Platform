import cv2
import numpy as np

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    HTTPException
)

from backend.app.schemas.prediction import (
    PredictionResponse
)

from backend.app.ai.engine.ai_engine import (
    AIEngine
)


router = APIRouter(
    prefix="/predict",
    tags=["Prediction"]
)


ai_engine = AIEngine()


@router.post(
    "",
    response_model=PredictionResponse
)
async def predict(
    file: UploadFile = File(...)
):

    try:

        # -----------------------------------------
        # READ IMAGE BYTES
        # -----------------------------------------

        image_bytes = await file.read()

        # -----------------------------------------
        # CONVERT IMAGE TO NUMPY ARRAY
        # -----------------------------------------

        image_array = np.frombuffer(
            image_bytes,
            np.uint8
        )

        # -----------------------------------------
        # DECODE IMAGE USING OPENCV
        # -----------------------------------------

        frame = cv2.imdecode(
            image_array,
            cv2.IMREAD_COLOR
        )

        if frame is None:

            raise HTTPException(
                status_code=400,
                detail="Invalid image received"
            )

        # -----------------------------------------
        # AI PREDICTION
        # -----------------------------------------

        prediction_result = (

            ai_engine.predict(

                frame

            )

        )

        # -----------------------------------------
        # RETURN RESPONSE
        # -----------------------------------------

        return PredictionResponse(

            predicted_letter=(

                prediction_result.gesture

            ),

            confidence=(

                prediction_result.confidence

            ),

            processing_time=(

                prediction_result.inference_time_ms

            ),

            landmarks=prediction_result.landmarks

        )

    except Exception as error:

        print(

            "Prediction error:",

            error

        )

        raise HTTPException(

            status_code=500,

            detail=str(error)

        )