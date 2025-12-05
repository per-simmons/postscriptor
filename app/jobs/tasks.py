"""
RQ Task definitions for background processing.

Jobs:
- poll_all_feeds: Periodic job to check all feeds for new posts
- poll_single_feed: Poll a specific feed
- process_newsletter: Full processing pipeline for a new post
- extract_content: AI content extraction
- process_images: Image processing pipeline
- publish_to_all_platforms: Publish to all enabled platforms
- publish_to_platform: Publish to a specific platform
- generate_video_background: Video generation pipeline (TikTok/Reels)
- publish_video_to_platforms: Publish video via Ayrshare
"""
import feedparser
import ssl
import urllib.request
from datetime import datetime
from rq import get_current_job
from rq.decorators import job

from app.jobs.scheduler import get_redis_connection
from app.services.supabase import get_supabase_client


def fetch_and_parse_feed(feed_url: str):
    """
    Fetch and parse an RSS feed with proper headers and SSL handling.
    Handles SSL certificate issues and 403 Forbidden errors.
    """
    # Create SSL context that doesn't verify (for macOS dev environments)
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    # Add User-Agent header to avoid 403 Forbidden
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }

    request = urllib.request.Request(feed_url, headers=headers)
    response = urllib.request.urlopen(request, context=ctx, timeout=30)
    content = response.read()
    return feedparser.parse(content)


# ----- RSS POLLING JOBS -----

@job('default', connection=get_redis_connection(), timeout=300)
def poll_all_feeds():
    """
    Poll all active RSS feeds for new posts.
    Runs periodically via rq-scheduler.
    """
    supabase = get_supabase_client()

    # Get all active feeds
    response = supabase.table("rss_feeds") \
        .select("id, feed_url, last_post_guid") \
        .eq("is_active", True) \
        .execute()

    feeds = response.data
    print(f"📡 Polling {len(feeds)} feeds...")

    new_posts = 0
    for feed in feeds:
        try:
            has_new = check_feed_for_new_posts(
                feed["id"],
                feed["feed_url"],
                feed.get("last_post_guid")
            )
            if has_new:
                new_posts += 1
        except Exception as e:
            print(f"❌ Error polling feed {feed['id']}: {e}")

    print(f"✅ Polling complete. Found {new_posts} new posts.")
    return {"feeds_polled": len(feeds), "new_posts": new_posts}


@job('default', connection=get_redis_connection(), timeout=120)
def poll_single_feed(feed_id: str):
    """Poll a single feed (manual trigger)."""
    supabase = get_supabase_client()

    feed = supabase.table("rss_feeds") \
        .select("id, feed_url, last_post_guid") \
        .eq("id", feed_id) \
        .single() \
        .execute()

    if not feed.data:
        return {"error": "Feed not found"}

    has_new = check_feed_for_new_posts(
        feed.data["id"],
        feed.data["feed_url"],
        feed.data.get("last_post_guid")
    )

    return {"feed_id": feed_id, "has_new_post": has_new}


def check_feed_for_new_posts(feed_id: str, feed_url: str, last_guid: str = None) -> bool:
    """
    Check a feed for new posts and queue processing if found.

    Returns True if a new post was found.
    """
    supabase = get_supabase_client()

    # Parse the feed with proper headers and SSL handling
    feed = fetch_and_parse_feed(feed_url)

    if not feed.entries:
        return False

    latest_entry = feed.entries[0]
    latest_guid = latest_entry.get('id') or latest_entry.get('link')

    # Check if this is a new post
    if latest_guid == last_guid:
        # No new posts
        supabase.table("rss_feeds") \
            .update({"last_polled_at": datetime.utcnow().isoformat()}) \
            .eq("id", feed_id) \
            .execute()
        return False

    # New post found! Create a processing job
    job_data = {
        "feed_id": feed_id,
        "post_guid": latest_guid,
        "post_title": latest_entry.get('title', 'Untitled'),
        "post_url": latest_entry.get('link', ''),
        "raw_html": get_entry_content(latest_entry),
        "status": "pending",
    }

    job_response = supabase.table("processing_jobs").insert(job_data).execute()
    job_id = job_response.data[0]["id"]

    # Update feed with new guid and poll time
    supabase.table("rss_feeds") \
        .update({
            "last_polled_at": datetime.utcnow().isoformat(),
            "last_post_guid": latest_guid
        }) \
        .eq("id", feed_id) \
        .execute()

    # Queue the processing job
    process_newsletter.delay(job_id)

    print(f"📝 New post found: {job_data['post_title']}")
    return True


def get_entry_content(entry) -> str:
    """Extract HTML content from RSS entry."""
    if 'content' in entry and entry.content:
        return entry.content[0].value
    elif 'summary' in entry:
        return entry.summary
    elif 'description' in entry:
        return entry.description
    return ''


# ----- PROCESSING JOBS -----

@job('default', connection=get_redis_connection(), timeout=600)
def process_newsletter(job_id: str):
    """
    Full processing pipeline for a newsletter post.

    1. Extract content with AI
    2. Process images
    3. Generate carousel slides
    4. Create social post for approval
    """
    supabase = get_supabase_client()

    # Update job status
    supabase.table("processing_jobs") \
        .update({"status": "processing", "started_at": datetime.utcnow().isoformat()}) \
        .eq("id", job_id) \
        .execute()

    try:
        # Get job data
        job_response = supabase.table("processing_jobs") \
            .select("*, rss_feeds(user_id, carousel_style, max_slides, default_platforms)") \
            .eq("id", job_id) \
            .single() \
            .execute()

        job_data = job_response.data
        feed_settings = job_data.get("rss_feeds", {})

        # Step 1: Extract content with AI
        from app.core.extractor import extract_newsletter_content
        extracted = extract_newsletter_content(
            job_data["raw_html"],
            job_data["post_title"]
        )

        # Update job with extracted content
        supabase.table("processing_jobs") \
            .update({
                "extracted_content": extracted,
                "newsletter_type": extracted.get("newsletter_type")
            }) \
            .eq("id", job_id) \
            .execute()

        # Step 2: Process images
        from app.core.image_processor import process_carousel_images
        processed_images = process_carousel_images(
            extracted.get("sections", []),
            job_data["raw_html"]
        )

        # Step 3: Generate carousel slides
        from app.core.carousel import generate_carousel_slides
        slides = generate_carousel_slides(
            extracted,
            processed_images,
            style=feed_settings.get("carousel_style", "minimal"),
            max_slides=feed_settings.get("max_slides", 10)
        )

        # Step 4: Create social post for approval
        user_id = feed_settings.get("user_id")
        default_platforms = feed_settings.get("default_platforms", ["instagram"])

        social_post_data = {
            "job_id": job_id,
            "user_id": user_id,
            "status": "pending_approval",
            "base_slides": slides,
            "base_caption": extracted.get("suggested_caption", ""),
            "base_hashtags": extracted.get("suggested_hashtags", []),
        }

        social_post_response = supabase.table("social_posts").insert(social_post_data).execute()
        social_post_id = social_post_response.data[0]["id"]

        # Create platform-specific posts
        for platform in ["instagram", "tiktok", "linkedin", "twitter", "facebook"]:
            platform_post_data = {
                "social_post_id": social_post_id,
                "platform": platform,
                "is_enabled": platform in default_platforms,
                "slides": slides,  # Will be adapted per platform
                "caption": extracted.get("suggested_caption", ""),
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

        print(f"✅ Processing complete for job {job_id}")
        return {"status": "completed", "social_post_id": social_post_id}

    except Exception as e:
        # Mark job as failed
        supabase.table("processing_jobs") \
            .update({
                "status": "failed",
                "error_message": str(e),
                "completed_at": datetime.utcnow().isoformat()
            }) \
            .eq("id", job_id) \
            .execute()

        print(f"❌ Processing failed for job {job_id}: {e}")
        raise


# ----- PUBLISHING JOBS -----

@job('high', connection=get_redis_connection(), timeout=300)
def publish_to_all_platforms(post_id: str):
    """Publish to all enabled platforms."""
    supabase = get_supabase_client()

    # Get all enabled platform posts
    response = supabase.table("platform_posts") \
        .select("*") \
        .eq("social_post_id", post_id) \
        .eq("is_enabled", True) \
        .execute()

    results = []
    for platform_post in response.data:
        try:
            result = publish_to_single_platform(platform_post)
            results.append({"platform": platform_post["platform"], "success": True, **result})
        except Exception as e:
            results.append({"platform": platform_post["platform"], "success": False, "error": str(e)})

    # Update social post status
    all_success = all(r["success"] for r in results)
    supabase.table("social_posts") \
        .update({"status": "published" if all_success else "partially_published"}) \
        .eq("id", post_id) \
        .execute()

    return {"results": results}


@job('high', connection=get_redis_connection(), timeout=120)
def publish_to_platform(post_id: str, platform: str):
    """Publish to a specific platform."""
    supabase = get_supabase_client()

    platform_post = supabase.table("platform_posts") \
        .select("*") \
        .eq("social_post_id", post_id) \
        .eq("platform", platform) \
        .single() \
        .execute()

    if not platform_post.data:
        return {"error": "Platform post not found"}

    return publish_to_single_platform(platform_post.data)


def publish_to_single_platform(platform_post: dict) -> dict:
    """
    Publish to a single platform via Ayrshare unified API.
    """
    platform = platform_post["platform"]
    supabase = get_supabase_client()

    # Update status to publishing
    supabase.table("platform_posts") \
        .update({"publish_status": "publishing"}) \
        .eq("id", platform_post["id"]) \
        .execute()

    try:
        # Use Ayrshare unified API for all platforms
        from app.services.ayrshare import publish_single_platform
        result = publish_single_platform(platform_post)

        # Update status to published
        supabase.table("platform_posts") \
            .update({
                "publish_status": "published",
                "platform_post_id": result.get("platform_post_id"),
                "ayrshare_post_id": result.get("post_id"),
                "permalink": result.get("permalink"),
                "published_at": datetime.utcnow().isoformat()
            }) \
            .eq("id", platform_post["id"]) \
            .execute()

        return result

    except Exception as e:
        # Update status to failed
        supabase.table("platform_posts") \
            .update({
                "publish_status": "failed",
                "error_message": str(e)
            }) \
            .eq("id", platform_post["id"]) \
            .execute()

        raise


# ----- VIDEO GENERATION JOBS -----

@job('high', connection=get_redis_connection(), timeout=3600)
def generate_video_background(job_id: str):
    """
    Background job for video generation pipeline.

    Runs the full 7-step video pipeline:
    1. Fetch stories from Airtable
    2. Fetch subject line from Airtable daily table
    3. Generate cover SVG via render_social_subject
    4. Process stories (Gemini resize + SVG overlay)
    5. Animate images via Kling 2.5 Turbo Pro
    6. Stitch videos via lucataco/video-merge
    7. Add background music via Cloudinary

    Timeout: 1 hour (videos typically take 15-20 min)
    """
    import asyncio
    supabase = get_supabase_client()

    # Update job status to processing
    supabase.table("video_jobs") \
        .update({
            "status": "processing",
            "started_at": datetime.utcnow().isoformat(),
            "current_step": "initializing"
        }) \
        .eq("id", job_id) \
        .execute()

    def update_progress(progress):
        """Callback to update job progress in database."""
        supabase.table("video_jobs") \
            .update({
                "current_step": progress.current_step,
                "progress_percent": progress.progress_percent,
                "stories_count": progress.stories_count,
                "clips_animated": progress.clips_animated,
            }) \
            .eq("id", job_id) \
            .execute()

    try:
        # Get user_id from job
        job_response = supabase.table("video_jobs") \
            .select("user_id") \
            .eq("id", job_id) \
            .single() \
            .execute()

        user_id = job_response.data["user_id"]

        # Run the video pipeline
        from app.core.video_processor import generate_video
        result = asyncio.run(generate_video(progress_callback=update_progress))

        if not result.success:
            raise Exception(result.error or "Video generation failed")

        # Create video_posts record
        video_post_data = {
            "job_id": job_id,
            "user_id": user_id,
            "status": "pending_review",
            "video_url": result.video_url,
            "subject_line": result.subject_line,
            "title_date": result.title_date,
            "stories_count": result.stories_count,
            "duration_seconds": result.duration_seconds,
            "metadata": result.metadata,
        }

        supabase.table("video_posts").insert(video_post_data).execute()

        # Update job as completed
        supabase.table("video_jobs") \
            .update({
                "status": "completed",
                "completed_at": datetime.utcnow().isoformat(),
                "progress_percent": 100,
                "current_step": "completed"
            }) \
            .eq("id", job_id) \
            .execute()

        print(f"Video generation complete for job {job_id}")
        return {"status": "completed", "video_url": result.video_url}

    except Exception as e:
        # Mark job as failed
        supabase.table("video_jobs") \
            .update({
                "status": "failed",
                "error_message": str(e),
                "completed_at": datetime.utcnow().isoformat()
            }) \
            .eq("id", job_id) \
            .execute()

        print(f"Video generation failed for job {job_id}: {e}")
        raise


@job('high', connection=get_redis_connection(), timeout=300)
def publish_video_to_platforms(video_id: str, platforms: list[str]):
    """
    Publish a generated video to social platforms via Ayrshare.

    Platforms: tiktok, instagram (Reels)
    """
    supabase = get_supabase_client()

    # Get video details
    video = supabase.table("video_posts") \
        .select("*") \
        .eq("id", video_id) \
        .single() \
        .execute()

    if not video.data:
        raise Exception(f"Video {video_id} not found")

    try:
        from app.services.ayrshare import publish_video
        result = publish_video(
            video_url=video.data["video_url"],
            title=video.data.get("subject_line", "AI News"),
            platforms=platforms
        )

        # Update video status
        supabase.table("video_posts") \
            .update({
                "status": "published",
                "published_at": datetime.utcnow().isoformat(),
                "publish_platforms": result
            }) \
            .eq("id", video_id) \
            .execute()

        print(f"Video {video_id} published to {platforms}")
        return {"status": "published", "platforms": result}

    except Exception as e:
        # Update status to failed
        supabase.table("video_posts") \
            .update({
                "status": "publish_failed",
                "metadata": {
                    **video.data.get("metadata", {}),
                    "publish_error": str(e)
                }
            }) \
            .eq("id", video_id) \
            .execute()

        print(f"Video publish failed for {video_id}: {e}")
        raise
