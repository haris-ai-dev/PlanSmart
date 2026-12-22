from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import get_current_user
from app.models import User
from app.schemas.planning import PlanGenerateRequest, PlanGenerateResponse, PlanSaveRequest, PlanSaveResponse
from app.services import planning_service

router = APIRouter(prefix="/study-plans", tags=["Study Planner"])


@router.post("/generate", response_model=PlanGenerateResponse)
def generate(data: PlanGenerateRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Returns a proposed timetable without saving it. Set use_ai=true for AI generation (Phase 7)."""
    return planning_service.generate_plan(db, user, data)


@router.post("/save", response_model=PlanSaveResponse, status_code=status.HTTP_201_CREATED)
def save(data: PlanSaveRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return planning_service.save_plan(db, user, data)
