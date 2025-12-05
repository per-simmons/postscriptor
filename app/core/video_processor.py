"""
Video Pipeline Processor for Pivot 5 TikTok/Reels generation.

Replicates n8n workflow gOmAnYY2PdaJiI0i:
1. Fetch stories from Airtable
2. Fetch subject line from Airtable daily table
3. Generate cover SVG via render_social_subject edge function
4. Process stories (Gemini resize to 9:16 + SVG overlay)
5. Animate images via Kling 2.5 Turbo Pro
6. Stitch videos via lucataco/video-merge
7. Add background music via Cloudinary

All credentials loaded from environment variables via app/config.py
"""
import asyncio
import base64
import io
import logging
import httpx
from datetime import datetime
from zoneinfo import ZoneInfo
from PIL import Image
from typing import Callable, Optional
from dataclasses import dataclass, field

from google import genai
from google.genai import types as genai_types

from app.config import get_settings
from app.core.extractor_pivot5 import fetch_airtable_stories
from app.services.replicate_video import animate_image_kling, stitch_videos

logger = logging.getLogger(__name__)

# Static assets from n8n workflow
OUTRO_VIDEO_URL = "https://res.cloudinary.com/dzocuy47k/video/upload/v1763673939/pivot-5-social-video-end-frame_sthugo.mp4"

# Cloudinary presets (from n8n workflow)
CLOUDINARY_SVG_UPLOAD_PRESET = "svg_2_png"
CLOUDINARY_VIDEO_UPLOAD_PRESET = "social_video_music"
CLOUDINARY_MUSIC_PUBLIC_ID = "pivot-5-background-music-1_fmx3a1"

# Video dimensions (9:16 vertical for TikTok/Reels)
VIDEO_DIMENSIONS = {"ratio": "9:16", "width": 1080, "height": 1920}


@dataclass
class VideoProgress:
    """Tracks video generation progress."""
    current_step: str = ""
    progress_percent: int = 0
    stories_count: int = 0
    clips_animated: int = 0
    error_message: Optional[str] = None


@dataclass
class VideoResult:
    """Result of video generation."""
    success: bool
    video_url: Optional[str] = None
    subject_line: str = ""
    title_date: str = ""
    stories_count: int = 0
    clips_animated: int = 0
    duration_seconds: float = 0.0
    error: Optional[str] = None
    metadata: dict = field(default_factory=dict)


async def fetch_subject_line() -> str:
    """
    Fetch the most recent subject from Airtable "daily" table.

    Gets most recent record sorted by Modified desc (no date filter to avoid
    timezone mismatches between Airtable TODAY() in UTC and local timezone).
    """
    settings = get_settings()

    url = (
        f"https://api.airtable.com/v0/{settings.airtable_base_id}/daily"
        f"?maxRecords=1"
        f"&sort[0][field]=Modified&sort[0][direction]=desc"
        f"&fields[]=subject"
    )

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(
            url,
            headers={"Authorization": f"Bearer {settings.airtable_api_key}"}
        )
        response.raise_for_status()
        data = response.json()

    records = data.get("records", [])
    if records:
        subject = records[0].get("fields", {}).get("subject", "")
        logger.info(f"Subject line: {subject[:50]}...")
        return subject

    logger.warning("No subject found in daily table")
    return ""


async def generate_cover_svg(subject_line: str, title_date: str) -> str:
    """
    Generate cover/title card SVG via render_social_subject edge function.

    EXACT payload from n8n "Generate SVG Supabase - Threads Title Card" node.
    """
    settings = get_settings()

    payload = {
        "variant": "threads_title_card_subject",
        "ratio": "9:16",
        "subject_line": subject_line,
        "titleDate": title_date,
        "postId": "video-cover",
        "footer": ""
    }

    render_url = f"{settings.supabase_pivot_studio_url}/functions/v1/render_social_subject"

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            render_url,
            headers={
                "Authorization": f"Bearer {settings.supabase_pivot_studio_anon_key}",
                "Content-Type": "application/json"
            },
            json=payload
        )
        response.raise_for_status()

        result = response.json()
        svg_data = result.get("svg", response.text)
        logger.info(f"Cover SVG generated: {len(svg_data)} chars")
        return svg_data


async def convert_svg_to_png(svg_data: str) -> str:
    """Upload SVG to Cloudinary and convert to PNG using svg_2_png preset."""
    settings = get_settings()

    svg_b64 = base64.b64encode(svg_data.encode('utf-8')).decode('ascii')
    data_uri = f"data:image/svg+xml;base64,{svg_b64}"

    upload_url = f"https://api.cloudinary.com/v1_1/{settings.cloudinary_cloud_name}/image/upload"

    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(
            upload_url,
            headers={
                "Accept": "application/json,text/html,application/xhtml+xml,application/xml,text/*;q=0.9,image/*;q=0.8,*/*;q=0.7"
            },
            files={
                "file": (None, data_uri),
                "upload_preset": (None, CLOUDINARY_SVG_UPLOAD_PRESET)
            }
        )
        response.raise_for_status()
        result = response.json()

    png_url = result["secure_url"]
    logger.info(f"SVG converted to PNG: {png_url[:60]}...")
    return png_url


async def resize_image_for_video(image_url: str) -> bytes:
    """
    Resize source image to 9:16 vertical format using Gemini 3 Pro Image.
    Includes retry logic for transient 500 errors.
    """
    settings = get_settings()
    dims = VIDEO_DIMENSIONS

    # Download original image
    async with httpx.AsyncClient(timeout=30.0) as client:
        img_response = await client.get(image_url, follow_redirects=True)
        img_response.raise_for_status()
        image_data = img_response.content

    # Prepare image for Gemini
    source_image = Image.open(io.BytesIO(image_data))

    # Convert to PNG for Gemini
    png_buffer = io.BytesIO()
    if source_image.mode != 'RGB':
        source_image = source_image.convert('RGB')
    source_image.save(png_buffer, format='PNG')
    png_buffer.seek(0)

    # Initialize Gemini client
    client = genai.Client(api_key=settings.gemini_api_key)

    # Prepare image for Gemini API
    image_part = genai_types.Part.from_bytes(
        data=png_buffer.getvalue(),
        mime_type="image/png"
    )

    prompt = f"""Transform this image to exactly {dims['width']}x{dims['height']} pixels (9:16 vertical format).

Requirements:
- Output MUST be exactly {dims['width']}x{dims['height']} pixels
- Extend/fill the background naturally to fit the vertical format
- Keep the main subject centered and fully visible
- Maintain image quality and style
- Do not crop the main content"""

    # Retry logic: 3 attempts with exponential backoff
    max_retries = 3
    last_error = None

    for attempt in range(max_retries):
        try:
            response = await asyncio.to_thread(
                client.models.generate_content,
                model="gemini-3-pro-image-preview",
                contents=[prompt, image_part],
                config=genai_types.GenerateContentConfig(
                    response_modalities=["TEXT", "IMAGE"]
                )
            )

            # Extract generated image
            generated_image = None
            for part in response.candidates[0].content.parts:
                if part.inline_data is not None:
                    generated_image = part.inline_data.data
                    break

            if not generated_image:
                raise ValueError("Gemini response missing image data")

            # Load and ensure exact dimensions
            pil_image = Image.open(io.BytesIO(generated_image))
            if pil_image.size != (dims["width"], dims["height"]):
                pil_image = pil_image.resize(
                    (dims["width"], dims["height"]),
                    Image.Resampling.LANCZOS
                )

            # Convert to PNG bytes
            output = io.BytesIO()
            pil_image.save(output, format='PNG', optimize=True)
            return output.getvalue()

        except Exception as e:
            last_error = e
            error_str = str(e)

            if "500" in error_str or "INTERNAL" in error_str:
                if attempt < max_retries - 1:
                    wait_time = (2 ** attempt) * 2
                    logger.warning(f"Gemini 500 error on attempt {attempt + 1}, retrying in {wait_time}s...")
                    await asyncio.sleep(wait_time)
                    continue

            raise

    raise last_error


async def upload_image_to_cloudinary(image_bytes: bytes) -> str:
    """Upload image bytes to Cloudinary using unsigned upload."""
    settings = get_settings()

    image_b64 = base64.b64encode(image_bytes).decode()
    data_uri = f"data:image/png;base64,{image_b64}"

    upload_url = f"https://api.cloudinary.com/v1_1/{settings.cloudinary_cloud_name}/image/upload"

    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            upload_url,
            headers={
                "Accept": "application/json,text/html,application/xhtml+xml,application/xml,text/*;q=0.9,image/*;q=0.8,*/*;q=0.7"
            },
            files={
                "file": (None, data_uri),
                "upload_preset": (None, CLOUDINARY_SVG_UPLOAD_PRESET)
            }
        )
        response.raise_for_status()
        result = response.json()

    return result["secure_url"]


async def generate_story_overlay_svg(
    headline: str,
    label: str,
    image_url: str,
    record_id: str = ""
) -> str:
    """
    Generate story SVG with headline/label overlay via render_social edge function.
    """
    settings = get_settings()

    payload = {
        "ratio": "9:16",
        "imageUrl": image_url,
        "category": label,
        "headline": headline,
        "postId": record_id,
        "footer": ""
    }

    render_url = f"{settings.supabase_pivot_studio_url}/functions/v1/{settings.supabase_edge_function_name}"

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            render_url,
            headers={
                "Authorization": f"Bearer {settings.supabase_pivot_studio_anon_key}",
                "Content-Type": "application/json"
            },
            json=payload
        )
        response.raise_for_status()

        result = response.json()
        svg_data = result.get("svg", response.text)
        return svg_data


async def add_music_overlay(video_url: str) -> str:
    """Add background music to video using Cloudinary transformation."""
    settings = get_settings()

    upload_url = f"https://api.cloudinary.com/v1_1/{settings.cloudinary_cloud_name}/video/upload"

    async with httpx.AsyncClient(timeout=300.0) as client:
        # First upload the stitched video
        response = await client.post(
            upload_url,
            data={
                "file": video_url,
                "upload_preset": CLOUDINARY_VIDEO_UPLOAD_PRESET
            }
        )
        response.raise_for_status()
        result = response.json()

    video_public_id = result["public_id"]

    # Generate URL with music overlay
    music_url = f"https://res.cloudinary.com/{settings.cloudinary_cloud_name}/video/upload/l_video:{CLOUDINARY_MUSIC_PUBLIC_ID}/{video_public_id}.mp4"

    # Re-upload for static URL
    async with httpx.AsyncClient(timeout=300.0) as client:
        response = await client.post(
            upload_url,
            data={
                "file": music_url,
                "upload_preset": CLOUDINARY_VIDEO_UPLOAD_PRESET
            }
        )
        response.raise_for_status()
        final_result = response.json()

    final_url = final_result["secure_url"]
    logger.info(f"Final video with music: {final_url}")
    return final_url


async def generate_video(
    progress_callback: Optional[Callable[[VideoProgress], None]] = None
) -> VideoResult:
    """
    Run the full video generation pipeline.

    Pipeline steps:
    1. Fetch stories from Airtable
    2. Fetch subject line from daily table
    3. Generate cover card (SVG -> PNG)
    4. Process stories (resize + overlay)
    5. Animate all images via Kling
    6. Stitch videos together
    7. Add background music

    Args:
        progress_callback: Optional callback for progress updates

    Returns:
        VideoResult with video_url or error details
    """
    eastern = ZoneInfo("America/New_York")
    now = datetime.now(eastern)

    progress = VideoProgress()

    def update_progress(step: str, percent: int):
        progress.current_step = step
        progress.progress_percent = percent
        if progress_callback:
            progress_callback(progress)
        logger.info(f"[{percent}%] {step}")

    try:
        # Step 1: Fetch stories from Airtable
        update_progress("Fetching stories from Airtable", 5)

        airtable_data = fetch_airtable_stories(limit=5)
        stories = airtable_data["stories"]

        if not stories:
            raise ValueError("No stories found in Airtable")

        progress.stories_count = len(stories)
        logger.info(f"Fetched {len(stories)} stories")

        # Step 2: Fetch subject line
        update_progress("Fetching subject line", 10)
        subject_line = await fetch_subject_line()
        title_date = now.strftime("%B %d, %Y")

        # Step 3: Generate cover card
        update_progress("Generating cover card", 15)
        cover_svg = await generate_cover_svg(subject_line, title_date)
        cover_png_url = await convert_svg_to_png(cover_svg)

        # Step 4: Process stories (resize + overlay)
        update_progress("Processing story images", 20)
        story_images = []

        for i, story in enumerate(stories):
            update_progress(f"Processing story {i+1}/{len(stories)}", 20 + (i * 8))

            source_image_url = story.get("image_raw_url")
            if not source_image_url:
                logger.warning(f"Story {i+1} has no image, skipping")
                continue

            try:
                # Resize to 9:16
                resized_bytes = await resize_image_for_video(source_image_url)
                resized_url = await upload_image_to_cloudinary(resized_bytes)

                # Get fields
                headline = story.get("headline", "Breaking News")
                label = story.get("label", story.get("source", "AI News"))
                record_id = story.get("recordId", story.get("id", ""))

                # Generate overlay SVG
                story_svg = await generate_story_overlay_svg(
                    headline, label, resized_url, record_id
                )
                story_png_url = await convert_svg_to_png(story_svg)

                story_images.append({
                    "headline": headline,
                    "label": label,
                    "png_url": story_png_url,
                    "story_index": i + 1
                })

            except Exception as e:
                logger.error(f"Failed to process story {i+1}: {e}")
                # Continue with other stories

        if not story_images:
            raise ValueError("No story images could be processed")

        # Step 5: Animate images via Kling
        update_progress("Animating images via Kling", 60)
        animated_videos = []

        # Animate cover
        try:
            cover_video = await animate_image_kling(
                cover_png_url,
                label="Cover",
                headline="Daily Brief"
            )
            animated_videos.append(("cover", cover_video))
            progress.clips_animated += 1
        except Exception as e:
            logger.error(f"Failed to animate cover: {e}")

        # Animate stories
        for img_data in story_images:
            update_progress(
                f"Animating story {img_data['story_index']}/{len(story_images)}",
                65 + (progress.clips_animated * 3)
            )

            try:
                story_video = await animate_image_kling(
                    img_data["png_url"],
                    label=img_data.get("label", ""),
                    headline=img_data["headline"]
                )
                animated_videos.append((f"story_{img_data['story_index']}", story_video))
                progress.clips_animated += 1
            except Exception as e:
                logger.error(f"Failed to animate story {img_data['story_index']}: {e}")

        if not animated_videos:
            raise ValueError("No clips could be animated")

        # Step 6: Stitch videos together
        update_progress("Stitching videos together", 85)

        video_urls = [v[1] for v in animated_videos]
        video_urls.append(OUTRO_VIDEO_URL)  # Add outro

        stitched_url = await stitch_videos(video_urls)

        # Step 7: Add background music
        update_progress("Adding background music", 95)
        final_url = await add_music_overlay(stitched_url)

        update_progress("Complete", 100)

        # Calculate approximate duration (5s per clip)
        duration = len(video_urls) * 5.0

        return VideoResult(
            success=True,
            video_url=final_url,
            subject_line=subject_line,
            title_date=title_date,
            stories_count=progress.stories_count,
            clips_animated=progress.clips_animated,
            duration_seconds=duration,
            metadata={
                "animated_clips": [v[0] for v in animated_videos],
                "generated_at": now.isoformat(),
            }
        )

    except Exception as e:
        logger.error(f"Video generation failed: {e}")
        progress.error_message = str(e)
        if progress_callback:
            progress_callback(progress)

        return VideoResult(
            success=False,
            error=str(e),
            stories_count=progress.stories_count,
            clips_animated=progress.clips_animated,
        )
