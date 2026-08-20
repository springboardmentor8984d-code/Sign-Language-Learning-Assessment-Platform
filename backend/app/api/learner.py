from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.database.session import get_db
from backend.app.core.dependencies import get_current_user
from backend.app.models.user import User
from backend.app.schemas.learner import (
    LearnerProfileCreate,
    LearnerProfileUpdate,
    LearnerProfileResponse,
)
from backend.app.services.learner_service import LearnerService

router = APIRouter(
    prefix="/profile",
    tags=["Learner Profile"]
)

learner_service = LearnerService()


@router.post(
    "",
    response_model=LearnerProfileResponse
)
def create_profile(
    profile: LearnerProfileCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    try:
        return learner_service.create_profile(
            db,
            current_user.user_id,
            profile
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


@router.get(
    "/me",
    response_model=LearnerProfileResponse
)
def get_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    try:
        return learner_service.get_profile(
            db,
            current_user.user_id
        )

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )


@router.put(
    "/me",
    response_model=LearnerProfileResponse
)
def update_profile(
    profile: LearnerProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    try:
        return learner_service.update_profile(
            db,
            current_user.user_id,
            profile
        )

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )