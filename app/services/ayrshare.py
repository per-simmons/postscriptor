"""
Ayrshare Social Media Publishing Service.

Unified API for publishing to all platforms:
- Instagram
- TikTok
- LinkedIn
- Twitter/X
- Facebook

Handles multi-tenant user profiles for scaling to multiple clients.
"""
import httpx
from typing import Optional
from datetime import datetime

from app.config import get_settings
from app.services.supabase import get_supabase_client


AYRSHARE_API_URL = "https://api.ayrshare.com/api"


def get_ayrshare_headers(profile_key: Optional[str] = None) -> dict:
    """Get headers for Ayrshare API requests."""
    settings = get_settings()
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {settings.ayrshare_api_key}"
    }
    if profile_key:
        headers["Profile-Key"] = profile_key
    return headers


# ============================================
# USER PROFILE MANAGEMENT
# ============================================

def create_user_profile(user_id: str, title: str = "") -> dict:
    """
    Create an Ayrshare profile for a new user.

    Each user in your system gets one Ayrshare profile.
    The profile_key returned is used for all their social operations.

    Args:
        user_id: Your internal user ID
        title: Display name for the profile

    Returns:
        dict with profileKey, id, etc.
    """
    response = httpx.post(
        f"{AYRSHARE_API_URL}/profiles/profile",
        headers=get_ayrshare_headers(),
        json={
            "title": title or f"User {user_id}",
        },
        timeout=30
    )
    response.raise_for_status()
    result = response.json()

    # Save profile key to our database
    supabase = get_supabase_client()
    supabase.table("user_profiles").update({
        "ayrshare_profile_key": result.get("profileKey"),
        "ayrshare_profile_id": result.get("id")
    }).eq("id", user_id).execute()

    return result


def get_social_linking_url(user_id: str, redirect_url: str = "") -> str:
    """
    Generate the social account linking URL for a user.

    This opens Ayrshare's white-labeled OAuth page where users
    can connect their Instagram, TikTok, etc.

    Args:
        user_id: User's ID in your system
        redirect_url: Where to redirect after linking

    Returns:
        URL to open in browser/webview for user to link accounts
    """
    supabase = get_supabase_client()

    # Get user's Ayrshare profile key
    user = supabase.table("user_profiles") \
        .select("ayrshare_profile_key") \
        .eq("id", user_id) \
        .single() \
        .execute()

    profile_key = user.data.get("ayrshare_profile_key")
    if not profile_key:
        # Create profile if doesn't exist
        result = create_user_profile(user_id)
        profile_key = result.get("profileKey")

    # Generate JWT for SSO
    response = httpx.post(
        f"{AYRSHARE_API_URL}/profiles/generateJWT",
        headers=get_ayrshare_headers(),
        json={
            "profileKey": profile_key,
            "redirect": redirect_url
        },
        timeout=30
    )
    response.raise_for_status()

    return response.json().get("url")


def get_linked_accounts(user_id: str) -> dict:
    """
    Get which social accounts a user has linked.

    Returns:
        dict with platform: connected status
    """
    supabase = get_supabase_client()

    user = supabase.table("user_profiles") \
        .select("ayrshare_profile_key") \
        .eq("id", user_id) \
        .single() \
        .execute()

    profile_key = user.data.get("ayrshare_profile_key")
    if not profile_key:
        return {}

    response = httpx.get(
        f"{AYRSHARE_API_URL}/user",
        headers=get_ayrshare_headers(profile_key),
        timeout=30
    )
    response.raise_for_status()

    data = response.json()

    # Parse active platforms
    return {
        "instagram": data.get("instagram", {}).get("connected", False),
        "tiktok": data.get("tiktok", {}).get("connected", False),
        "linkedin": data.get("linkedin", {}).get("connected", False),
        "twitter": data.get("twitter", {}).get("connected", False),
        "facebook": data.get("facebook", {}).get("connected", False),
        "youtube": data.get("youtube", {}).get("connected", False),
    }


# ============================================
# POSTING
# ============================================

def publish_carousel(
    user_id: str,
    platforms: list[str],
    slides: list[dict],
    caption: str,
    hashtags: list[str] = None,
    scheduled_time: Optional[datetime] = None
) -> dict:
    """
    Publish a carousel post to multiple platforms.

    Args:
        user_id: User's ID
        platforms: List of platforms ["instagram", "tiktok", "linkedin", etc.]
        slides: List of slide dicts with image_url
        caption: Post caption
        hashtags: List of hashtags (without #)
        scheduled_time: Optional future publish time

    Returns:
        dict with post IDs per platform
    """
    supabase = get_supabase_client()

    # Get user's Ayrshare profile
    user = supabase.table("user_profiles") \
        .select("ayrshare_profile_key") \
        .eq("id", user_id) \
        .single() \
        .execute()

    profile_key = user.data.get("ayrshare_profile_key")
    if not profile_key:
        raise ValueError("User has no Ayrshare profile. Create one first.")

    # Build image URLs list
    media_urls = [slide["image_url"] for slide in slides if slide.get("image_url")]

    if not media_urls:
        raise ValueError("At least one image is required")

    # Build caption with hashtags
    full_caption = caption
    if hashtags:
        hashtag_str = " ".join(f"#{tag}" for tag in hashtags[:30])
        full_caption = f"{caption}\n\n{hashtag_str}"

    # Build request payload
    payload = {
        "post": full_caption,
        "platforms": platforms,
        "mediaUrls": media_urls,
    }

    # Add carousel-specific settings for Instagram
    if "instagram" in platforms and len(media_urls) > 1:
        payload["isCarousel"] = True

    # Add scheduling if specified
    if scheduled_time:
        payload["scheduleDate"] = scheduled_time.isoformat()

    # Make API call
    response = httpx.post(
        f"{AYRSHARE_API_URL}/post",
        headers=get_ayrshare_headers(profile_key),
        json=payload,
        timeout=120
    )
    response.raise_for_status()

    return response.json()


def publish_single_platform(platform_post: dict) -> dict:
    """
    Publish to a single platform (called from tasks.py).

    Args:
        platform_post: Platform post data from database

    Returns:
        dict with post_id, permalink, etc.
    """
    supabase = get_supabase_client()

    # Get social post and user info
    social_post = supabase.table("social_posts") \
        .select("user_id, base_slides, base_caption, base_hashtags") \
        .eq("id", platform_post["social_post_id"]) \
        .single() \
        .execute()

    user_id = social_post.data["user_id"]

    # Get user's Ayrshare profile
    user = supabase.table("user_profiles") \
        .select("ayrshare_profile_key") \
        .eq("id", user_id) \
        .single() \
        .execute()

    profile_key = user.data.get("ayrshare_profile_key")
    if not profile_key:
        raise ValueError("User has no Ayrshare profile")

    # Use platform-specific slides/caption if available, else base
    slides = platform_post.get("slides") or social_post.data.get("base_slides", [])
    caption = platform_post.get("caption") or social_post.data.get("base_caption", "")
    hashtags = platform_post.get("hashtags") or social_post.data.get("base_hashtags", [])

    platform = platform_post["platform"]

    # Build image URLs
    media_urls = [s["image_url"] for s in slides if s.get("image_url")]

    if not media_urls:
        raise ValueError("At least one image is required")

    # Build full caption
    full_caption = caption
    if hashtags:
        # Platform-specific hashtag limits
        limits = {
            "instagram": 30,
            "tiktok": 10,
            "linkedin": 5,
            "twitter": 3,
            "facebook": 10
        }
        max_tags = limits.get(platform, 10)
        hashtag_str = " ".join(f"#{tag}" for tag in hashtags[:max_tags])
        full_caption = f"{caption}\n\n{hashtag_str}"

    # Build payload
    payload = {
        "post": full_caption,
        "platforms": [platform],
        "mediaUrls": media_urls,
    }

    # Instagram carousel needs special flag
    if platform == "instagram" and len(media_urls) > 1:
        payload["isCarousel"] = True

    # TikTok needs video, not images - for now just use first image
    # In production, you'd generate a video from images
    if platform == "tiktok":
        payload["mediaUrls"] = media_urls[:1]  # TikTok needs video

    # Make API call
    response = httpx.post(
        f"{AYRSHARE_API_URL}/post",
        headers=get_ayrshare_headers(profile_key),
        json=payload,
        timeout=120
    )
    response.raise_for_status()

    result = response.json()

    # Extract platform-specific post ID
    post_result = None
    if isinstance(result, list):
        post_result = next((r for r in result if r.get("platform") == platform), None)
    elif isinstance(result, dict):
        post_result = result

    return {
        "post_id": post_result.get("id") if post_result else None,
        "platform_post_id": post_result.get("postId") if post_result else None,
        "permalink": post_result.get("postUrl") if post_result else None,
        "platform": platform,
        "raw_response": result
    }


# ============================================
# POST MANAGEMENT
# ============================================

def delete_post(user_id: str, ayrshare_post_id: str) -> dict:
    """Delete a post across all platforms."""
    supabase = get_supabase_client()

    user = supabase.table("user_profiles") \
        .select("ayrshare_profile_key") \
        .eq("id", user_id) \
        .single() \
        .execute()

    profile_key = user.data.get("ayrshare_profile_key")

    response = httpx.delete(
        f"{AYRSHARE_API_URL}/delete",
        headers=get_ayrshare_headers(profile_key),
        json={"id": ayrshare_post_id},
        timeout=30
    )
    response.raise_for_status()

    return response.json()


def get_post_analytics(user_id: str, ayrshare_post_id: str) -> dict:
    """Get analytics for a specific post."""
    supabase = get_supabase_client()

    user = supabase.table("user_profiles") \
        .select("ayrshare_profile_key") \
        .eq("id", user_id) \
        .single() \
        .execute()

    profile_key = user.data.get("ayrshare_profile_key")

    response = httpx.get(
        f"{AYRSHARE_API_URL}/analytics/post",
        headers=get_ayrshare_headers(profile_key),
        params={"id": ayrshare_post_id},
        timeout=30
    )
    response.raise_for_status()

    return response.json()


def get_history(user_id: str, platform: Optional[str] = None) -> list:
    """Get posting history for a user."""
    supabase = get_supabase_client()

    user = supabase.table("user_profiles") \
        .select("ayrshare_profile_key") \
        .eq("id", user_id) \
        .single() \
        .execute()

    profile_key = user.data.get("ayrshare_profile_key")

    params = {}
    if platform:
        params["platform"] = platform

    response = httpx.get(
        f"{AYRSHARE_API_URL}/history",
        headers=get_ayrshare_headers(profile_key),
        params=params,
        timeout=30
    )
    response.raise_for_status()

    return response.json()
