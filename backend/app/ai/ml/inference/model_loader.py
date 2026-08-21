"""
model_loader.py
------------------
Model loading with version management.

Convention: trained models live in models/checkpoints/ as
model_v{N}.joblib (e.g. model_v1.joblib, model_v2.joblib). This module
finds and loads the highest version number automatically, and caches
it in-process so repeated predictions don't reload from disk every
time.
"""

import logging
import re
from pathlib import Path

import joblib

from app.core.config import settings

logger = logging.getLogger(__name__)

_MODEL_FILENAME_PATTERN = re.compile(r"model_v(\d+)\.joblib$")

_cached_model = None
_cached_version = None


def _checkpoints_dir() -> Path:
    # backend/app/ai/ml/inference/ -> ... -> project root -> models/checkpoints
    return Path(__file__).resolve().parents[5] / "models" / "checkpoints"


def find_latest_model_path() -> tuple[Path, str] | None:
    """
    Returns (path, version_string). If settings.MODEL_VERSION is set
    (e.g. "v2"), that exact version is pinned and used; otherwise the
    highest-numbered model_v*.joblib is selected automatically.
    Returns None if no matching model file exists.
    """
    checkpoints_dir = _checkpoints_dir()
    if not checkpoints_dir.is_dir():
        return None

    candidates = []
    for f in checkpoints_dir.iterdir():
        match = _MODEL_FILENAME_PATTERN.match(f.name)
        if match:
            candidates.append((int(match.group(1)), f))

    if not candidates:
        return None

    if settings.MODEL_VERSION:
        pinned_num = settings.MODEL_VERSION.lstrip("vV")
        for version_num, path in candidates:
            if str(version_num) == pinned_num:
                return path, f"v{version_num}"
        logger.warning(
            "MODEL_VERSION=%s is set but no matching checkpoint was found; "
            "falling back to the highest-numbered model instead.",
            settings.MODEL_VERSION,
        )

    candidates.sort(key=lambda c: c[0])
    version_num, path = candidates[-1]
    return path, f"v{version_num}"


def load_latest_model(force_reload: bool = False):
    """
    Returns (model, version_string), or (None, None) if no trained
    model exists yet. Cached after the first successful load - the
    model is never reloaded from disk per-request.
    """
    global _cached_model, _cached_version

    if _cached_model is not None and not force_reload:
        return _cached_model, _cached_version

    found = find_latest_model_path()
    if found is None:
        logger.warning("No trained model found in models/checkpoints/.")
        return None, None

    path, version = found
    _cached_model = joblib.load(path)
    _cached_version = version
    logger.info("Model loaded: %s (version=%s)", path.name, version)
    return _cached_model, _cached_version
