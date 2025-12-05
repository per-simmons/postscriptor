"""
Replicate Video Service for Pivot 5 video generation.

Handles:
- Kling 2.5 Turbo Pro image animation
- Video stitching via lucataco/video-merge
- Concurrency control with semaphore
- Retry logic with exponential backoff
"""
import os
import asyncio
import logging
import replicate
from typing import Callable, Optional

from app.config import get_settings

logger = logging.getLogger(__name__)

# Model versions from n8n workflow gOmAnYY2PdaJiI0i
KLING_MODEL = "kwaivgi/kling-v2.5-turbo-pro"
KLING_MODEL_VERSION = "939cd1851c5b112f284681b57ee9b0f36d0f913ba97de5845a7eef92d52837df"

VIDEO_MERGE_MODEL = "lucataco/video-merge"
VIDEO_MERGE_MODEL_VERSION = "14273448a57117b5d424410e2e79700ecde6cc7d60bf522a769b9c7cf989eba7"

# Concurrency control - max 2 concurrent Kling animations
_animation_semaphore = asyncio.Semaphore(2)


def _ensure_replicate_token():
    """Ensure Replicate API token is set in environment."""
    settings = get_settings()
    if settings.replicate_api_key:
        os.environ["REPLICATE_API_TOKEN"] = settings.replicate_api_key


async def animate_image_kling(
    image_url: str,
    label: str = "",
    headline: str = "",
    progress_callback: Optional[Callable[[str], None]] = None,
    max_retries: int = 3
) -> str:
    """
    Animate a static image using Kling 2.5 Turbo Pro via Replicate.

    Uses the EXACT prompt from n8n workflow:
    'Very subtle camera push-in. Keep all text and layout unchanged. No new elements.'

    Args:
        image_url: URL of the PNG image to animate
        label: Optional label for the image (e.g., "Cover", "AI News")
        headline: Optional headline text
        progress_callback: Optional callback for progress updates
        max_retries: Number of retry attempts for transient errors

    Returns:
        URL of the animated video

    Raises:
        Exception: If animation fails after all retries
    """
    _ensure_replicate_token()

    # Build prompt EXACTLY like n8n
    prompt_parts = [
        "Very subtle camera push-in. Keep all text and layout unchanged. No new elements."
    ]
    if label:
        prompt_parts.append(f"Label: {label}")
    if headline:
        prompt_parts.append(f"Headline: {headline}")

    full_prompt = " | ".join(prompt_parts)

    if progress_callback:
        progress_callback(f"Starting Kling animation...")

    last_error = None

    for attempt in range(max_retries):
        try:
            async with _animation_semaphore:
                logger.info(f"Animating image (attempt {attempt + 1}/{max_retries}): {image_url[:50]}...")

                # Run Replicate synchronously in thread pool (API is sync)
                output = await asyncio.to_thread(
                    replicate.run,
                    f"{KLING_MODEL}:{KLING_MODEL_VERSION}",
                    input={
                        "mode": "standard",
                        "duration": 5,
                        "prompt": full_prompt,
                        "start_image": image_url,
                        "negative_prompt": ""
                    }
                )

                video_url = str(output)
                logger.info(f"Animation complete: {video_url[:60]}...")

                if progress_callback:
                    progress_callback(f"Animation complete")

                return video_url

        except Exception as e:
            last_error = e
            error_str = str(e)
            logger.warning(f"Animation attempt {attempt + 1} failed: {error_str}")

            # Check if retryable (5xx errors, timeouts)
            if any(err in error_str.lower() for err in ["500", "502", "503", "504", "timeout", "internal"]):
                if attempt < max_retries - 1:
                    wait_time = (2 ** attempt) * 2  # 2s, 4s, 8s
                    logger.info(f"Retrying in {wait_time}s...")
                    await asyncio.sleep(wait_time)
                    continue

            # Non-retryable error or last attempt
            raise

    raise last_error


async def stitch_videos(
    video_urls: list[str],
    progress_callback: Optional[Callable[[str], None]] = None,
    max_retries: int = 3
) -> str:
    """
    Concatenate multiple videos using Replicate lucataco/video-merge model.

    Args:
        video_urls: List of video URLs to concatenate in order
        progress_callback: Optional callback for progress updates
        max_retries: Number of retry attempts

    Returns:
        URL of the stitched video

    Raises:
        Exception: If stitching fails after all retries
    """
    _ensure_replicate_token()

    if progress_callback:
        progress_callback(f"Stitching {len(video_urls)} video clips...")

    logger.info(f"Stitching {len(video_urls)} videos...")

    last_error = None

    for attempt in range(max_retries):
        try:
            output = await asyncio.to_thread(
                replicate.run,
                f"{VIDEO_MERGE_MODEL}:{VIDEO_MERGE_MODEL_VERSION}",
                input={
                    "video_files": video_urls,
                    "keep_audio": False  # Kling videos have no audio tracks
                }
            )

            stitched_url = str(output)
            logger.info(f"Stitched video: {stitched_url[:60]}...")

            if progress_callback:
                progress_callback("Video stitching complete")

            return stitched_url

        except Exception as e:
            last_error = e
            error_str = str(e)
            logger.warning(f"Stitch attempt {attempt + 1} failed: {error_str}")

            if any(err in error_str.lower() for err in ["500", "502", "503", "504", "timeout", "internal"]):
                if attempt < max_retries - 1:
                    wait_time = (2 ** attempt) * 2
                    logger.info(f"Retrying in {wait_time}s...")
                    await asyncio.sleep(wait_time)
                    continue

            raise

    raise last_error


async def animate_images_batch(
    images: list[dict],
    progress_callback: Optional[Callable[[str, int, int], None]] = None
) -> list[dict]:
    """
    Animate multiple images with progress tracking.

    Args:
        images: List of dicts with 'url', 'label', 'headline' keys
        progress_callback: Callback(message, current, total) for progress

    Returns:
        List of dicts with 'url', 'video_url', 'success', 'error' keys
    """
    results = []
    total = len(images)

    for i, img in enumerate(images):
        if progress_callback:
            progress_callback(f"Animating image {i + 1}/{total}", i, total)

        try:
            video_url = await animate_image_kling(
                image_url=img.get("url"),
                label=img.get("label", ""),
                headline=img.get("headline", "")
            )
            results.append({
                "url": img.get("url"),
                "video_url": video_url,
                "success": True,
                "error": None
            })
        except Exception as e:
            logger.error(f"Failed to animate image {i + 1}: {e}")
            results.append({
                "url": img.get("url"),
                "video_url": None,
                "success": False,
                "error": str(e)
            })

    return results
