"""
RQ Scheduler configuration for periodic RSS polling.
"""
from datetime import datetime, timedelta
from redis import Redis
from rq import Queue
from rq_scheduler import Scheduler

from app.config import get_settings


def get_redis_connection() -> Redis:
    """Get Redis connection."""
    settings = get_settings()
    return Redis.from_url(settings.redis_url)


def get_queue(name: str = "default") -> Queue:
    """Get RQ queue."""
    return Queue(name, connection=get_redis_connection())


def get_scheduler() -> Scheduler:
    """Get RQ scheduler."""
    return Scheduler(connection=get_redis_connection())


def init_scheduler():
    """
    Initialize the scheduler with periodic jobs.
    Called on application startup.
    """
    settings = get_settings()
    scheduler = get_scheduler()

    # Clear existing scheduled jobs (to avoid duplicates on restart)
    for job in scheduler.get_jobs():
        scheduler.cancel(job)

    # Schedule RSS polling every N minutes
    from app.jobs.tasks import poll_all_feeds

    scheduler.schedule(
        scheduled_time=datetime.utcnow(),  # Start immediately
        func=poll_all_feeds,
        interval=settings.rss_poll_interval_minutes * 60,  # Convert to seconds
        repeat=None,  # Repeat forever
        queue_name='default',
        meta={'description': 'Poll all active RSS feeds'}
    )

    print(f"✅ Scheduler initialized - RSS polling every {settings.rss_poll_interval_minutes} minutes")
