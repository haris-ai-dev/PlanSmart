from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import get_current_user
from app.models import SessionStatus, User
from app.schemas.task import SessionOut
from app.services import session_service

router = APIRouter(prefix="/study-sessions", tags=["Calendar"])


@router.get("", response_model=list[SessionOut])
def list_sessions(
    date_from: date | None = None, date_to: date | None = None,
    status: SessionStatus | None = None, subject_id: int | None = None,
    user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    return session_service.list_sessions(db, user, date_from, date_to, status, subject_id)
