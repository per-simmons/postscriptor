#!/usr/bin/env python
"""
RQ Worker - processes background jobs.

Run with: python -m scripts.worker
"""
import sys
from redis import Redis
from rq import Worker, Queue, Connection

from app.config import get_settings


def main():
    """Start the RQ worker."""
    settings = get_settings()

    print("=" * 50)
    print("POSTSCRIPTOR WORKER")
    print("=" * 50)
    print(f"Redis URL: {settings.redis_url}")
    print("Queues: default, high")
    print("=" * 50)

    # Connect to Redis
    redis_conn = Redis.from_url(settings.redis_url)

    # Define queues to listen on (high priority first)
    queues = [
        Queue('high', connection=redis_conn),
        Queue('default', connection=redis_conn),
    ]

    # Start worker
    with Connection(redis_conn):
        worker = Worker(queues)
        worker.work(with_scheduler=False)


if __name__ == "__main__":
    main()
