"""
recognition_support.py
-------------------------
Sprint 2 / Phase 6: the single place that decides whether a given
letter is genuinely assessable by the currently deployed model.

This does NOT hardcode "J and Z are unsupported" as a guess - it asks
the real model for its classes_ and cross-checks. J and Z are marked
recognition_mode="dynamic" in the content data because that's an ASL
fact (they're the two fingerspelled letters that require tracing a
motion path, not a static hand-shape - see docs/course_learning_architecture.md
for the reasoning), but recognition_available for EVERY letter -
static or dynamic - is computed here from app.ai.ml.inference.model_loader,
so if the model ever changes, this stays correct without editing content.
"""

import logging

from app.ai.ml.inference.model_loader import load_latest_model

logger = logging.getLogger(__name__)

_cached_classes: set[str] | None = None


def get_supported_labels() -> set[str]:
    """
    Returns the set of class labels the currently loaded model can
    actually predict (e.g. {"A","B","C",...}). Empty set if no model
    is loaded. Cached for the process lifetime - the model is only
    ever swapped by restarting the process (see model_loader.py).
    """
    global _cached_classes
    if _cached_classes is not None:
        return _cached_classes

    model, version = load_latest_model()
    if model is None or not hasattr(model, "classes_"):
        logger.warning("No trained model with classes_ available - all letters will report recognition_available=False.")
        _cached_classes = set()
        return _cached_classes

    _cached_classes = {str(c) for c in model.classes_}
    logger.info("Recognition support computed from model classes_ (%d labels).", len(_cached_classes))
    return _cached_classes


def is_recognition_available(sign: str, recognition_mode: str) -> bool:
    """
    A sign is genuinely practicable right now only if:
      1. it's a static hand-shape (a per-frame classifier cannot ever
         evaluate a "dynamic"/motion sign like J or Z, regardless of
         what's in classes_ - see the module docstring), AND
      2. the current model's real classes_ actually includes this exact label.
    """
    if recognition_mode != "static":
        return False
    return sign in get_supported_labels()


def reset_cache() -> None:
    """Test/dev hook - forces the next call to re-read the model's classes_."""
    global _cached_classes
    _cached_classes = None
