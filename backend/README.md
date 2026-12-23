# PlanSmart Backend

FastAPI + SQLAlchemy + SQLite, with Groq / Gemini AI integration.

    pip install -r requirements-dev.txt
    copy .env.example .env            # then edit .env
    uvicorn app.main:app --reload     # API docs: http://localhost:8000/docs
    pytest                            # automated tests (AI is mocked, no key needed)
    python -m scripts.check_ai        # live AI connectivity check (needs AI_API_KEY)

Layers: `routes` -> `services` -> `models`. Validation in `schemas`, auth in `middleware/auth.py`,
errors in `core/exceptions.py`.

## AI (Phase 7)
| Endpoint | Purpose |
|---|---|
| POST /api/study-plans/generate | AI timetable (`use_ai=false` gives the rule-based one) |
| POST /api/study-plans/save | Save an approved timetable |
| GET /api/feedback/weekly | Stored AI weekly report; generated on first request, `?refresh=true` regenerates |
| GET /api/ai/status | Provider, model and usage (never the key) |

Files: `services/ai_client.py` (Groq/Gemini HTTP, retries), `services/ai_prompts.py` (prompts),
`services/ai_service.py` (parsing, validation, usage limit), `services/feedback_service.py`, `schemas/ai.py`.
The API key lives only in `backend/.env`. AI output is validated before anything is shown or stored.
