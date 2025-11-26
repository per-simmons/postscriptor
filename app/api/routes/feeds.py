"""
RSS Feed management endpoints.
"""
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, HttpUrl

from app.services.supabase import get_supabase_client
from app.core.rss_discovery import discover_rss_feed

router = APIRouter()


# ----- Pydantic Models -----

class FeedCreate(BaseModel):
    """Request model for creating a new feed."""
    newsletter_url: HttpUrl  # User enters their newsletter URL
    newsletter_name: Optional[str] = None
    carousel_style: str = "minimal"
    max_slides: int = 10
    default_platforms: list[str] = ["instagram"]


class FeedUpdate(BaseModel):
    """Request model for updating a feed."""
    newsletter_name: Optional[str] = None
    is_active: Optional[bool] = None
    polling_interval_minutes: Optional[int] = None
    carousel_style: Optional[str] = None
    max_slides: Optional[int] = None
    default_platforms: Optional[list[str]] = None


class FeedResponse(BaseModel):
    """Response model for a feed."""
    id: str
    feed_url: str
    newsletter_name: str
    platform_detected: Optional[str]
    is_active: bool
    last_polled_at: Optional[str]
    created_at: str


# ----- Endpoints -----

@router.get("")
async def list_feeds(user_id: str = "test-user"):  # TODO: Get from auth
    """List all feeds for the current user."""
    supabase = get_supabase_client()

    response = supabase.table("rss_feeds") \
        .select("*") \
        .eq("user_id", user_id) \
        .order("created_at", desc=True) \
        .execute()

    return {"feeds": response.data}


@router.post("")
async def create_feed(feed: FeedCreate, user_id: str = "test-user"):
    """
    Add a new RSS feed.

    1. Auto-discover RSS feed from newsletter URL
    2. Validate the feed has entries
    3. Save to database
    """
    # Step 1: Discover RSS feed
    discovery_result = await discover_rss_feed(str(feed.newsletter_url))

    if not discovery_result["success"]:
        raise HTTPException(
            status_code=400,
            detail=f"Could not find RSS feed: {discovery_result.get('error', 'Unknown error')}"
        )

    # Step 2: Save to database
    supabase = get_supabase_client()

    feed_data = {
        "user_id": user_id,
        "feed_url": discovery_result["feed_url"],
        "newsletter_name": feed.newsletter_name or discovery_result.get("feed_title", "Untitled"),
        "platform_detected": discovery_result.get("platform"),
        "carousel_style": feed.carousel_style,
        "max_slides": feed.max_slides,
        "default_platforms": feed.default_platforms,
        "is_active": True,
    }

    response = supabase.table("rss_feeds").insert(feed_data).execute()

    return {
        "message": "Feed added successfully",
        "feed": response.data[0],
        "discovery": {
            "method": discovery_result.get("method"),
            "platform": discovery_result.get("platform"),
        }
    }


@router.get("/{feed_id}")
async def get_feed(feed_id: str, user_id: str = "test-user"):
    """Get a specific feed."""
    supabase = get_supabase_client()

    response = supabase.table("rss_feeds") \
        .select("*") \
        .eq("id", feed_id) \
        .eq("user_id", user_id) \
        .single() \
        .execute()

    if not response.data:
        raise HTTPException(status_code=404, detail="Feed not found")

    return response.data


@router.put("/{feed_id}")
async def update_feed(feed_id: str, feed: FeedUpdate, user_id: str = "test-user"):
    """Update a feed's settings."""
    supabase = get_supabase_client()

    # Build update data (only include non-None fields)
    update_data = {k: v for k, v in feed.model_dump().items() if v is not None}

    if not update_data:
        raise HTTPException(status_code=400, detail="No fields to update")

    response = supabase.table("rss_feeds") \
        .update(update_data) \
        .eq("id", feed_id) \
        .eq("user_id", user_id) \
        .execute()

    return {"message": "Feed updated", "feed": response.data[0] if response.data else None}


@router.delete("/{feed_id}")
async def delete_feed(feed_id: str, user_id: str = "test-user"):
    """Delete a feed."""
    supabase = get_supabase_client()

    response = supabase.table("rss_feeds") \
        .delete() \
        .eq("id", feed_id) \
        .eq("user_id", user_id) \
        .execute()

    return {"message": "Feed deleted"}


@router.post("/{feed_id}/poll")
async def poll_feed(feed_id: str, user_id: str = "test-user"):
    """Manually trigger polling for a feed."""
    from app.jobs.tasks import poll_single_feed

    # Queue the job
    job = poll_single_feed.delay(feed_id)

    return {
        "message": "Poll job queued",
        "job_id": job.id
    }


@router.post("/discover")
async def discover_feed(url: HttpUrl):
    """
    Test RSS discovery without saving.
    Useful for previewing before adding a feed.
    """
    result = await discover_rss_feed(str(url))
    return result
