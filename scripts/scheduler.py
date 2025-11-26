#!/usr/bin/env python
"""
RQ Scheduler - handles periodic jobs like RSS polling.

Run with: python -m scripts.scheduler
"""
from app.config import get_settings
from app.jobs.scheduler import init_scheduler, get_scheduler


def main():
    """Start the RQ scheduler."""
    settings = get_settings()

    print("=" * 50)
    print("POSTSCRIPTOR SCHEDULER")
    print("=" * 50)
    print(f"Redis URL: {settings.redis_url}")
    print(f"RSS Poll Interval: {settings.rss_poll_interval_minutes} minutes")
    print("=" * 50)

    # Initialize scheduler with periodic jobs
    init_scheduler()

    # Get scheduler and run
    scheduler = get_scheduler()

    print("\nScheduler running. Press Ctrl+C to stop.\n")

    # Run the scheduler (blocks)
    scheduler.run()


if __name__ == "__main__":
    main()
