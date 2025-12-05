"""
Platform connection management via Ayrshare.

Ayrshare handles all OAuth complexity - we just:
1. Create a profile for each user
2. Give them the Ayrshare linking URL
3. They connect their accounts through Ayrshare's white-labeled page
4. We post via Ayrshare's unified API
"""
from typing import Optional
import httpx
from fastapi import APIRouter, HTTPException
from fastapi.responses import RedirectResponse

from app.config import get_settings
from app.services.supabase import get_supabase_client
from app.services.ayrshare import (
    get_social_linking_url,
    get_linked_accounts,
    create_user_profile
)

# Ayrshare API configuration (matching ayrshare_twitter.py)
AYRSHARE_API_URL = "https://api.ayrshare.com/api"
AYRSHARE_PIVOT5_KEY = "8D5519F6-16DF4E8C-B8C0D554-E0B72E76"

router = APIRouter()

# Default test user UUID
TEST_USER_ID = "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11"

SUPPORTED_PLATFORMS = ["instagram", "tiktok", "linkedin", "twitter", "facebook", "youtube"]


@router.get("")
async def list_platforms(user_id: str = TEST_USER_ID):
    """
    List all platform connections for the user.
    Uses Ayrshare to check which accounts are linked.
    """
    try:
        linked = get_linked_accounts(user_id)
    except Exception:
        # User might not have an Ayrshare profile yet
        linked = {}

    platforms = []
    for platform in SUPPORTED_PLATFORMS:
        platforms.append({
            "platform": platform,
            "connected": linked.get(platform, False),
        })

    return {"platforms": platforms}


@router.get("/connect")
async def get_connection_url(
    user_id: str = TEST_USER_ID,
    redirect_url: str = ""
):
    """
    Get the social account linking URL.

    This returns Ayrshare's white-labeled OAuth page URL.
    User opens this to connect their Instagram, TikTok, etc.

    Args:
        user_id: Your user's ID
        redirect_url: Where to redirect after linking (optional)

    Returns:
        URL to open in browser/webview
    """
    try:
        url = get_social_linking_url(user_id, redirect_url)
        return {"linking_url": url}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/setup")
async def setup_user_profile(user_id: str = TEST_USER_ID, title: str = ""):
    """
    Create an Ayrshare profile for a new user.

    Call this when a user signs up or first wants to connect social accounts.
    """
    try:
        result = create_user_profile(user_id, title)
        return {
            "message": "Profile created",
            "profile_key": result.get("profileKey"),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status")
async def check_connection_status(user_id: str = TEST_USER_ID):
    """
    Check which platforms are connected and their status.
    """
    try:
        linked = get_linked_accounts(user_id)

        connected_count = sum(1 for v in linked.values() if v)
        total_platforms = len(SUPPORTED_PLATFORMS)

        return {
            "connected_platforms": connected_count,
            "total_platforms": total_platforms,
            "platforms": linked,
            "ready_to_publish": connected_count > 0
        }
    except Exception as e:
        # User might not have profile yet
        return {
            "connected_platforms": 0,
            "total_platforms": len(SUPPORTED_PLATFORMS),
            "platforms": {},
            "ready_to_publish": False,
            "needs_setup": True
        }


@router.post("/refresh")
async def refresh_connections(user_id: str = TEST_USER_ID):
    """
    Refresh/re-check platform connections from Ayrshare.
    """
    try:
        linked = get_linked_accounts(user_id)

        # Update our database with current state
        supabase = get_supabase_client()

        for platform, is_connected in linked.items():
            if platform not in SUPPORTED_PLATFORMS:
                continue

            if is_connected:
                # Upsert connection record
                supabase.table("platform_connections") \
                    .upsert({
                        "user_id": user_id,
                        "platform": platform,
                        "is_active": True,
                        "connection_source": "ayrshare"
                    }, on_conflict="user_id,platform") \
                    .execute()
            else:
                # Mark as disconnected if exists
                supabase.table("platform_connections") \
                    .update({"is_active": False}) \
                    .eq("user_id", user_id) \
                    .eq("platform", platform) \
                    .execute()

        return {"message": "Connections refreshed", "platforms": linked}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/history")
async def get_post_history(
    user_id: str = TEST_USER_ID,
    limit: int = 20,
    platforms: Optional[str] = None,
    status: Optional[str] = None
):
    """
    Get published post history from Ayrshare.

    Returns posts with:
    - Post content/text
    - Media URLs (cover images)
    - Platform icons/names
    - Permalinks (clickable URLs)
    - Created timestamp

    Args:
        limit: Maximum number of posts to return (default 20)
        platforms: Comma-separated platform filter (e.g., "instagram,twitter")
        status: Filter by status: success, error, pending, scheduled

    Returns:
        List of published posts with platform info and permalinks
    """
    headers = {
        "Authorization": f"Bearer {AYRSHARE_PIVOT5_KEY}",
        "Content-Type": "application/json"
    }

    # Build query params for Ayrshare history API
    params = {"limit": str(limit)}

    if platforms:
        params["platforms"] = platforms

    if status:
        params["status"] = status

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{AYRSHARE_API_URL}/history",
                headers=headers,
                params=params,
                timeout=30
            )
            response.raise_for_status()
            history_data = response.json()

        # Ayrshare returns {"history": [...], "count": N, ...}
        history_list = history_data.get("history", []) if isinstance(history_data, dict) else history_data

        # Transform the response for frontend consumption
        posts = []
        for item in history_list:
            # Extract media URLs from top-level
            media_urls = item.get("mediaUrls", [])
            cover_image = None
            is_video = False

            # Check if main mediaUrls has an image (not a video)
            if media_urls:
                first_url = media_urls[0]
                if first_url:
                    # Check if it's a video file
                    if first_url.lower().endswith(('.mp4', '.mov', '.avi', '.webm')):
                        is_video = True
                        # Generate thumbnail from Cloudinary video URL
                        # Transform: /video/upload/xxx.mp4 -> /video/upload/so_0,f_jpg/xxx.jpg
                        if 'cloudinary.com' in first_url and '/video/upload/' in first_url:
                            # Add transformation for first frame thumbnail
                            thumbnail_url = first_url.replace('/video/upload/', '/video/upload/so_0,f_jpg,w_400,h_400,c_fill/')
                            # Change extension from video to jpg
                            for ext in ['.mp4', '.mov', '.avi', '.webm']:
                                if thumbnail_url.lower().endswith(ext):
                                    thumbnail_url = thumbnail_url[:-len(ext)] + '.jpg'
                                    break
                            cover_image = thumbnail_url
                        else:
                            cover_image = None
                    else:
                        cover_image = first_url

            # For Twitter posts, check twitterOptions.mediaUrls for the cover image
            # Twitter stores images there instead of main mediaUrls
            if not cover_image:
                twitter_options = item.get("twitterOptions", {})
                twitter_media = twitter_options.get("mediaUrls", [])
                if twitter_media:
                    # Get first non-null image from twitter media
                    for url in twitter_media:
                        if url and isinstance(url, str):
                            cover_image = url
                            break

            # Extract platforms directly from the item
            platform_list = [p.lower() for p in item.get("platforms", [])]

            # Extract permalinks from postIds - structure is postIds[].posts[].postUrl
            post_ids = item.get("postIds", [])
            permalinks = {}

            for post_info in post_ids:
                # Get platform from postIds if available, otherwise from posts
                platform = post_info.get("platform", "").lower()

                # postUrl can be at top level or nested in posts array
                post_url = post_info.get("postUrl")

                # Check nested posts array for URLs
                nested_posts = post_info.get("posts", [])
                for nested_post in nested_posts:
                    if nested_post.get("postUrl") and platform:
                        permalinks[platform] = nested_post.get("postUrl")
                        break

                # Also check top level postUrl
                if post_url and platform and platform not in permalinks:
                    permalinks[platform] = post_url

            posts.append({
                "id": item.get("id"),
                "post_text": item.get("post", ""),
                "cover_image": cover_image,
                "media_urls": media_urls,
                "platforms": platform_list,
                "permalinks": permalinks,
                "status": item.get("status"),
                "created_at": item.get("created"),
                "scheduled_date": item.get("scheduleDate"),
                "is_video": is_video,
            })

        return {
            "posts": posts,
            "count": len(posts),
            "limit": limit
        }

    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=e.response.status_code,
            detail=f"Ayrshare API error: {e.response.text}"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
