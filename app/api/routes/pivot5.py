"""
Pivot 5 Social Post Generation API.

Generates Instagram/Facebook carousel posts from Airtable AI story data.
Generates Twitter/X individual thread posts with engagement questions.
Publishes to social platforms via Ayrshare integration.
"""
import asyncio
from datetime import datetime
from typing import Optional, List
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, Body
from pydantic import BaseModel

from app.services.supabase import get_supabase_client
from app.services.execution_logger import ExecutionLogger
from app.core.extractor_pivot5 import fetch_airtable_stories
from app.core.image_processor_pivot5 import process_pivot5_carousel
from app.services.openai_image import generate_caption_with_gpt5
from app.services.ayrshare_pivot5 import publish_pivot5_carousel

# Twitter-specific imports
from app.services.gemini_twitter import generate_twitter_infographic
from app.services.openai_twitter import generate_twitter_thread_content
from app.services.ayrshare_twitter import (
    post_twitter_batch,
    post_twitter_story_thread,  # NEW: Posts 5-tweet thread per story
    get_scheduled_times,
    upload_image_to_ayrshare,  # Use Ayrshare upload, NOT Cloudinary (matches n8n workflow)
)

router = APIRouter()

# Default test user UUID (matches feeds.py)
TEST_USER_ID = "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11"


# ----- Pydantic Models -----

class GenerateResponse(BaseModel):
    """Response model for Pivot 5 generation."""
    success: bool
    social_post_id: Optional[str] = None
    job_id: Optional[str] = None
    message: str
    story_count: int = 0
    slide_count: int = 0
    caption_preview: Optional[str] = None
    error: Optional[str] = None


class PublishRequest(BaseModel):
    """Request model for publishing a post."""
    platforms: List[str] = ["instagram", "facebook"]


class PublishResponse(BaseModel):
    """Response model for Pivot 5 publish."""
    success: bool
    post_id: str
    ayrshare_id: Optional[str] = None
    platforms: List[str] = []
    permalinks: Optional[dict] = None
    error: Optional[str] = None


# ----- Twitter-specific Models -----

class TwitterGenerateResponse(BaseModel):
    """Response model for Twitter thread generation."""
    success: bool
    social_post_id: Optional[str] = None
    job_id: Optional[str] = None
    message: str
    story_count: int = 0
    thread_count: int = 0
    scheduled_times: List[str] = []
    error: Optional[str] = None


class TwitterPublishResponse(BaseModel):
    """Response model for Twitter publish."""
    success: bool
    post_id: str
    posts_scheduled: int = 0
    ayrshare_responses: List[dict] = []
    error: Optional[str] = None


# ----- Endpoints -----

@router.post("/generate")
async def generate_pivot5_post(
    user_id: str = TEST_USER_ID,
    platform: str = "instagram"
) -> GenerateResponse:
    """
    Generate Pivot 5 Instagram/Facebook carousel post from Airtable.

    Full workflow (matching n8n):
    1. Fetch 5 published AI stories from Airtable
    2. Compute title date (Eastern time)
    3. Process 6 carousel images in parallel:
       - Slide 0: Title slide with date
       - Slides 1-5: Story slides with OpenAI resize → Supabase SVG → Cloudinary PNG
    4. Generate caption with OpenAI GPT-5
    5. Save to processing_jobs and social_posts tables
    6. Return generated post for review/approval

    Returns:
        GenerateResponse with social_post_id and metadata

    Raises:
        HTTPException: If Airtable fetch fails or generation error
    """
    supabase = get_supabase_client()

    try:
        # Step 1: Fetch 5 stories from Airtable
        print("\n=== Pivot 5 Generation Started ===\n")
        print("Step 1: Fetching Airtable stories...")

        airtable_data = fetch_airtable_stories(limit=5)
        stories = airtable_data["stories"]

        print(f"✓ Fetched {len(stories)} stories from Airtable")

        # Step 2: Compute title date (Eastern time, formatted)
        # Example: "November 28, 2025"
        eastern = ZoneInfo("America/New_York")
        now_eastern = datetime.now(eastern)
        title_date = now_eastern.strftime("%B %d, %Y")

        print(f"✓ Title date: {title_date}")

        # Step 3: Process 6 carousel images in parallel
        print(f"\nStep 2: Processing carousel images (1 title + {len(stories)} stories) for {platform}...")

        processed_slides = await process_pivot5_carousel(
            stories=stories,
            title_date=title_date,
            platform=platform
        )

        # Extract final image URLs from ImageResult objects
        slide_urls = [slide.url for slide in processed_slides if slide.status == "success" and slide.url]

        if len(slide_urls) < 4:
            print(f"⚠️ Warning: Only {len(slide_urls)}/6 slides succeeded (minimum 4 required)")

        print(f"✓ Processed {len(processed_slides)} slides, {len(slide_urls)} with URLs")

        # Step 4: Generate caption with GPT-5
        print(f"\nStep 3: Generating caption with GPT-5...")

        caption = await generate_caption_with_gpt5(
            stories=stories,
            title_date=title_date,
            platform=platform
        )

        caption_preview = caption[:100] + "..." if len(caption) > 100 else caption
        print(f"✓ Caption generated: {caption_preview}")

        # Step 5: Create processing job record
        print(f"\nStep 4: Saving to database...")

        job_data = {
            "feed_id": None,  # Pivot 5 has no RSS feed
            "source_type": "pivot5_airtable",
            "source_metadata": {
                "story_count": len(stories),
                "title_date": title_date,
                "airtable_record_ids": [s.get("recordId") for s in stories],
            },
            "post_guid": f"pivot5-{now_eastern.strftime('%Y%m%d')}",  # Unique daily identifier
            "post_title": f"Pivot 5 Daily Brief - {title_date}",
            "post_url": "",  # No source URL for Pivot 5
            "raw_html": "",  # No HTML for Pivot 5
            "status": "completed",
            "started_at": datetime.utcnow().isoformat(),
            "completed_at": datetime.utcnow().isoformat(),
        }

        # Delete any existing posts for today to force fresh generation
        # This ensures we always get the latest articles from Airtable
        existing_job = supabase.table("processing_jobs") \
            .select("id") \
            .eq("post_guid", job_data["post_guid"]) \
            .eq("source_type", "pivot5_airtable") \
            .execute()

        if existing_job.data:
            old_job_id = existing_job.data[0]["id"]
            print(f"⚠️ Found existing job for today: {old_job_id}")

            # Delete associated social posts first (foreign key constraint)
            supabase.table("social_posts") \
                .delete() \
                .eq("job_id", old_job_id) \
                .execute()
            print(f"✓ Deleted old social posts for job: {old_job_id}")

            # Delete the old processing job
            supabase.table("processing_jobs") \
                .delete() \
                .eq("id", old_job_id) \
                .execute()
            print(f"✓ Deleted old processing job: {old_job_id}")

        # Always create fresh processing job
        job_result = supabase.table("processing_jobs").insert(job_data).execute()
        job_id = job_result.data[0]["id"]
        print(f"✓ Created processing job: {job_id}")

        # Step 6: Create social post record
        social_post_data = {
            "job_id": job_id,
            "user_id": user_id,
            "platform": platform,  # Store which platform this was generated for
            "base_caption": caption,
            "base_hashtags": [],  # Pivot 5 uses no hashtags per n8n workflow
            "base_slides": [
                {
                    "slide_index": slide.slide_index,
                    "image_url": slide.url,
                    "type": slide.type,
                    "headline": (
                        stories[slide.slide_index - 1].get("headline")  # slides 1-5 map to stories 0-4
                        if slide.type == "story" and slide.slide_index > 0 and (slide.slide_index - 1) < len(stories)
                        else title_date  # title slide
                    ),
                }
                for slide in processed_slides
            ],
            "status": "pending_review",  # Requires manual approval before posting
            "created_at": datetime.utcnow().isoformat(),
        }

        # Create fresh social post (old posts were deleted above)
        social_post_result = supabase.table("social_posts").insert(social_post_data).execute()
        social_post_id = social_post_result.data[0]["id"]

        print(f"✓ Created social post: {social_post_id}")
        print("\n=== Pivot 5 Generation Complete ===\n")

        return GenerateResponse(
            success=True,
            social_post_id=social_post_id,
            job_id=job_id,
            message="Pivot 5 post generated successfully! Ready for review.",
            story_count=len(stories),
            slide_count=len(processed_slides),
            caption_preview=caption_preview
        )

    except ValueError as e:
        # Handle validation errors (e.g., not exactly 5 stories)
        print(f"✗ Validation error: {e}")
        raise HTTPException(
            status_code=400,
            detail=f"Airtable validation error: {str(e)}"
        )

    except Exception as e:
        # Handle all other errors
        print(f"✗ Generation failed: {e}")
        import traceback
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail=f"Pivot 5 generation failed: {str(e)}"
        )


@router.post("/publish/{post_id}")
async def publish_pivot5_post(
    post_id: str,
    request: PublishRequest = Body(default=PublishRequest()),
    user_id: str = TEST_USER_ID
) -> PublishResponse:
    """
    Publish a generated Pivot 5 post to Ayrshare.

    This endpoint:
    1. Retrieves the post from the database
    2. Extracts media URLs from base_slides
    3. Calls Ayrshare API to publish
    4. Updates the post with publish status and Ayrshare response

    Args:
        post_id: The social post ID from generation
        request: PublishRequest with platforms list (default: ["instagram", "facebook"])

    Platform options:
        - ["instagram", "facebook"] - Same content to both (default)
        - ["linkedin"] - Professional format

    Returns:
        PublishResponse with success status and permalinks

    Raises:
        HTTPException: If post not found or publish fails
    """
    supabase = get_supabase_client()

    # Start execution logging
    logger = ExecutionLogger(user_id)
    log_id = logger.start_execution(
        execution_type="carousel_publish",
        post_id=post_id,
        platforms=request.platforms,
        metadata={"source": "manual"}
    )

    try:
        print(f"\n=== Pivot 5 Publish Started ===")
        print(f"Post ID: {post_id}")
        print(f"Platforms: {request.platforms}")

        # Step 1: Get post from database
        post_result = supabase.table("social_posts") \
            .select("*") \
            .eq("id", post_id) \
            .single() \
            .execute()

        if not post_result.data:
            raise HTTPException(
                status_code=404,
                detail=f"Post not found: {post_id}"
            )

        post = post_result.data
        print(f"Found post with {len(post.get('base_slides', []))} slides")

        # Step 2: Extract media URLs from base_slides
        slides = post.get("base_slides", [])
        media_urls = [
            slide.get("image_url")
            for slide in slides
            if slide.get("image_url")
        ]

        if not media_urls:
            raise HTTPException(
                status_code=400,
                detail="No image URLs found in post slides"
            )

        print(f"Extracted {len(media_urls)} media URLs")

        # Step 3: Get caption
        caption = post.get("base_caption", "")
        if not caption:
            raise HTTPException(
                status_code=400,
                detail="No caption found in post"
            )

        # Step 4: Call Ayrshare API
        print(f"Publishing to Ayrshare...")
        ayrshare_result = await publish_pivot5_carousel(
            platforms=request.platforms,
            media_urls=media_urls,
            caption=caption
        )

        print(f"Ayrshare response: {ayrshare_result.get('status', 'unknown')}")

        # Step 5: Update post with Ayrshare response
        update_data = {
            "status": "published",
            "published_at": datetime.utcnow().isoformat(),
            "ayrshare_response": ayrshare_result,
        }

        supabase.table("social_posts") \
            .update(update_data) \
            .eq("id", post_id) \
            .execute()

        print(f"Post status updated to 'published'")
        print("=== Pivot 5 Publish Complete ===\n")

        # Extract permalinks from response if available
        permalinks = {}
        if "postIds" in ayrshare_result:
            for platform, platform_id in ayrshare_result["postIds"].items():
                # Construct permalink based on platform
                if platform == "instagram":
                    permalinks[platform] = f"https://instagram.com/p/{platform_id}"
                elif platform == "facebook":
                    permalinks[platform] = f"https://facebook.com/{platform_id}"
                elif platform == "linkedin":
                    permalinks[platform] = f"https://linkedin.com/feed/update/{platform_id}"

        # Log successful execution
        logger.complete_execution(
            log_id=log_id,
            result_data={
                "ayrshare_id": ayrshare_result.get("id"),
                "permalinks": permalinks,
                "slide_count": len(media_urls),
            }
        )

        return PublishResponse(
            success=True,
            post_id=post_id,
            ayrshare_id=ayrshare_result.get("id"),
            platforms=request.platforms,
            permalinks=permalinks if permalinks else None
        )

    except HTTPException as e:
        # Log failed execution
        logger.fail_execution(log_id=log_id, error_message=str(e.detail))
        raise

    except Exception as e:
        print(f"Publish failed: {e}")
        import traceback
        traceback.print_exc()

        # Log failed execution
        logger.fail_execution(log_id=log_id, error_message=str(e))

        # Update post with error status
        try:
            supabase.table("social_posts") \
                .update({
                    "status": "publish_failed",
                    "ayrshare_response": {"error": str(e)}
                }) \
                .eq("id", post_id) \
                .execute()
        except Exception:
            pass

        raise HTTPException(
            status_code=500,
            detail=f"Publish failed: {str(e)}"
        )


@router.get("/health")
async def pivot5_health():
    """Health check for Pivot 5 endpoints."""
    return {
        "status": "healthy",
        "service": "pivot5",
        "endpoints": [
            "POST /api/pivot5/generate",
            "POST /api/pivot5/publish/{post_id}",
            "POST /api/pivot5/generate-twitter",
            "POST /api/pivot5/publish-twitter/{post_id}"
        ]
    }


# ----- Twitter/X Endpoints -----

@router.post("/generate-twitter")
async def generate_twitter_posts(
    user_id: str = TEST_USER_ID
) -> TwitterGenerateResponse:
    """
    Generate 5 individual Twitter/X posts from Airtable stories.

    Twitter workflow (from n8n):
    1. Fetch 5 published AI stories from Airtable
    2. Generate 1:1 square infographic for each story via Gemini
    3. Upload each image to Cloudinary
    4. Generate engagement questions via GPT-5
    5. Create social post record with thread content
    6. Return scheduled times for staggered posting (5:00, 5:15, 5:30, 5:45, 6:00 AM ET)

    Key differences from Instagram/Facebook:
    - 1:1 square images (not 4:5 carousel)
    - Individual posts with engagement questions (not single carousel)
    - Staggered scheduling 15 minutes apart

    Returns:
        TwitterGenerateResponse with social_post_id and scheduled times

    Raises:
        HTTPException: If Airtable fetch fails or generation error
    """
    supabase = get_supabase_client()

    try:
        # Step 1: Fetch 5 stories from Airtable
        print("\n=== Twitter Generation Started ===\n")
        print("Step 1: Fetching Airtable stories...")

        airtable_data = fetch_airtable_stories(limit=5)
        stories = airtable_data["stories"]

        print(f"✓ Fetched {len(stories)} stories from Airtable")

        # Step 2: Generate engagement questions and thread content via GPT-5
        print("\nStep 2: Generating engagement questions via GPT-5...")

        thread_content = await generate_twitter_thread_content(stories)

        print(f"✓ Generated {len(thread_content)} thread posts with questions")

        # Step 3: Generate 1:1 infographics for each story via Gemini
        print("\nStep 3: Generating Twitter infographics via Gemini...")

        twitter_posts = []
        for i, (story, thread) in enumerate(zip(stories, thread_content)):
            print(f"  Processing story {i+1}/5: {story.get('headline', 'N/A')[:40]}...")

            # Generate infographic
            infographic_bytes = await generate_twitter_infographic(
                story=story,
                source_image_url=story.get("image_raw_url")
            )

            # Upload to Ayrshare (NOT Cloudinary - matches n8n workflow)
            # n8n uploads directly to https://app.ayrshare.com/api/upload
            ayrshare_media_url = await upload_image_to_ayrshare(
                infographic_bytes,
                f"pivot5_twitter_{datetime.now().strftime('%Y%m%d')}_story_{i+1}.png"
            )

            # Store structured thread data (5 tweets per story)
            twitter_posts.append({
                "order": i + 1,
                "headline": thread["headline"],
                "b1": thread["b1"],  # Bullet point 1 (separate tweet)
                "b2": thread["b2"],  # Bullet point 2 (separate tweet)
                "b3": thread["b3"],  # Bullet point 3 (separate tweet)
                "question": thread["question"],  # Engagement question (separate tweet)
                "media_url": ayrshare_media_url,
                "story_record_id": story.get("recordId")
            })

            print(f"  ✓ Story {i+1} infographic uploaded: {ayrshare_media_url[:60]}...")

            # Rate limit: wait 8 seconds before next Gemini call (matches n8n workflow)
            if i < len(stories) - 1:  # Don't wait after last story
                print(f"  ⏳ Rate limiting: waiting 8 seconds before next Gemini call...")
                await asyncio.sleep(8)

        # Step 4: Get scheduled times (staggered 15 min apart starting 5 AM ET)
        scheduled_times = get_scheduled_times(count=len(twitter_posts))

        print(f"\nStep 4: Scheduled times generated:")
        for i, time in enumerate(scheduled_times):
            print(f"  Post {i+1}: {time}")

        # Step 5: Create processing job record
        print("\nStep 5: Saving to database...")

        eastern = ZoneInfo("America/New_York")
        now_eastern = datetime.now(eastern)
        title_date = now_eastern.strftime("%B %d, %Y")

        job_data = {
            "feed_id": None,
            "source_type": "pivot5_twitter",
            "source_metadata": {
                "story_count": len(stories),
                "title_date": title_date,
                "airtable_record_ids": [s.get("recordId") for s in stories],
            },
            "post_guid": f"pivot5-twitter-{now_eastern.strftime('%Y%m%d')}",
            "post_title": f"Pivot 5 Twitter Threads - {title_date}",
            "post_url": "",
            "raw_html": "",
            "status": "completed",
            "started_at": datetime.utcnow().isoformat(),
            "completed_at": datetime.utcnow().isoformat(),
        }

        # Delete existing Twitter posts for today
        existing_job = supabase.table("processing_jobs") \
            .select("id") \
            .eq("post_guid", job_data["post_guid"]) \
            .eq("source_type", "pivot5_twitter") \
            .execute()

        if existing_job.data:
            old_job_id = existing_job.data[0]["id"]
            print(f"⚠️ Found existing Twitter job for today: {old_job_id}")

            supabase.table("social_posts") \
                .delete() \
                .eq("job_id", old_job_id) \
                .execute()

            supabase.table("processing_jobs") \
                .delete() \
                .eq("id", old_job_id) \
                .execute()
            print(f"✓ Deleted old Twitter job and posts")

        # Create fresh processing job
        job_result = supabase.table("processing_jobs").insert(job_data).execute()
        job_id = job_result.data[0]["id"]
        print(f"✓ Created processing job: {job_id}")

        # Step 6: Create social post record with Twitter thread data
        # Each base_slide contains structured data for a 5-tweet thread:
        # - headline (Tweet 1 with image)
        # - b1 (Tweet 2)
        # - b2 (Tweet 3)
        # - b3 (Tweet 4)
        # - question (Tweet 5)
        social_post_data = {
            "job_id": job_id,
            "user_id": user_id,
            "platform": "twitter",
            "base_caption": "",  # Twitter uses thread_content instead
            "base_hashtags": [],
            "base_slides": [
                {
                    "slide_index": post["order"],
                    "image_url": post["media_url"],
                    "type": "twitter_thread",
                    "headline": post["headline"],
                    "b1": post["b1"],  # Bullet 1 - separate tweet
                    "b2": post["b2"],  # Bullet 2 - separate tweet
                    "b3": post["b3"],  # Bullet 3 - separate tweet
                    "question": post["question"],  # Engagement question - separate tweet
                    "scheduled_time": scheduled_times[i] if i < len(scheduled_times) else None
                }
                for i, post in enumerate(twitter_posts)
            ],
            "status": "pending_review",
            "created_at": datetime.utcnow().isoformat(),
        }

        social_post_result = supabase.table("social_posts").insert(social_post_data).execute()
        social_post_id = social_post_result.data[0]["id"]

        print(f"✓ Created social post: {social_post_id}")
        print("\n=== Twitter Generation Complete ===\n")

        return TwitterGenerateResponse(
            success=True,
            social_post_id=social_post_id,
            job_id=job_id,
            message="Twitter threads generated successfully! Ready for review.",
            story_count=len(stories),
            thread_count=len(twitter_posts),
            scheduled_times=scheduled_times
        )

    except ValueError as e:
        print(f"✗ Validation error: {e}")
        raise HTTPException(
            status_code=400,
            detail=f"Airtable validation error: {str(e)}"
        )

    except Exception as e:
        print(f"✗ Twitter generation failed: {e}")
        import traceback
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail=f"Twitter generation failed: {str(e)}"
        )


@router.post("/publish-twitter/{post_id}")
async def publish_twitter_post(
    post_id: str,
    user_id: str = TEST_USER_ID
) -> TwitterPublishResponse:
    """
    Publish generated Twitter threads via Ayrshare.

    This endpoint:
    1. Retrieves the Twitter post from database
    2. Extracts thread content from base_slides
    3. Posts each thread via Ayrshare with staggered scheduling
    4. Updates post status

    Args:
        post_id: The social post ID from generation

    Returns:
        TwitterPublishResponse with scheduled post details

    Raises:
        HTTPException: If post not found or publish fails
    """
    supabase = get_supabase_client()

    # Start execution logging
    logger = ExecutionLogger(user_id)
    log_id = logger.start_execution(
        execution_type="twitter_publish",
        post_id=post_id,
        platforms=["twitter"],
        metadata={"source": "manual"}
    )

    try:
        print(f"\n=== Twitter Publish Started ===")
        print(f"Post ID: {post_id}")

        # Step 1: Get post from database
        post_result = supabase.table("social_posts") \
            .select("*") \
            .eq("id", post_id) \
            .single() \
            .execute()

        if not post_result.data:
            raise HTTPException(
                status_code=404,
                detail=f"Post not found: {post_id}"
            )

        post = post_result.data

        if post.get("platform") != "twitter":
            raise HTTPException(
                status_code=400,
                detail=f"Post is not a Twitter post (platform: {post.get('platform')})"
            )

        slides = post.get("base_slides", [])
        print(f"Found {len(slides)} Twitter story threads to publish")

        if not slides:
            raise HTTPException(
                status_code=400,
                detail="No valid Twitter threads found in post"
            )

        # Step 2: Post each story as a 5-tweet thread via Ayrshare
        # Each thread: headline (with image) -> b1 -> b2 -> b3 -> question
        ayrshare_results = []

        for i, slide in enumerate(slides):
            print(f"\n--- Publishing Story {i+1} as 5-tweet thread ---")

            # Extract structured thread data
            story_data = {
                "order": slide.get("order", i + 1),
                "headline": slide.get("headline", ""),
                "b1": slide.get("b1", ""),
                "b2": slide.get("b2", ""),
                "b3": slide.get("b3", ""),
                "question": slide.get("question", ""),
            }

            # Get the image URL for first tweet
            media_url = slide.get("image_url")

            if not story_data["headline"]:
                print(f"  ✗ Skipping story {i+1}: no headline")
                continue

            print(f"  Headline: {story_data['headline'][:50]}...")
            print(f"  Image URL: {media_url[:60] if media_url else 'None'}...")

            # Post 5-tweet thread for this story
            thread_result = await post_twitter_story_thread(
                story_data=story_data,
                media_url=media_url,
                timeout=120
            )

            ayrshare_results.append(thread_result)

            if thread_result.get("success"):
                print(f"  ✓ Story {i+1} thread posted ({len(thread_result.get('tweets', []))} tweets)")
            else:
                print(f"  ✗ Story {i+1} failed: {thread_result.get('error')}")

        successful_posts = [r for r in ayrshare_results if r.get("success")]
        print(f"\n✓ {len(successful_posts)}/{len(slides)} story threads posted")

        # Step 3: Update post with Ayrshare response
        update_data = {
            "status": "published" if len(successful_posts) == len(slides) else "partially_published",
            "published_at": datetime.utcnow().isoformat(),
            "ayrshare_response": {
                "results": ayrshare_results,
                "successful_count": len(successful_posts),
                "total_count": len(slides)
            },
        }

        supabase.table("social_posts") \
            .update(update_data) \
            .eq("id", post_id) \
            .execute()

        print(f"Post status updated to '{update_data['status']}'")
        print("=== Twitter Publish Complete ===\n")

        # Log successful execution
        logger.complete_execution(
            log_id=log_id,
            result_data={
                "successful_threads": len(successful_posts),
                "total_threads": len(slides),
                "ayrshare_responses": ayrshare_results,
            }
        )

        return TwitterPublishResponse(
            success=True,
            post_id=post_id,
            posts_scheduled=len(successful_posts),
            ayrshare_responses=ayrshare_results
        )

    except HTTPException as e:
        # Log failed execution
        logger.fail_execution(log_id=log_id, error_message=str(e.detail))
        raise

    except Exception as e:
        print(f"Twitter publish failed: {e}")
        import traceback
        traceback.print_exc()

        # Log failed execution
        logger.fail_execution(log_id=log_id, error_message=str(e))

        # Update post with error status
        try:
            supabase.table("social_posts") \
                .update({
                    "status": "publish_failed",
                    "ayrshare_response": {"error": str(e)}
                }) \
                .eq("id", post_id) \
                .execute()
        except Exception:
            pass

        raise HTTPException(
            status_code=500,
            detail=f"Twitter publish failed: {str(e)}"
        )
