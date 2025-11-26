#!/usr/bin/env python3
"""
Cron script to poll all active RSS feeds for new articles.
Runs via Render cron job every 5 minutes.
"""
import os
import sys

# Add parent directory to path so we can import app modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from redis import Redis
from rq import Queue

from app.config import get_settings
from app.services.supabase import get_supabase_client


def poll_all_feeds():
    """Poll all active feeds and queue processing jobs for new articles."""
    settings = get_settings()
    supabase = get_supabase_client()

    # Connect to Redis
    redis_conn = Redis.from_url(settings.redis_url)
    queue = Queue(connection=redis_conn)

    print("🔄 Starting RSS feed poll...")

    # Get all active feeds
    response = supabase.table("feeds").select("*").eq("is_active", True).execute()
    feeds = response.data or []

    print(f"📋 Found {len(feeds)} active feeds")

    jobs_queued = 0

    for feed in feeds:
        try:
            # Import here to avoid circular imports
            from app.jobs.tasks import poll_feed_task

            # Queue the poll job for this feed
            job = queue.enqueue(
                poll_feed_task,
                feed["id"],
                job_timeout="10m"
            )

            print(f"✅ Queued poll job for feed: {feed.get('feed_title', feed['id'])}")
            jobs_queued += 1

        except Exception as e:
            print(f"❌ Failed to queue job for feed {feed['id']}: {e}")

    print(f"✅ Poll complete. Queued {jobs_queued} jobs.")
    return jobs_queued


if __name__ == "__main__":
    poll_all_feeds()
