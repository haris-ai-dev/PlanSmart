from datetime import date

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import get_current_user
from app.models import User
from app.schemas.pomodoro import PomodoroCreate, PomodoroHistory, PomodoroOut
from app.services import pomodoro_service

router = APIRouter(prefix="/pomodoro", tags=["Pomodoro"])


@router.post("", response_model=PomodoroOut, status_code=status.HTTP_201_CREATED)
def record(data: PomodoroCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return pomodoro_service.record(db, user, data)


@router.get("", response_model=PomodoroHistory)
def history(date_from: date | None = None, date_to: date | None = None,
            user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return pomodoro_service.history(db, user, date_from, date_to)
