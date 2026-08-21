"""
frame_ops.py
--------------
Sprint 1 / Phase 5.2: shared helper so both the single-image predictor
(predictor.py) and the real-time frame validators (frame_validators.py)
downscale identically, controlled by one config value instead of two
separate implementations drifting apart.
"""

import cv2
import numpy as np

from app.core.config import settings


def downscale_for_ai(image: np.ndarray) -> np.ndarray:
    """
    Resizes to settings.AI_PROCESSING_WIDTH x AI_PROCESSING_HEIGHT if the
    input is larger. Never upscales. MediaPipe landmark coordinates are
    normalized (0-1), so this does not change landmark ordering or
    feature semantics - only how many pixels the detector has to scan.
    """
    height, width = image.shape[:2]
    target_w, target_h = settings.AI_PROCESSING_WIDTH, settings.AI_PROCESSING_HEIGHT
    if width <= target_w and height <= target_h:
        return image
    return cv2.resize(image, (target_w, target_h), interpolation=cv2.INTER_AREA)
