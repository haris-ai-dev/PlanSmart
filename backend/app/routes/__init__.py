from fastapi import APIRouter

from app.routes import ai, analytics, auth, exams, pomodoro, reschedule, study_plans, study_sessions, subjects, tasks

api_router = APIRouter(prefix="/api")
for module in (auth, ai, subjects, exams, study_plans, study_sessions, tasks, pomodoro, reschedule, analytics):
    api_router.include_router(module.router)
