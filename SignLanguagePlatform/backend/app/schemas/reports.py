from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class ReportRequest(BaseModel):
    format: Literal["json", "pdf", "excel"] = "json"
