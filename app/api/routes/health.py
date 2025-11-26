"""
Health check endpoints.
"""
from fastapi import APIRouter
from redis import Redis

from app.config import get_settings

router = APIRouter()


@router.get("/health")
async def health_check():
    """Basic health check."""
    return {"status": "healthy"}


@router.get("/status")
async def detailed_status():
    """Detailed status including dependencies."""
    settings = get_settings()

    status = {
        "app": {
            "name": settings.app_name,
            "env": settings.app_env,
            "status": "running"
        },
        "redis": {"status": "unknown"},
        "supabase": {"status": "configured" if settings.supabase_url else "not_configured"},
        "gemini": {"status": "configured" if settings.gemini_api_key else "not_configured"},
    }

    # Check Redis connection
    try:
        redis_client = Redis.from_url(settings.redis_url)
        redis_client.ping()
        status["redis"]["status"] = "connected"

        # Get queue stats
        from rq import Queue
        q = Queue(connection=redis_client)
        status["redis"]["queue"] = {
            "pending_jobs": len(q),
            "failed_jobs": q.failed_job_registry.count,
        }
    except Exception as e:
        status["redis"]["status"] = "disconnected"
        status["redis"]["error"] = str(e)

    return status
