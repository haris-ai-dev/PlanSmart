from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import get_current_user
from app.models import User
from app.schemas.exam import ExamCreate, ExamOut, ExamUpdate
from app.services import subject_service

router = APIRouter(prefix="/exams", tags=["Exams"])


@router.get("", response_model=list[ExamOut])
def list_exams(subject_id: int | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return subject_service.list_exams(db, user, subject_id)


@router.post("", response_model=ExamOut, status_code=status.HTTP_201_CREATED)
def create_exam(data: ExamCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return subject_service.create_exam(db, user, data)


@router.put("/{exam_id}", response_model=ExamOut)
def update_exam(exam_id: int, data: ExamUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return subject_service.update_exam(db, user, exam_id, data)


@router.delete("/{exam_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_exam(exam_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    subject_service.delete_exam(db, user, exam_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
