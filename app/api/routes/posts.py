"""
Social post management and approval workflow endpoints.
"""
from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services.supabase import get_supabase_client

router = APIRouter()

# Default test user UUID
TEST_USER_ID = "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11"


# ----- Pydantic Models -----

class SlideEdit(BaseModel):
    """Edit a single slide."""
    headline: Optional[str] = None
    body_text: Optional[str] = None
    image_url: Optional[str] = None
    is_enabled: Optional[bool] = None


class PlatformPostEdit(BaseModel):
    """Edit platform-specific post."""
    is_enabled: Optional[bool] = None
    caption: Optional[str] = None
    hashtags: Optional[list[str]] = None
    scheduled_time: Optional[str] = None


class SlideReorder(BaseModel):
    """Reorder slides."""
    slide_order: list[int]  # New order of slide numbers


# ----- Endpoints -----

@router.get("")
async def list_posts(
    user_id: str = TEST_USER_ID,
    status: str = None,
    limit: int = 50
):
    """List all social posts for the current user."""
    supabase = get_supabase_client()

    query = supabase.table("social_posts") \
        .select("*, platform_posts(*)") \
        .eq("user_id", user_id) \
        .order("created_at", desc=True) \
        .limit(limit)

    if status:
        query = query.eq("status", status)

    response = query.execute()

    return {"posts": response.data}


@router.get("/pending")
async def list_pending_posts(user_id: str = TEST_USER_ID):
    """List posts pending approval."""
    supabase = get_supabase_client()

    response = supabase.table("social_posts") \
        .select("*, platform_posts(*)") \
        .eq("user_id", user_id) \
        .eq("status", "pending_approval") \
        .order("created_at", desc=True) \
        .execute()

    return {"posts": response.data, "count": len(response.data)}


@router.get("/{post_id}")
async def get_post(post_id: str, user_id: str = TEST_USER_ID):
    """Get a specific post with all platform versions."""
    supabase = get_supabase_client()

    response = supabase.table("social_posts") \
        .select("*, platform_posts(*), processing_jobs(post_title, post_url)") \
        .eq("id", post_id) \
        .eq("user_id", user_id) \
        .single() \
        .execute()

    if not response.data:
        raise HTTPException(status_code=404, detail="Post not found")

    return response.data


@router.put("/{post_id}")
async def update_post(post_id: str, updates: dict, user_id: str = TEST_USER_ID):
    """Update base content (applies to all platforms)."""
    supabase = get_supabase_client()

    # Validate ownership
    existing = supabase.table("social_posts") \
        .select("id") \
        .eq("id", post_id) \
        .eq("user_id", user_id) \
        .single() \
        .execute()

    if not existing.data:
        raise HTTPException(status_code=404, detail="Post not found")

    # Update
    allowed_fields = ["base_slides", "base_caption", "base_hashtags"]
    update_data = {k: v for k, v in updates.items() if k in allowed_fields}
    update_data["status"] = "editing"
    update_data["last_edited_at"] = "now()"

    response = supabase.table("social_posts") \
        .update(update_data) \
        .eq("id", post_id) \
        .execute()

    return {"message": "Post updated", "post": response.data[0] if response.data else None}


@router.post("/{post_id}/approve")
async def approve_post(post_id: str, user_id: str = TEST_USER_ID):
    """Approve a post for publishing."""
    supabase = get_supabase_client()

    # Validate ownership and status
    existing = supabase.table("social_posts") \
        .select("id, status") \
        .eq("id", post_id) \
        .eq("user_id", user_id) \
        .single() \
        .execute()

    if not existing.data:
        raise HTTPException(status_code=404, detail="Post not found")

    if existing.data["status"] not in ["pending_approval", "editing"]:
        raise HTTPException(status_code=400, detail=f"Cannot approve post with status: {existing.data['status']}")

    # Update status
    response = supabase.table("social_posts") \
        .update({
            "status": "approved",
            "approved_at": "now()",
            "approved_by": user_id
        }) \
        .eq("id", post_id) \
        .execute()

    return {"message": "Post approved", "post": response.data[0] if response.data else None}


@router.post("/{post_id}/reject")
async def reject_post(post_id: str, user_id: str = TEST_USER_ID):
    """Reject/archive a post."""
    supabase = get_supabase_client()

    response = supabase.table("social_posts") \
        .update({"status": "rejected"}) \
        .eq("id", post_id) \
        .eq("user_id", user_id) \
        .execute()

    return {"message": "Post rejected"}


# ----- Platform-specific editing -----

@router.get("/{post_id}/platforms/{platform}")
async def get_platform_post(post_id: str, platform: str, user_id: str = TEST_USER_ID):
    """Get platform-specific version of a post."""
    supabase = get_supabase_client()

    # Verify ownership
    post = supabase.table("social_posts") \
        .select("id") \
        .eq("id", post_id) \
        .eq("user_id", user_id) \
        .single() \
        .execute()

    if not post.data:
        raise HTTPException(status_code=404, detail="Post not found")

    # Get platform post
    response = supabase.table("platform_posts") \
        .select("*") \
        .eq("social_post_id", post_id) \
        .eq("platform", platform) \
        .single() \
        .execute()

    if not response.data:
        raise HTTPException(status_code=404, detail=f"No {platform} version found")

    return response.data


@router.put("/{post_id}/platforms/{platform}")
async def update_platform_post(
    post_id: str,
    platform: str,
    updates: PlatformPostEdit,
    user_id: str = TEST_USER_ID
):
    """Edit platform-specific content."""
    supabase = get_supabase_client()

    # Verify ownership
    post = supabase.table("social_posts") \
        .select("id") \
        .eq("id", post_id) \
        .eq("user_id", user_id) \
        .single() \
        .execute()

    if not post.data:
        raise HTTPException(status_code=404, detail="Post not found")

    # Update platform post
    update_data = {k: v for k, v in updates.model_dump().items() if v is not None}

    response = supabase.table("platform_posts") \
        .update(update_data) \
        .eq("social_post_id", post_id) \
        .eq("platform", platform) \
        .execute()

    # Also update parent status to "editing"
    supabase.table("social_posts") \
        .update({"status": "editing", "last_edited_at": "now()"}) \
        .eq("id", post_id) \
        .execute()

    return {"message": f"{platform} post updated", "platform_post": response.data[0] if response.data else None}


@router.put("/{post_id}/platforms/{platform}/toggle")
async def toggle_platform(post_id: str, platform: str, user_id: str = TEST_USER_ID):
    """Toggle platform on/off."""
    supabase = get_supabase_client()

    # Get current state
    current = supabase.table("platform_posts") \
        .select("is_enabled, social_posts!inner(user_id)") \
        .eq("social_post_id", post_id) \
        .eq("platform", platform) \
        .eq("social_posts.user_id", user_id) \
        .single() \
        .execute()

    if not current.data:
        raise HTTPException(status_code=404, detail="Platform post not found")

    # Toggle
    new_state = not current.data["is_enabled"]

    response = supabase.table("platform_posts") \
        .update({"is_enabled": new_state}) \
        .eq("social_post_id", post_id) \
        .eq("platform", platform) \
        .execute()

    return {"message": f"{platform} {'enabled' if new_state else 'disabled'}", "is_enabled": new_state}


# ----- Slide editing -----

@router.put("/{post_id}/slides/{slide_num}")
async def update_slide(
    post_id: str,
    slide_num: int,
    updates: SlideEdit,
    user_id: str = TEST_USER_ID
):
    """Edit a specific slide across all platforms."""
    supabase = get_supabase_client()

    # Get the post
    post = supabase.table("social_posts") \
        .select("base_slides") \
        .eq("id", post_id) \
        .eq("user_id", user_id) \
        .single() \
        .execute()

    if not post.data:
        raise HTTPException(status_code=404, detail="Post not found")

    # Update the slide in base_slides
    slides = post.data["base_slides"]
    if slide_num < 0 or slide_num >= len(slides):
        raise HTTPException(status_code=400, detail="Invalid slide number")

    # Apply updates
    for key, value in updates.model_dump().items():
        if value is not None:
            slides[slide_num][key] = value

    # Save
    response = supabase.table("social_posts") \
        .update({"base_slides": slides, "status": "editing", "last_edited_at": "now()"}) \
        .eq("id", post_id) \
        .execute()

    return {"message": "Slide updated", "slide": slides[slide_num]}


@router.post("/{post_id}/slides/reorder")
async def reorder_slides(post_id: str, order: SlideReorder, user_id: str = TEST_USER_ID):
    """Reorder slides."""
    supabase = get_supabase_client()

    # Get the post
    post = supabase.table("social_posts") \
        .select("base_slides") \
        .eq("id", post_id) \
        .eq("user_id", user_id) \
        .single() \
        .execute()

    if not post.data:
        raise HTTPException(status_code=404, detail="Post not found")

    slides = post.data["base_slides"]

    # Validate order
    if len(order.slide_order) != len(slides):
        raise HTTPException(status_code=400, detail="Invalid slide order length")

    # Reorder
    new_slides = [slides[i] for i in order.slide_order]

    # Save
    response = supabase.table("social_posts") \
        .update({"base_slides": new_slides, "status": "editing", "last_edited_at": "now()"}) \
        .eq("id", post_id) \
        .execute()

    return {"message": "Slides reordered", "slides": new_slides}


# ----- Publishing -----

@router.post("/{post_id}/publish")
async def publish_post(post_id: str, user_id: str = TEST_USER_ID):
    """Publish to all enabled platforms."""
    supabase = get_supabase_client()

    # Validate status
    post = supabase.table("social_posts") \
        .select("status") \
        .eq("id", post_id) \
        .eq("user_id", user_id) \
        .single() \
        .execute()

    if not post.data:
        raise HTTPException(status_code=404, detail="Post not found")

    if post.data["status"] != "approved":
        raise HTTPException(status_code=400, detail="Post must be approved before publishing")

    # Queue publishing job
    from app.jobs.tasks import publish_to_all_platforms
    job = publish_to_all_platforms.delay(post_id)

    # Update status
    supabase.table("social_posts") \
        .update({"status": "publishing"}) \
        .eq("id", post_id) \
        .execute()

    return {"message": "Publishing queued", "job_id": job.id}


@router.post("/{post_id}/platforms/{platform}/publish")
async def publish_to_platform(post_id: str, platform: str, user_id: str = TEST_USER_ID):
    """Publish to a specific platform."""
    from app.jobs.tasks import publish_to_platform

    job = publish_to_platform.delay(post_id, platform)

    return {"message": f"Publishing to {platform} queued", "job_id": job.id}
