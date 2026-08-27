"""
ReferenceImageService -- maps an ASL letter to its reference image.

PRIMARY source (default, matches the original v1/v2 behavior): the real
photographed Kaggle `grassknoted/asl-alphabet` dataset image for that
letter. This is what learners see in the Course/Learn & Practice screens.
Requires `KAGGLE_USERNAME`/`KAGGLE_KEY` to be configured in `.env` the
first time (the dataset is then cached locally by `kagglehub`).

FALLBACK source (automatic, no configuration needed): if the dataset
isn't reachable (no credentials configured, offline, etc.), falls back to
a clean, generated SVG "handshape card" (see `reference_image_generator.py`),
so the Course page never shows a broken image -- it just shows a
schematic diagram instead of a photo until the dataset is configured.

Set `USE_DATASET_REFERENCE_IMAGES=false` in `.env` to always use the
generated SVG cards instead (e.g. for a fully offline/no-credentials demo
environment).

Everything is driven by `label`, so adding new letters/classes never
requires touching this file or hardcoding a path.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Optional

from app.core.config import settings
from app.services.course.asl_handshapes import get_description
from app.services.course.reference_image_generator import generate_reference_svg

logger = logging.getLogger("asl_pipeline.reference_images")

USE_DATASET_REFERENCE_IMAGES = os.getenv("USE_DATASET_REFERENCE_IMAGES", "true").lower() == "true"


class ReferenceImageService:
    def __init__(self) -> None:
        self._dataset_base_path: Optional[Path] = None
        self._dataset_unavailable = False

    def get_description(self, label: str) -> str:
        return get_description(label)

    def get_reference_svg(self, label: str) -> str:
        """Returns the generated SVG handshape card as a string (cached to
        disk on first render). This is the primary, default image source."""
        letter = label.upper() if len(label) == 1 else label
        cache_path = settings.ASL_IMAGES_DIR / f"{letter}.svg"
        if cache_path.exists():
            return cache_path.read_text(encoding="utf-8")

        svg = generate_reference_svg(letter)
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(svg, encoding="utf-8")
        return svg

    def get_reference_image_path(self, label: str) -> Path:
        """
        Returns a filesystem path to a reference image for `label`.

        If `USE_DATASET_REFERENCE_IMAGES=true` and the Kaggle dataset is
        reachable, returns a real dataset photo (legacy behavior).
        Otherwise (the default), returns the generated SVG card.
        """
        if USE_DATASET_REFERENCE_IMAGES:
            cache_path = settings.REFERENCE_IMAGES_DIR / f"{label}.png"
            if cache_path.exists():
                return cache_path

            dataset_image = self._find_dataset_image(label)
            if dataset_image is not None:
                return dataset_image

            logger.warning(
                "USE_DATASET_REFERENCE_IMAGES=true but the dataset is unavailable for '%s' -- "
                "falling back to the generated SVG reference card.",
                label,
            )

        letter = label.upper() if len(label) == 1 else label
        cache_path = settings.ASL_IMAGES_DIR / f"{letter}.svg"
        if not cache_path.exists():
            self.get_reference_svg(letter)  # renders + caches it
        return cache_path

    # ------------------------------------------------------------------ #
    # Legacy dataset path (opt-in only) -- unchanged behavior, preserved
    # for backward compatibility.
    # ------------------------------------------------------------------ #
    def _find_dataset_image(self, label: str) -> Optional[Path]:
        if self._dataset_unavailable:
            return None

        try:
            base_path = self._resolve_dataset_base_path()
        except Exception as exc:
            logger.warning(
                "ASL-Alphabet Kaggle dataset unavailable (%s). Falling back to the generated "
                "SVG reference card. Configure KAGGLE_USERNAME/KAGGLE_KEY to enable real "
                "dataset images.",
                exc,
            )
            self._dataset_unavailable = True
            return None

        class_dir = base_path / label
        if not class_dir.is_dir():
            return None

        for f in sorted(class_dir.iterdir()):
            if f.suffix.lower() in (".png", ".jpg", ".jpeg"):
                return f
        return None

    def _resolve_dataset_base_path(self) -> Path:
        if self._dataset_base_path is not None:
            return self._dataset_base_path

        import kagglehub

        path = Path(kagglehub.dataset_download(settings.KAGGLE_DATASET_SLUG))
        candidates = [
            path / "asl_alphabet_train" / "asl_alphabet_train",
            path / "asl_alphabet_train",
            path,
        ]
        for candidate in candidates:
            if candidate.is_dir() and any(p.is_dir() for p in candidate.iterdir()):
                self._dataset_base_path = candidate
                return candidate

        raise FileNotFoundError(f"Could not locate class folders under {path}")
