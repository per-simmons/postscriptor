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

# Default test user UUID
TEST_USER_ID = "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11"


@router.get("")
async def list_feeds(user_id: str = TEST_USER_ID):  # TODO: Get from auth
    """List all feeds for the current user."""
    supabase = get_supabase_client()

    response = supabase.table("rss_feeds") \
        .select("*") \
        .eq("user_id", user_id) \
        .order("created_at", desc=True) \
        .execute()

    return {"feeds": response.data}


@router.post("")
async def create_feed(feed: FeedCreate, user_id: str = TEST_USER_ID):
    """
    Add a new RSS feed.

    1. Auto-discover RSS feed from newsletter URL
    2. Validate the feed has entries
    3. Save to database (or return existing if duplicate)
    """
    # Step 1: Discover RSS feed
    discovery_result = await discover_rss_feed(str(feed.newsletter_url))

    if not discovery_result["success"]:
        raise HTTPException(
            status_code=400,
            detail=f"Could not find RSS feed: {discovery_result.get('error', 'Unknown error')}"
        )

    # Step 2: Check if feed already exists for this user
    supabase = get_supabase_client()
    feed_url = discovery_result["feed_url"]

    existing_feed = supabase.table("rss_feeds") \
        .select("*") \
        .eq("user_id", user_id) \
        .eq("feed_url", feed_url) \
        .execute()

    if existing_feed.data:
        # Return existing feed
        return {
            "message": "Feed already exists",
            "feed": existing_feed.data[0],
            "discovery": {
                "method": discovery_result.get("method"),
                "platform": discovery_result.get("platform"),
            }
        }

    # Step 3: Save new feed to database
    feed_data = {
        "user_id": user_id,
        "feed_url": feed_url,
        "feed_title": feed.newsletter_name or discovery_result.get("feed_title", "Untitled"),
        "newsletter_url": str(feed.newsletter_url),
        "platform": discovery_result.get("platform"),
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
async def get_feed(feed_id: str, user_id: str = TEST_USER_ID):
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
async def update_feed(feed_id: str, feed: FeedUpdate, user_id: str = TEST_USER_ID):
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
async def delete_feed(feed_id: str, user_id: str = TEST_USER_ID):
    """Delete a feed."""
    supabase = get_supabase_client()

    response = supabase.table("rss_feeds") \
        .delete() \
        .eq("id", feed_id) \
        .eq("user_id", user_id) \
        .execute()

    return {"message": "Feed deleted"}


@router.post("/{feed_id}/poll")
async def poll_feed(feed_id: str, user_id: str = TEST_USER_ID):
    """Manually trigger polling for a feed."""
    from app.jobs.tasks import poll_single_feed

    # Queue the job
    job = poll_single_feed.delay(feed_id)

    return {
        "message": "Poll job queued",
        "job_id": job.id
    }


@router.post("/{feed_id}/generate")
async def generate_posts_now(
    feed_id: str,
    user_id: str = TEST_USER_ID,
    newsletter_url: Optional[str] = None,
    max_slides: Optional[int] = None
):
    """
    Generate social posts from a feed's newsletter.

    Args:
        feed_id: RSS feed ID
        user_id: User ID
        newsletter_url: Optional specific newsletter URL to process.
                       If not provided, uses latest from RSS feed.
        max_slides: Optional maximum number of slides (overrides feed default).

    Runs synchronously (no background job) for immediate feedback.
    """
    from datetime import datetime
    from app.jobs.tasks import fetch_and_parse_feed, get_entry_content
    import httpx

    supabase = get_supabase_client()

    # Get feed
    feed_response = supabase.table("rss_feeds") \
        .select("*") \
        .eq("id", feed_id) \
        .single() \
        .execute()

    if not feed_response.data:
        raise HTTPException(status_code=404, detail="Feed not found")

    feed = feed_response.data

    try:
        # If specific newsletter URL provided, fetch it directly
        if newsletter_url:
            print(f"Fetching specific newsletter: {newsletter_url}")
            response = httpx.get(newsletter_url, follow_redirects=True, timeout=30)
            response.raise_for_status()
            raw_html = response.text
            post_guid = newsletter_url
            post_title = "Newsletter from URL"
            post_url = newsletter_url
        else:
            # Fetch and parse RSS feed for latest
            parsed_feed = fetch_and_parse_feed(feed["feed_url"])

            if not parsed_feed.entries:
                return {"success": False, "error": "No entries found in feed"}

            # Get the latest entry
            latest_entry = parsed_feed.entries[0]
            post_guid = latest_entry.get('id') or latest_entry.get('link')
            post_title = latest_entry.get('title', 'Untitled')
            raw_html = get_entry_content(latest_entry)
            post_url = latest_entry.get('link', '')

        # Check if this post was already processed
        existing_job = supabase.table("processing_jobs") \
            .select("id, status") \
            .eq("feed_id", feed_id) \
            .eq("post_guid", post_guid) \
            .execute()

        if existing_job.data:
            job_id = existing_job.data[0]["id"]
            # Check if there's already a social post for this job
            existing_social_post = supabase.table("social_posts") \
                .select("id") \
                .eq("job_id", job_id) \
                .execute()

            if existing_social_post.data:
                return {
                    "success": True,
                    "social_post_id": existing_social_post.data[0]["id"],
                    "post_title": post_title,
                    "already_processed": True,
                    "message": "This newsletter was already processed"
                }
            else:
                # Job exists but no social post - previous attempt may have failed
                # Continue with generation using the existing job
                print(f"Found existing job {job_id} without social post - continuing")
        else:
            # Create a processing job record
            job_data = {
                "feed_id": feed_id,
                "post_guid": post_guid,
                "post_title": post_title,
                "post_url": post_url,
                "raw_html": raw_html,
                "status": "processing",
                "started_at": datetime.utcnow().isoformat(),
            }

            job_response = supabase.table("processing_jobs").insert(job_data).execute()
            job_id = job_response.data[0]["id"]

        # Step 1: Extract content with AI
        from app.core.extractor import extract_newsletter_content
        extracted = extract_newsletter_content(raw_html, post_title)

        # Update job with extracted content
        supabase.table("processing_jobs") \
            .update({
                "extracted_content": extracted,
                "newsletter_type": extracted.get("newsletter_type")
            }) \
            .eq("id", job_id) \
            .execute()

        # Step 2: Process images (with article text for AI context)
        from app.core.image_processor import process_carousel_images
        processed_images = process_carousel_images(
            extracted.get("sections", []),
            raw_html,
            article_text=extracted.get("article_text", "")
        )

        # Step 3: Generate carousel slides
        from app.core.carousel import generate_carousel_slides
        slides = generate_carousel_slides(
            extracted,
            processed_images,
            style=feed.get("carousel_style", "minimal"),
            max_slides=max_slides if max_slides is not None else feed.get("max_slides", 5)
        )

        # Step 4: Create social post for approval
        default_platforms = feed.get("default_platforms", ["instagram"])

        social_post_data = {
            "job_id": job_id,
            "user_id": feed.get("user_id"),
            "status": "pending_approval",
            "base_slides": slides,
            "base_caption": extracted.get("suggested_caption", ""),  # AI-generated caption
            "base_hashtags": extracted.get("suggested_hashtags", []),
        }

        social_post_response = supabase.table("social_posts").insert(social_post_data).execute()
        social_post_id = social_post_response.data[0]["id"]

        # Create platform-specific posts
        for platform in ["instagram", "tiktok", "linkedin", "threads", "twitter", "youtube"]:
            platform_post_data = {
                "social_post_id": social_post_id,
                "platform": platform,
                "is_enabled": platform in default_platforms,
                "slides": slides,
                "caption": extracted.get("suggested_caption", ""),  # AI-generated caption
                "hashtags": extracted.get("suggested_hashtags", []),
            }
            supabase.table("platform_posts").insert(platform_post_data).execute()

        # Update job as completed
        supabase.table("processing_jobs") \
            .update({
                "status": "completed",
                "completed_at": datetime.utcnow().isoformat()
            }) \
            .eq("id", job_id) \
            .execute()

        # Update feed's last polled time
        supabase.table("rss_feeds") \
            .update({
                "last_polled_at": datetime.utcnow().isoformat(),
                "last_post_guid": post_guid
            }) \
            .eq("id", feed_id) \
            .execute()

        return {
            "success": True,
            "social_post_id": social_post_id,
            "post_title": post_title,
            "slides_count": len(slides)
        }

    except Exception as e:
        # Log error
        print(f"Generation failed for feed {feed_id}: {e}")
        return {"success": False, "error": str(e)}


@router.post("/discover")
async def discover_feed(url: HttpUrl):
    """
    Test RSS discovery without saving.
    Useful for previewing before adding a feed.
    """
    result = await discover_rss_feed(str(url))
    return result
