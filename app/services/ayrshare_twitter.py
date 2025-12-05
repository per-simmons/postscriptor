"""
Ayrshare Twitter/X publishing service.

Posts individual Twitter threads via Ayrshare API.
Key difference from Instagram/Facebook: Uses twitterOptions.thread for threading.

Twitter posts are individual (not carousel) and scheduled 15 minutes apart:
- 5:00 AM ET, 5:15 AM ET, 5:30 AM ET, 5:45 AM ET, 6:00 AM ET

IMPORTANT: Twitter images are uploaded directly to Ayrshare (not Cloudinary).
This matches the n8n workflow (zy3kfsTMtTz8MEVG) behavior.
"""

import httpx
from typing import Optional
from datetime import datetime, timedelta
import pytz


TWITTER_MAX_CHARS = 280


def truncate_tweet_text(text: str, max_chars: int = TWITTER_MAX_CHARS) -> str:
    """
    Truncate tweet text to fit within Twitter's character limit.

    If text exceeds max_chars, truncate to max_chars - 3 and add "..."

    Args:
        text: The tweet text to truncate
        max_chars: Maximum character limit (default 280)

    Returns:
        Truncated text with ellipsis if needed, otherwise original text
    """
    if not text or len(text) <= max_chars:
        return text

    # Truncate and add ellipsis
    return text[:max_chars - 3].rstrip() + "..."

# Ayrshare API configuration (same key as pivot5)
AYRSHARE_API_URL = "https://api.ayrshare.com/api"
AYRSHARE_UPLOAD_URL = "https://app.ayrshare.com/api/upload"
AYRSHARE_PIVOT5_KEY = "8D5519F6-16DF4E8C-B8C0D554-E0B72E76"

# Twitter scheduling: stagger posts 15 minutes apart starting at 5:00 AM ET
TWITTER_BASE_HOUR = 5  # 5:00 AM ET
TWITTER_STAGGER_MINUTES = 15
TWITTER_TIMEZONE = "America/New_York"


async def upload_image_to_ayrshare(image_bytes: bytes, filename: str, timeout: int = 60) -> str:
    """
    Upload image directly to Ayrshare for Twitter posts.

    This matches the n8n workflow (zy3kfsTMtTz8MEVG) which uses:
    POST https://app.ayrshare.com/api/upload with multipart form data.

    Args:
        image_bytes: PNG image bytes to upload
        filename: Filename for the upload (e.g., "pivot5_twitter_story_1.png")
        timeout: Request timeout in seconds

    Returns:
        str: The media URL from Ayrshare (used in post mediaUrls)

    Raises:
        httpx.HTTPStatusError: If the upload fails
        ValueError: If the response doesn't contain a valid URL
    """
    headers = {
        "Authorization": f"Bearer {AYRSHARE_PIVOT5_KEY}",
    }

    print(f"\n=== Ayrshare Media Upload ===")
    print(f"Filename: {filename}")
    print(f"Size: {len(image_bytes)} bytes")

    async with httpx.AsyncClient() as client:
        response = await client.post(
            AYRSHARE_UPLOAD_URL,
            headers=headers,
            files={"file": (filename, image_bytes, "image/png")},
            timeout=timeout
        )
        response.raise_for_status()
        result = response.json()

    # Extract media URL from response (matching n8n workflow extraction)
    media_url = result.get("url") or result.get("secure_url") or (result.get("data", {}) or {}).get("url")

    if not media_url:
        print(f"Ayrshare upload response: {result}")
        raise ValueError(f"Ayrshare upload did not return a valid URL: {result}")

    print(f"Upload success: {media_url}")
    return media_url


def get_scheduled_times(count: int = 5, base_date: Optional[datetime] = None) -> list[str]:
    """
    Generate staggered schedule times for Twitter posts.

    Posts are scheduled 15 minutes apart starting at 5:00 AM ET:
    - Post 1: 5:00 AM ET
    - Post 2: 5:15 AM ET
    - Post 3: 5:30 AM ET
    - Post 4: 5:45 AM ET
    - Post 5: 6:00 AM ET

    Args:
        count: Number of schedule times to generate (default 5)
        base_date: Optional base date (defaults to tomorrow)

    Returns:
        List of ISO 8601 formatted datetime strings
    """
    et_tz = pytz.timezone(TWITTER_TIMEZONE)

    # Default to tomorrow
    if base_date is None:
        base_date = datetime.now(et_tz) + timedelta(days=1)

    # Set to base hour (5:00 AM ET)
    base_datetime = base_date.replace(
        hour=TWITTER_BASE_HOUR,
        minute=0,
        second=0,
        microsecond=0
    )

    # Generate staggered times
    scheduled_times = []
    for i in range(count):
        scheduled_time = base_datetime + timedelta(minutes=i * TWITTER_STAGGER_MINUTES)
        # Convert to UTC and format with Z suffix for Ayrshare (YYYY-MM-DDThh:mm:ssZ)
        utc_time = scheduled_time.astimezone(pytz.UTC)
        # Ayrshare requires Zulu format with Z suffix, not +00:00
        formatted_time = utc_time.strftime("%Y-%m-%dT%H:%M:%SZ")
        scheduled_times.append(formatted_time)

    return scheduled_times


async def post_twitter_thread(
    media_url: str,
    tweet_text: str,
    schedule_time: Optional[str] = None,
    is_thread: bool = False,
    thread_id: Optional[str] = None,
    timeout: int = 120
) -> dict:
    """
    Post individual Twitter post via Ayrshare.

    Uses twitterOptions for thread support.

    Args:
        media_url: Cloudinary URL for the infographic image
        tweet_text: The tweet content (headline + bullets + question)
        schedule_time: Optional ISO 8601 schedule time
        is_thread: If True, use thread option
        thread_id: Previous tweet ID to thread onto
        timeout: Request timeout in seconds

    Returns:
        dict: Ayrshare API response containing:
            - id: Ayrshare post ID
            - status: "success" or "error"
            - postIds: Platform-specific post IDs
            - post: The tweet text

    Raises:
        httpx.HTTPStatusError: If the API request fails
    """
    headers = {
        "Authorization": f"Bearer {AYRSHARE_PIVOT5_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "post": tweet_text,
        "platforms": ["twitter"],
        "mediaUrls": [media_url],
    }

    # Add Twitter-specific options
    twitter_options = {}

    if is_thread and thread_id:
        twitter_options["thread"] = True
        twitter_options["in_reply_to_tweet_id"] = thread_id

    if twitter_options:
        payload["twitterOptions"] = twitter_options

    # Add schedule time if provided (Ayrshare uses "scheduleDate" not "scheduledDate")
    if schedule_time:
        payload["scheduleDate"] = schedule_time

    print(f"\n=== Ayrshare Twitter Post ===")
    print(f"Tweet length: {len(tweet_text)} chars")
    print(f"Scheduled: {schedule_time or 'immediate'}")
    print(f"Thread: {is_thread}")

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


async def post_twitter_batch(
    posts: list[dict],
    schedule_staggered: bool = True,
    base_date: Optional[datetime] = None,
    timeout: int = 120
) -> list[dict]:
    """
    Post multiple Twitter posts, optionally with staggered scheduling.

    Args:
        posts: List of post dicts with keys:
            - media_url: Cloudinary image URL
            - tweet_text: Tweet content
        schedule_staggered: If True, schedule 15 minutes apart (default True)
        base_date: Optional base date for scheduling (defaults to tomorrow)
        timeout: Request timeout per post

    Returns:
        List of Ayrshare API responses for each post
    """
    results = []

    # Generate schedule times if staggering
    schedule_times = []
    if schedule_staggered:
        schedule_times = get_scheduled_times(len(posts), base_date)

    for i, post in enumerate(posts):
        schedule_time = schedule_times[i] if i < len(schedule_times) else None

        try:
            result = await post_twitter_thread(
                media_url=post["media_url"],
                tweet_text=post["tweet_text"],
                schedule_time=schedule_time,
                timeout=timeout
            )
            results.append({
                "order": i + 1,
                "success": True,
                "ayrshare_id": result.get("id"),
                "scheduled_time": schedule_time,
                **result
            })
        except Exception as e:
            results.append({
                "order": i + 1,
                "success": False,
                "error": str(e),
                "scheduled_time": schedule_time
            })

    return results


async def get_twitter_post_status(post_id: str) -> dict:
    """
    Get the status of a Twitter post from Ayrshare.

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


async def delete_twitter_post(post_id: str) -> dict:
    """
    Delete a Twitter post from Ayrshare.

    Args:
        post_id: The Ayrshare post ID

    Returns:
        dict: Deletion confirmation from Ayrshare
    """
    headers = {
        "Authorization": f"Bearer {AYRSHARE_PIVOT5_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "id": post_id,
        "platforms": ["twitter"]
    }

    async with httpx.AsyncClient() as client:
        response = await client.delete(
            f"{AYRSHARE_API_URL}/post",
            headers=headers,
            json=payload,
            timeout=30
        )
        response.raise_for_status()
        return response.json()


async def post_single_tweet(
    tweet_text: str,
    media_url: str | None = None,
    reply_to_tweet_id: str | None = None,
    timeout: int = 60
) -> dict:
    """
    Post a single tweet via Ayrshare.

    Args:
        tweet_text: The tweet content (max 280 chars)
        media_url: Optional media URL for the tweet
        reply_to_tweet_id: If set, this tweet is a reply to the given tweet ID

    Returns:
        dict: Ayrshare response with Twitter post ID
    """
    headers = {
        "Authorization": f"Bearer {AYRSHARE_PIVOT5_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "post": tweet_text,
        "platforms": ["twitter"],
    }

    if media_url:
        payload["mediaUrls"] = [media_url]

    if reply_to_tweet_id:
        payload["twitterOptions"] = {
            "in_reply_to_tweet_id": reply_to_tweet_id
        }

    print(f"  Tweet: {tweet_text[:50]}..." if len(tweet_text) > 50 else f"  Tweet: {tweet_text}")
    print(f"  Reply to: {reply_to_tweet_id or 'N/A'}")
    print(f"  Has image: {bool(media_url)}")

    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{AYRSHARE_API_URL}/post",
            headers=headers,
            json=payload,
            timeout=timeout
        )
        response.raise_for_status()
        return response.json()


async def post_twitter_story_thread(
    story_data: dict,
    media_url: str | None = None,
    schedule_time: str | None = None,
    timeout: int = 120
) -> dict:
    """
    Post a Twitter thread for a single story using Ayrshare's thread option.

    THIS MATCHES N8N WORKFLOW EXACTLY:
    - Send ONE post with all content concatenated
    - Let Ayrshare split it with twitterOptions.thread = true
    - Image goes on first tweet via mediaUrls array

    Args:
        story_data: Dict with keys: headline, b1, b2, b3, question
        media_url: Ayrshare media URL for infographic (first tweet only)
        schedule_time: Optional ISO 8601 UTC time (e.g., "2025-11-30T10:00:00Z")
        timeout: Request timeout

    Returns:
        dict with success, thread_id, thread_url, etc.
    """
    import re

    def strip_html(text):
        """Strip HTML tags from text (matching n8n's stripHtml function)."""
        return re.sub(r'<[^>]*>', '', text or '')

    # CRITICAL: Each tweet segment must be <280 chars for Ayrshare thread splitting
    # Use truncate_tweet_text() on each piece BEFORE concatenating
    headline = truncate_tweet_text(story_data.get("headline", ""))
    b1 = truncate_tweet_text(strip_html(story_data.get("b1", "")))
    b2 = truncate_tweet_text(strip_html(story_data.get("b2", "")))
    b3 = truncate_tweet_text(strip_html(story_data.get("b3", "")))
    question = truncate_tweet_text(story_data.get("question", ""))

    # Concatenate EXACTLY like n8n: headline + b1 + b2 + b3 + question
    post_content = f"{headline}\n\n{b1}\n\n{b2}\n\n{b3}\n\n{question}"

    print(f"\n=== Posting Twitter Thread (n8n style) ===")
    print(f"Content length: {len(post_content)} chars")
    print(f"Has image: {bool(media_url)}")
    print(f"Scheduled: {schedule_time or 'IMMEDIATE'}")

    headers = {
        "Authorization": f"Bearer {AYRSHARE_PIVOT5_KEY}",
        "Content-Type": "application/json"
    }

    # Build payload EXACTLY like n8n
    payload = {
        "post": post_content,
        "platforms": ["twitter"],
        "twitterOptions": {
            "thread": True,
            "threadNumber": False,
        }
    }

    # Add mediaUrls only if we have an image
    if media_url:
        payload["twitterOptions"]["mediaUrls"] = [media_url, None, None, None, None]

    # Add schedule time if provided (for scheduled posts)
    if schedule_time:
        payload["scheduleDate"] = schedule_time

    print(f"Payload: {payload}")

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{AYRSHARE_API_URL}/post",
                headers=headers,
                json=payload,
                timeout=timeout
            )
            response.raise_for_status()
            result = response.json()

        print(f"Ayrshare response: {result}")

        # Extract thread info from the nested response structure
        # Response format: postIds: [{platform: "twitter", posts: [{id: "...", postUrl: "..."}, ...]}]
        post_ids = result.get("postIds", [])
        thread_id = None
        thread_url = None

        for platform_result in post_ids:
            if platform_result.get("platform") == "twitter":
                posts = platform_result.get("posts", [])
                if posts:
                    # First post is the thread head
                    thread_id = posts[0].get("id")
                    thread_url = posts[0].get("postUrl")
                break

        return {
            "success": True,
            "thread_id": thread_id,
            "thread_url": thread_url,
            "ayrshare_id": result.get("id"),
            "scheduled_time": schedule_time,
            "tweets_posted": [{"success": True, "content": post_content[:100]}],
            "tweet_count": 5  # Ayrshare splits into 5 tweets
        }

    except httpx.HTTPStatusError as e:
        error_body = e.response.text if hasattr(e.response, 'text') else str(e)
        print(f"ERROR posting thread (HTTP {e.response.status_code}): {error_body}")
        return {
            "success": False,
            "error": f"HTTP {e.response.status_code}: {error_body}",
            "tweets_posted": []
        }
    except Exception as e:
        print(f"ERROR posting thread: {e}")
        return {
            "success": False,
            "error": str(e),
            "tweets_posted": []
        }
