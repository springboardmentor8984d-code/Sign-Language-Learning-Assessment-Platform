from __future__ import annotations

from typing import Dict, List

from pydantic import BaseModel


class LetterStat(BaseModel):
    label: str
    attempts: int
    correct: int
    accuracy: float


class RecentAttemptOut(BaseModel):
    expected_label: str
    predicted_label: str
    confidence: float
    is_correct: bool
    created_at: str


class TrendPoint(BaseModel):
    date: str
    accuracy: float
    average_confidence: float
    attempts: int


class AnalyticsSummary(BaseModel):
    total_attempts: int
    overall_accuracy: float
    average_confidence: float
    average_inference_time: float
    todays_accuracy: float
    practice_sessions: int
    daily_streak: int
    weakest_letters: List[LetterStat]
    strongest_letters: List[LetterStat]
    most_mistaken_letters: List[LetterStat]
    recent_attempts: List[RecentAttemptOut]
    accuracy_trend: List[TrendPoint]
    mistake_distribution: Dict[str, int]
