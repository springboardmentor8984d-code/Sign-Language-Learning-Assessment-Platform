from __future__ import annotations

from typing import List

from pydantic import BaseModel


class AlphabetItem(BaseModel):
    label: str
    description: str
    reference_image_url: str
    progress: float = 0.0


class CourseUnit(BaseModel):
    id: str
    title: str
    description: str
    items: List[AlphabetItem]
