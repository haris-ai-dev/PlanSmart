from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import get_current_user
from app.models import User
from app.schemas.analytics import WeeklyAnalytics, WeeklyFeedback
from app.services import analytics_service, feedback_service

router = APIRouter(tags=["Analytics & Feedback"])


@router.get("/analytics/weekly", response_model=WeeklyAnalytics)
def weekly(week_of: date | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Statistics for the Monday-Sunday week containing `week_of` (default: this week)."""
    return analytics_service.weekly_analytics(db, user, week_of)


@router.get("/feedback/weekly", response_model=WeeklyFeedback)
def feedback(week_of: date | None = None, refresh: bool = False, generate: bool = True,
             user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Stored AI report for the week. Generated on first request; `refresh=true` forces a new AI request.
    `generate=false` only reads a stored report (404 FEEDBACK_NOT_GENERATED if none) and never calls the AI."""
    return feedback_service.get_weekly_feedback(db, user, week_of, refresh, generate)
