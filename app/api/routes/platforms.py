"""
Platform connection management via Ayrshare.

Ayrshare handles all OAuth complexity - we just:
1. Create a profile for each user
2. Give them the Ayrshare linking URL
3. They connect their accounts through Ayrshare's white-labeled page
4. We post via Ayrshare's unified API
"""
from fastapi import APIRouter, HTTPException
from fastapi.responses import RedirectResponse

from app.config import get_settings
from app.services.supabase import get_supabase_client
from app.services.ayrshare import (
    get_social_linking_url,
    get_linked_accounts,
    create_user_profile
)

router = APIRouter()

SUPPORTED_PLATFORMS = ["instagram", "tiktok", "linkedin", "twitter", "facebook", "youtube"]


@router.get("")
async def list_platforms(user_id: str = "test-user"):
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
    user_id: str = "test-user",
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
async def setup_user_profile(user_id: str = "test-user", title: str = ""):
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
async def check_connection_status(user_id: str = "test-user"):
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
async def refresh_connections(user_id: str = "test-user"):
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
