"""
Video pipeline API routes for Pivot 5 TikTok/Reels generation.

Endpoints:
- POST /video/generate - Start video generation job
- GET /video/jobs/{job_id} - Get job status/progress
- GET /video/list - List recent videos
- GET /video/{video_id} - Get single video details
- POST /video/publish/{video_id} - Publish video to platforms
"""
import logging
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services.supabase import get_supabase_client
from app.services.execution_logger import ExecutionLogger

logger = logging.getLogger(__name__)
router = APIRouter()

# Default test user UUID (matches other routes)
TEST_USER_ID = "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11"


class GenerateVideoRequest(BaseModel):
    """Optional request body for video generation."""
    user_id: Optional[str] = None


class PublishVideoRequest(BaseModel):
    """Request body for video publishing."""
    platforms: list[str] = ["tiktok", "instagram"]


class VideoJobResponse(BaseModel):
    """Response model for video job status."""
    id: str
    status: str
    current_step: Optional[str] = None
    progress_percent: int = 0
    stories_count: Optional[int] = None
    clips_animated: int = 0
    error_message: Optional[str] = None
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    created_at: str


@router.post("/generate")
async def generate_video(
    request: GenerateVideoRequest = None,
    user_id: str = TEST_USER_ID
):
    """
    Start a new video generation job.

    Creates a video_jobs record and queues the background task.
    Returns the job_id for polling progress.
    """
    supabase = get_supabase_client()

    # Use request user_id if provided
    actual_user_id = request.user_id if request and request.user_id else user_id

    # Create video job record
    job_data = {
        "user_id": actual_user_id,
        "status": "pending",
        "progress_percent": 0,
    }

    job_response = supabase.table("video_jobs").insert(job_data).execute()

    if not job_response.data:
        raise HTTPException(status_code=500, detail="Failed to create video job")

    job_id = job_response.data[0]["id"]

    # Queue the background job
    from app.jobs.tasks import generate_video_background
    rq_job = generate_video_background.delay(job_id)

    logger.info(f"Video generation job {job_id} queued (RQ: {rq_job.id})")

    return {
        "success": True,
        "job_id": job_id,
        "rq_job_id": rq_job.id,
        "status": "queued",
        "message": "Video generation started. Poll /video/jobs/{job_id} for progress."
    }


@router.get("/jobs/{job_id}")
async def get_video_job(job_id: str, user_id: str = TEST_USER_ID):
    """
    Get the status and progress of a video generation job.

    Frontend should poll this endpoint every 5-10 seconds during generation.
    """
    supabase = get_supabase_client()

    response = supabase.table("video_jobs") \
        .select("*") \
        .eq("id", job_id) \
        .eq("user_id", user_id) \
        .single() \
        .execute()

    if not response.data:
        raise HTTPException(status_code=404, detail="Video job not found")

    job = response.data

    # If completed, include the video post info
    video_post = None
    if job["status"] == "completed":
        video_response = supabase.table("video_posts") \
            .select("id, video_url, thumbnail_url, subject_line, title_date") \
            .eq("job_id", job_id) \
            .single() \
            .execute()

        if video_response.data:
            video_post = video_response.data

    return {
        "job": job,
        "video_post": video_post
    }


@router.get("/list")
async def list_videos(
    user_id: str = TEST_USER_ID,
    status: Optional[str] = None,
    limit: int = 20
):
    """
    List recent generated videos for the user.

    Optionally filter by status: pending_review, approved, published, rejected
    """
    supabase = get_supabase_client()

    query = supabase.table("video_posts") \
        .select("*, video_jobs(status, current_step, progress_percent)") \
        .eq("user_id", user_id) \
        .order("created_at", desc=True) \
        .limit(limit)

    if status:
        query = query.eq("status", status)

    response = query.execute()

    return {"videos": response.data or []}


@router.get("/jobs")
async def list_video_jobs(
    user_id: str = TEST_USER_ID,
    status: Optional[str] = None,
    limit: int = 20
):
    """
    List video generation jobs for the user.

    Useful for seeing job history and any failed jobs.
    """
    supabase = get_supabase_client()

    query = supabase.table("video_jobs") \
        .select("*") \
        .eq("user_id", user_id) \
        .order("created_at", desc=True) \
        .limit(limit)

    if status:
        query = query.eq("status", status)

    response = query.execute()

    return {"jobs": response.data or []}


@router.get("/{video_id}")
async def get_video(video_id: str, user_id: str = TEST_USER_ID):
    """Get details of a specific generated video."""
    supabase = get_supabase_client()

    response = supabase.table("video_posts") \
        .select("*, video_jobs(*)") \
        .eq("id", video_id) \
        .eq("user_id", user_id) \
        .single() \
        .execute()

    if not response.data:
        raise HTTPException(status_code=404, detail="Video not found")

    return response.data


@router.post("/{video_id}/approve")
async def approve_video(video_id: str, user_id: str = TEST_USER_ID):
    """Approve a video for publishing."""
    supabase = get_supabase_client()

    # Verify video exists and belongs to user
    video = supabase.table("video_posts") \
        .select("id, status") \
        .eq("id", video_id) \
        .eq("user_id", user_id) \
        .single() \
        .execute()

    if not video.data:
        raise HTTPException(status_code=404, detail="Video not found")

    if video.data["status"] != "pending_review":
        raise HTTPException(status_code=400, detail=f"Video status is {video.data['status']}, expected pending_review")

    # Update status to approved
    supabase.table("video_posts") \
        .update({"status": "approved"}) \
        .eq("id", video_id) \
        .execute()

    return {"success": True, "message": "Video approved", "status": "approved"}


@router.post("/{video_id}/reject")
async def reject_video(video_id: str, user_id: str = TEST_USER_ID):
    """Reject a video (won't be published)."""
    supabase = get_supabase_client()

    # Verify video exists and belongs to user
    video = supabase.table("video_posts") \
        .select("id, status") \
        .eq("id", video_id) \
        .eq("user_id", user_id) \
        .single() \
        .execute()

    if not video.data:
        raise HTTPException(status_code=404, detail="Video not found")

    # Update status to rejected
    supabase.table("video_posts") \
        .update({"status": "rejected"}) \
        .eq("id", video_id) \
        .execute()

    return {"success": True, "message": "Video rejected", "status": "rejected"}


@router.post("/{video_id}/publish")
async def publish_video(
    video_id: str,
    request: PublishVideoRequest = None,
    user_id: str = TEST_USER_ID
):
    """
    Publish a video to social platforms via Ayrshare.

    Platforms: tiktok, instagram (Reels)
    Video must be approved before publishing.
    """
    supabase = get_supabase_client()

    platforms = request.platforms if request else ["tiktok", "instagram"]

    # Start execution logging
    exec_logger = ExecutionLogger(user_id)
    log_id = exec_logger.start_execution(
        execution_type="video_publish",
        post_id=video_id,
        platforms=platforms,
        metadata={"source": "manual"}
    )

    try:
        # Get video details
        video = supabase.table("video_posts") \
            .select("*") \
            .eq("id", video_id) \
            .eq("user_id", user_id) \
            .single() \
            .execute()

        if not video.data:
            raise HTTPException(status_code=404, detail="Video not found")

        if video.data["status"] not in ["approved", "pending_review"]:
            raise HTTPException(
                status_code=400,
                detail=f"Video status is {video.data['status']}, must be approved or pending_review"
            )

        # Queue the publishing job
        from app.jobs.tasks import publish_video_to_platforms
        rq_job = publish_video_to_platforms.delay(video_id, platforms, log_id)

        logger.info(f"Video publish job queued for {video_id} to {platforms}")

        # Note: The background task will call complete_execution or fail_execution
        # We mark the log with queued status in metadata
        exec_logger.complete_execution(
            log_id=log_id,
            result_data={
                "rq_job_id": rq_job.id,
                "status": "queued",
            },
            metadata_update={"background_job": True}
        )

        return {
            "success": True,
            "video_id": video_id,
            "rq_job_id": rq_job.id,
            "platforms": platforms,
            "message": f"Publishing to {', '.join(platforms)}..."
        }

    except HTTPException as e:
        exec_logger.fail_execution(log_id=log_id, error_message=str(e.detail))
        raise

    except Exception as e:
        exec_logger.fail_execution(log_id=log_id, error_message=str(e))
        raise HTTPException(status_code=500, detail=str(e))
