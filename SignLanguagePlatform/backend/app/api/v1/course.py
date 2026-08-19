from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, Response

from app.schemas.course import AlphabetItem, CourseUnit
from app.services.course.reference_image_service import ReferenceImageService

router = APIRouter(prefix="/api/v1/course", tags=["Course"])
reference_image_service = ReferenceImageService()

ALPHABET = [chr(c) for c in range(ord("A"), ord("Z") + 1)]


@router.get("/units", response_model=list[CourseUnit])
async def list_units() -> list[CourseUnit]:
    items = [
        AlphabetItem(
            label=letter,
            description=reference_image_service.get_description(letter),
            reference_image_url=f"/api/v1/course/reference-image/{letter}",
        )
        for letter in ALPHABET
    ]
    return [
        CourseUnit(
            id="unit-alphabet",
            title="Unit 1 - The ASL Alphabet",
            description="Learn all 26 static letter handshapes from the ASL Alphabet dataset.",
            items=items,
        )
    ]


@router.get("/alphabet/{label}", response_model=AlphabetItem)
async def get_alphabet_item(label: str) -> AlphabetItem:
    label = label.upper()
    if label not in ALPHABET:
        raise HTTPException(status_code=404, detail=f"Unknown letter: {label}")
    return AlphabetItem(
        label=label,
        description=reference_image_service.get_description(label),
        reference_image_url=f"/api/v1/course/reference-image/{label}",
    )


@router.get("/reference-image/{label}")
async def get_reference_image(label: str):
    """
    Returns the reference image for `label`. Default source is a
    generated SVG handshape card (see reference_image_generator.py);
    served directly as `image/svg+xml` so no on-disk file round-trip is
    needed for the common case. Falls back to `FileResponse` only when
    `USE_DATASET_REFERENCE_IMAGES=true` and a real dataset photo (.png)
    was resolved instead.
    """
    try:
        path = reference_image_service.get_reference_image_path(label)
    except Exception as exc:
        raise HTTPException(status_code=404, detail=f"No reference image for '{label}': {exc}") from exc

    if path.suffix.lower() == ".svg":
        return Response(content=path.read_text(encoding="utf-8"), media_type="image/svg+xml")
    return FileResponse(path)
