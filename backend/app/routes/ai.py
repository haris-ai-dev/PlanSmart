from fastapi import APIRouter, Depends

from app.config import get_settings
from app.middleware.auth import get_current_user
from app.models import User
from app.services import ai_service

router = APIRouter(prefix="/ai", tags=["AI"])


@router.get("/status")
def ai_status(user: User = Depends(get_current_user)):
    """Configuration and usage overview. Never returns the API key and makes no AI request."""
    s = get_settings()
    return {
        "configured": ai_service.ai_is_configured(),
        "provider": s.ai_provider,
        "model": s.resolved_ai_model or None,
        "timeout_seconds": s.ai_timeout_seconds,
        "hourly_request_limit": s.ai_max_requests_per_hour,
        "requests_used_last_hour": ai_service.usage_for(user.id),
    }
