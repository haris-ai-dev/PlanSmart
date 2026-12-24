"""Weekly AI productivity feedback: generation, validation, storage in Weekly_Progress and retrieval."""
import json
from datetime import date

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.exceptions import BusinessRuleError, NotFoundError
from app.models import WeeklyProgress
from app.schemas.ai import AIFeedbackReport
from app.schemas.analytics import WeeklyAnalytics, WeeklyFeedback
from app.services import ai_service, analytics_service
from app.services.ai_client import get_ai_provider


def _stats(a: WeeklyAnalytics) -> dict:
    return {"total_study_minutes": a.total_study_minutes, "completed_tasks": a.completed_tasks,
            "pending_tasks": a.pending_tasks, "missed_tasks": a.missed_tasks}


def _load(row: WeeklyProgress | None):
    """Return (report, meta) from the stored JSON, or None if nothing valid is stored."""
    if row is None or not row.ai_feedback:
        return None
    try:
        data = json.loads(row.ai_feedback)
        return AIFeedbackReport.model_validate(data["report"]), data["meta"]
    except (ValueError, KeyError, TypeError, ValidationError):
        return None


def get_weekly_feedback(db: Session, user, week_of: date | None = None, refresh: bool = False,
                        generate: bool = True) -> WeeklyFeedback:
    # Reuses the existing analytics service; it also keeps the Weekly_Progress snapshot current.
    summary = analytics_service.weekly_analytics(db, user, week_of)
    row = db.scalar(select(WeeklyProgress).where(WeeklyProgress.user_id == user.id, WeeklyProgress.week_start == summary.week_start))
    stored = _load(row)
    stats = _stats(summary)

    if stored and not refresh:
        report, meta = stored
        return _response(summary, report, meta, stale=meta.get("stats") != stats)

    if not generate and not refresh:
        # Read-only mode used by the dashboard: never triggers an AI request.
        raise NotFoundError("No AI feedback has been generated for this week yet.", code="FEEDBACK_NOT_GENERATED")

    if not (summary.completed_tasks or summary.pending_tasks or summary.missed_tasks or summary.total_study_minutes):
        raise BusinessRuleError("There is no study activity for this week yet. Schedule or complete some study sessions first.",
                                code="NO_WEEKLY_DATA")

    provider = get_ai_provider()
    ai_service.consume_quota(user.id)
    payload = ai_service.build_feedback_input(summary, user.daily_study_hours * 60)
    report = ai_service.request_weekly_report(provider, payload)  # validated before anything is stored

    meta = {"generated_at": clock.utcnow().isoformat(), "provider": provider.name, "model": provider.model, "stats": stats}
    row.ai_feedback = json.dumps({"report": report.model_dump(mode="json"), "meta": meta}, ensure_ascii=False)
    db.commit()
    return _response(summary, report, meta, stale=False)


def _response(summary, report, meta, stale: bool) -> WeeklyFeedback:
    return WeeklyFeedback(
        week_start=summary.week_start, status="available", ai_available=ai_service.ai_is_configured(), stale=stale,
        generated_at=meta.get("generated_at"), provider=meta.get("provider"), model=meta.get("model"),
        report=report, summary=summary,
    )
