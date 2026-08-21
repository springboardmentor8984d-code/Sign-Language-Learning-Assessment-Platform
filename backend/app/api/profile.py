"""
profile.py
------------
Sprint 4 / Phase 12: learner profile management, built on Sprint 3's
existing LearnerProfile model.

Object-level authorization note (Phase 16): both routes act only on
`current_user["id"]` from the verified JWT - there is no `user_id`
path/query parameter here for a client to substitute another learner's
id into, so there is nothing to bypass.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.repositories.profile_repository import ProfileRepository
from app.schemas.auth import ProfileResponse, ProfileUpdateRequest
from app.services.auth_dependency import get_current_active_user

router = APIRouter(tags=["profile"])


def _to_response(profile) -> ProfileResponse:
    return ProfileResponse(
        user_id=profile.user_id,
        preferred_language=profile.preferred_language,
        learning_level=profile.learning_level,
        learning_goals=profile.learning_goals,
    )


@router.get("/profile", response_model=ProfileResponse)
def get_profile(current_user: dict = Depends(get_current_active_user), db: Session = Depends(get_db)):
    profile = ProfileRepository(db).get_or_create(current_user["id"])
    db.commit()
    return _to_response(profile)


@router.patch("/profile", response_model=ProfileResponse)
def update_profile(
    payload: ProfileUpdateRequest,
    current_user: dict = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """
    Phase 12: `ProfileUpdateRequest` only has `preferred_language`,
    `learning_level`, and `learning_goals` fields - `role`,
    `password_hash`, `is_active`, and any administrator flag are not
    present on the schema at all, so there is no way to submit them
    here regardless of what a client sends in the JSON body.
    """
    repo = ProfileRepository(db)
    profile = repo.get_or_create(current_user["id"])
    repo.update(
        profile,
        preferred_language=payload.preferred_language,
        learning_level=payload.learning_level,
        learning_goals=payload.learning_goals,
    )
    db.commit()
    return _to_response(profile)
