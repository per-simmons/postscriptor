"""
Processing job management endpoints.
"""
from fastapi import APIRouter, HTTPException

from app.services.supabase import get_supabase_client

router = APIRouter()

# Default test user UUID
TEST_USER_ID = "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11"


@router.get("")
async def list_jobs(
    user_id: str = TEST_USER_ID,
    status: str = None,
    limit: int = 50
):
    """List processing jobs for the current user."""
    supabase = get_supabase_client()

    query = supabase.table("processing_jobs") \
        .select("*, rss_feeds!inner(user_id, feed_title)") \
        .eq("rss_feeds.user_id", user_id) \
        .order("created_at", desc=True) \
        .limit(limit)

    if status:
        query = query.eq("status", status)

    response = query.execute()

    return {"jobs": response.data}


@router.get("/{job_id}")
async def get_job(job_id: str, user_id: str = TEST_USER_ID):
    """Get details of a specific processing job."""
    supabase = get_supabase_client()

    response = supabase.table("processing_jobs") \
        .select("*, rss_feeds!inner(user_id, feed_title)") \
        .eq("id", job_id) \
        .eq("rss_feeds.user_id", user_id) \
        .single() \
        .execute()

    if not response.data:
        raise HTTPException(status_code=404, detail="Job not found")

    return response.data


@router.post("/{job_id}/retry")
async def retry_job(job_id: str, user_id: str = TEST_USER_ID):
    """Retry a failed job."""
    supabase = get_supabase_client()

    # Get the job
    job_response = supabase.table("processing_jobs") \
        .select("*, rss_feeds!inner(user_id)") \
        .eq("id", job_id) \
        .eq("rss_feeds.user_id", user_id) \
        .single() \
        .execute()

    if not job_response.data:
        raise HTTPException(status_code=404, detail="Job not found")

    if job_response.data["status"] != "failed":
        raise HTTPException(status_code=400, detail="Can only retry failed jobs")

    # Reset status and re-queue
    supabase.table("processing_jobs") \
        .update({"status": "pending", "error_message": None}) \
        .eq("id", job_id) \
        .execute()

    # Queue the processing job
    from app.jobs.tasks import process_newsletter
    rq_job = process_newsletter.delay(job_id)

    return {
        "message": "Job queued for retry",
        "job_id": job_id,
        "rq_job_id": rq_job.id
    }


@router.delete("/{job_id}")
async def cancel_job(job_id: str, user_id: str = TEST_USER_ID):
    """Cancel a pending job."""
    supabase = get_supabase_client()

    # Get the job
    job_response = supabase.table("processing_jobs") \
        .select("*, rss_feeds!inner(user_id)") \
        .eq("id", job_id) \
        .eq("rss_feeds.user_id", user_id) \
        .single() \
        .execute()

    if not job_response.data:
        raise HTTPException(status_code=404, detail="Job not found")

    if job_response.data["status"] not in ["pending", "processing"]:
        raise HTTPException(status_code=400, detail="Can only cancel pending or processing jobs")

    # Update status to cancelled
    supabase.table("processing_jobs") \
        .update({"status": "cancelled"}) \
        .eq("id", job_id) \
        .execute()

    return {"message": "Job cancelled"}
