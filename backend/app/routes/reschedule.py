from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import get_current_user
from app.models import User
from app.schemas.reschedule import RescheduleRequest, RescheduleResponse
from app.services import reschedule_service

router = APIRouter(prefix="/reschedule", tags=["Rescheduling"])


@router.post("", response_model=RescheduleResponse)
def reschedule(data: RescheduleRequest | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Moves missed sessions into free slots. Use dry_run=true to preview without saving."""
    return reschedule_service.reschedule_missed(db, user, data or RescheduleRequest())
