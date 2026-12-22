# PlanSmart Backend

FastAPI + SQLAlchemy + SQLite. Run from this folder with the virtual environment active.

    pip install -r requirements-dev.txt
    copy .env.example .env
    uvicorn app.main:app --reload     # API docs: http://localhost:8000/docs
    pytest                            # run the automated tests

Layers: `routes` (HTTP endpoints) -> `services` (business logic) -> `models` (SQLAlchemy tables).
Validation lives in `schemas`, authentication in `middleware/auth.py`, errors in `core/exceptions.py`.
