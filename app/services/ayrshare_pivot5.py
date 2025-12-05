"""
Pivot5-specific Ayrshare publishing.

Uses direct API key authentication (not multi-tenant profiles) to match the n8n workflow.
This is separate from the existing ayrshare.py which uses profile-based multi-tenant auth.
"""

import httpx
from typing import Optional

# Ayrshare API configuration (from n8n workflow)
AYRSHARE_API_URL = "https://api.ayrshare.com/api"
AYRSHARE_PIVOT5_KEY = "8D5519F6-16DF4E8C-B8C0D554-E0B72E76"


async def publish_pivot5_carousel(
    platforms: list[str],
    media_urls: list[str],
    caption: str,
    timeout: int = 120
) -> dict:
    """
    Publish Pivot 5 carousel to Ayrshare.

    This function matches the n8n workflow pattern:
    - POST to https://api.ayrshare.com/api/post
    - Authorization: Bearer {API_KEY}
    - Body: { post, platforms, mediaUrls }

    Args:
        platforms: List of platform names (e.g., ["instagram", "facebook"] or ["linkedin"])
        media_urls: List of Cloudinary PNG URLs for carousel images
        caption: The post caption text
        timeout: Request timeout in seconds (default 120s for large uploads)

    Returns:
        dict: Ayrshare API response containing:
            - id: Ayrshare post ID
            - status: "success" or "error"
            - postIds: Platform-specific post IDs
            - post: The caption text
            - mediaUrls: The uploaded media URLs

    Raises:
        httpx.HTTPStatusError: If the API request fails
        httpx.TimeoutException: If the request times out
    """
    headers = {
        "Authorization": f"Bearer {AYRSHARE_PIVOT5_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "post": caption,
        "platforms": platforms,
        "mediaUrls": media_urls
    }

    print(f"\n=== Ayrshare Publish ===")
    print(f"Platforms: {platforms}")
    print(f"Media URLs: {len(media_urls)} images")
    print(f"Caption length: {len(caption)} chars")

    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{AYRSHARE_API_URL}/post",
            headers=headers,
            json=payload,
            timeout=timeout
        )
        response.raise_for_status()
        result = response.json()

    print(f"Ayrshare response status: {result.get('status', 'unknown')}")
    print(f"Post ID: {result.get('id', 'N/A')}")

    return result


async def get_post_status(post_id: str) -> dict:
    """
    Get the status of a published post from Ayrshare.

    Args:
        post_id: The Ayrshare post ID

    Returns:
        dict: Post status and details from Ayrshare
    """
    headers = {
        "Authorization": f"Bearer {AYRSHARE_PIVOT5_KEY}",
        "Content-Type": "application/json"
    }

    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{AYRSHARE_API_URL}/post/{post_id}",
            headers=headers,
            timeout=30
        )
        response.raise_for_status()
        return response.json()


async def delete_post(post_id: str, platforms: Optional[list[str]] = None) -> dict:
    """
    Delete a published post from Ayrshare.

    Args:
        post_id: The Ayrshare post ID
        platforms: Optional list of specific platforms to delete from

    Returns:
        dict: Deletion confirmation from Ayrshare
    """
    headers = {
        "Authorization": f"Bearer {AYRSHARE_PIVOT5_KEY}",
        "Content-Type": "application/json"
    }

    payload = {"id": post_id}
    if platforms:
        payload["platforms"] = platforms

    async with httpx.AsyncClient() as client:
        response = await client.delete(
            f"{AYRSHARE_API_URL}/post",
            headers=headers,
            json=payload,
            timeout=30
        )
        response.raise_for_status()
        return response.json()
