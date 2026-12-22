from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import get_current_user
from app.models import TaskStatus, User
from app.schemas.task import TaskCreate, TaskOut, TaskStatusUpdate
from app.services import task_service

router = APIRouter(prefix="/tasks", tags=["Tasks"])


@router.get("", response_model=list[TaskOut])
def list_tasks(status: TaskStatus | None = None, subject_id: int | None = None,
               user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return task_service.list_tasks(db, user, status, subject_id)


@router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(data: TaskCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return task_service.create_task(db, user, data)


@router.patch("/{task_id}", response_model=TaskOut)
def update_status(task_id: int, data: TaskStatusUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return task_service.update_task_status(db, user, task_id, data.status)
