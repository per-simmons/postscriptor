"""
Pivot 5 Image Processing Pipeline.

⚠️ CRITICAL: Uses Queue + Worker Pool pattern for controlled concurrency.

Processes 6 carousel images (1 title slide + 5 story slides):
1. OpenAI resize to Instagram 4:5 ratio (1080x1350)
2. Supabase Edge Function SVG overlay with text
3. Cloudinary SVG-to-PNG conversion
4. Returns media URLs for Ayrshare posting

Architecture:
- 2-3 concurrent workers (NOT all 6 at once)
- Per-service semaphores for rate limit control
- Independent failure handling (4/6 success threshold)
- Expected time: 60-90 seconds for 6 images

Matches n8n workflow "Pivot-5-Social-Post-Automation-CAROUSEL-IG_FB" exactly.
"""
import asyncio
import httpx
from datetime import datetime
from typing import Optional, Callable, TypeVar, Any
from dataclasses import dataclass

from app.config import get_settings
from app.services.gemini_image import resize_image_for_platform
from app.services.supabase_edge import generate_svg_overlay

# Type variable for retry_with_backoff
T = TypeVar('T')

# Per-service semaphores for concurrency control
OPENAI_SEM = asyncio.Semaphore(2)      # Max 2 concurrent OpenAI calls
SUPABASE_SEM = asyncio.Semaphore(2)    # Max 2 concurrent Supabase calls
CLOUDINARY_SEM = asyncio.Semaphore(3)  # Max 3 concurrent Cloudinary uploads

# Platform-specific dimensions for carousel images
PLATFORM_DIMENSIONS = {
    "instagram": {"ratio": "4:5", "width": 1080, "height": 1350},
    "facebook": {"ratio": "4:5", "width": 1080, "height": 1350},
    "linkedin": {"ratio": "1.91:1", "width": 1200, "height": 627},
}


@dataclass
class ImageResult:
    """Track result for each image independently."""
    slide_index: int
    status: str  # "success" | "failed"
    url: str | None = None
    error: str | None = None
    type: str = "story"  # "title" | "story"


async def retry_with_backoff(
    func: Callable[[], Any],
    max_retries: int = 3,
    initial_delay: float = 1.0,
    max_delay: float = 30.0,
    backoff_factor: float = 2.0,
    service_name: str = "API"
) -> T:
    """
    Retry async function with exponential backoff for rate limit errors.

    Handles HTTP 429 (rate limit) and 503 (server error) with exponential backoff.
    Respects Retry-After headers when present.

    Args:
        func: Async function to retry (no parameters)
        max_retries: Maximum retry attempts (default: 3)
        initial_delay: Initial delay in seconds (default: 1.0)
        max_delay: Maximum delay between retries (default: 30.0)
        backoff_factor: Multiplier for exponential backoff (default: 2.0)
        service_name: Service name for logging (default: "API")

    Returns:
        Result from successful function call

    Raises:
        Exception: Re-raises the last exception if all retries exhausted
    """
    delay = initial_delay
    last_exception = None

    for attempt in range(max_retries + 1):
        try:
            return await func()

        except httpx.HTTPStatusError as e:
            last_exception = e

            # Only retry on 429 (rate limit) and 503 (service unavailable)
            if e.response.status_code not in [429, 503]:
                raise

            # Don't retry after last attempt
            if attempt >= max_retries:
                print(f"   ✗ {service_name} failed after {max_retries} retries: {e.response.status_code}")
                raise

            # Check for Retry-After header
            retry_after = e.response.headers.get("Retry-After")
            if retry_after:
                try:
                    wait_time = float(retry_after)
                except ValueError:
                    wait_time = delay
            else:
                wait_time = min(delay, max_delay)

            print(f"   ⏳ {service_name} {e.response.status_code} - retry {attempt + 1}/{max_retries} in {wait_time:.1f}s...")
            await asyncio.sleep(wait_time)

            # Exponential backoff for next attempt
            delay = min(delay * backoff_factor, max_delay)

        except Exception as e:
            # Don't retry on other exceptions (connection errors, timeouts, etc.)
            print(f"   ✗ {service_name} error (not retrying): {type(e).__name__}: {e}")
            raise

    # Should never reach here, but raise last exception if we do
    if last_exception:
        raise last_exception
    raise RuntimeError(f"{service_name} retry logic failed unexpectedly")


async def process_pivot5_carousel(
    stories: list[dict],
    title_date: str,
    platform: str = "instagram"
) -> list[ImageResult]:
    """
    Process 6 carousel images using Queue + Worker Pool pattern.

    ⚠️ CRITICAL: Uses controlled concurrency (2-3 workers), NOT unbounded gather.

    Pipeline for each image (sequential within image):
    1. Download from Airtable image URL
    2. Gemini resize → platform-specific dimensions
    3. Supabase Edge Function → SVG with text overlay
    4. Cloudinary upload → Convert SVG to PNG
    5. Return final Cloudinary URL

    Expected processing time: 60-90 seconds for 6 images

    Platform dimensions:
    - Instagram/Facebook: 1080x1350 (4:5 ratio)
    - LinkedIn: 1200x627 (1.91:1 ratio)
    - Twitter: 1200x675 (16:9 ratio)

    Args:
        stories: List of 5 story dicts with image_raw_url, headline, label
        title_date: Formatted date string (e.g., "November 28, 2025")
        platform: Target platform for dimension sizing (default: "instagram")

    Returns:
        List of 6 ImageResult objects (allows partial success)

    Raises:
        ValueError: If not exactly 5 stories provided
        ValueError: If fewer than 4/6 images succeed
    """
    if len(stories) != 5:
        raise ValueError(f"Expected exactly 5 stories, got {len(stories)}")

    # Get platform dimensions
    dims = PLATFORM_DIMENSIONS.get(platform, PLATFORM_DIMENSIONS["instagram"])
    print(f"\n🖼️  Starting Pivot 5 carousel for {platform} ({dims['width']}x{dims['height']})...")

    # Create job queue
    queue = asyncio.Queue()
    results: list[ImageResult] = []
    results_lock = asyncio.Lock()

    # Add jobs to queue: 1 title + 5 stories (pass platform to each job)
    await queue.put(("title", title_date, 0, platform))
    for i, story in enumerate(stories):
        await queue.put(("story", story, i + 1, platform))

    # Worker function
    async def worker(worker_id: int):
        while True:
            try:
                job_type, data, slide_index, job_platform = await asyncio.wait_for(
                    queue.get(), timeout=1.0
                )
            except asyncio.TimeoutError:
                break  # No more jobs

            print(f"   [Worker {worker_id}] Starting slide {slide_index}")

            try:
                if job_type == "title":
                    result = await process_title_slide(data, slide_index, job_platform)
                else:
                    result = await process_story_slide(data, slide_index, job_platform)

                async with results_lock:
                    results.append(result)

                print(f"   [Worker {worker_id}] ✓ Slide {slide_index} completed")

            except Exception as e:
                print(f"   [Worker {worker_id}] ✗ Slide {slide_index} failed: {e}")
                async with results_lock:
                    results.append(ImageResult(
                        slide_index=slide_index,
                        status="failed",
                        error=str(e),
                        type=job_type
                    ))

            finally:
                queue.task_done()

    # Start 2-3 concurrent workers
    NUM_WORKERS = 3
    workers = [asyncio.create_task(worker(i)) for i in range(NUM_WORKERS)]

    # Wait for all jobs to complete
    await queue.join()

    # Cancel workers (they'll exit gracefully on timeout)
    for w in workers:
        w.cancel()
    await asyncio.gather(*workers, return_exceptions=True)

    # Verify minimum success threshold - MUST BE ALL 6 IMAGES
    successful = [r for r in results if r.status == "success"]
    if len(successful) < 6:  # MUST have all 6 images (title + 5 stories)
        raise ValueError(
            f"Carousel generation failed: Only {len(successful)}/6 images succeeded. "
            f"ALL 6 images are required for posting."
        )

    print(f"✓ Carousel complete: {len(successful)}/6 images succeeded\n")
    return sorted(results, key=lambda r: r.slide_index)


async def process_title_slide(title_date: str, slide_index: int = 0, platform: str = "instagram") -> ImageResult:
    """
    Process title slide with semaphore-controlled API calls and retry logic.

    Pipeline: Supabase Edge SVG (with platform-specific variant) → Cloudinary upload

    Args:
        title_date: Formatted date string (e.g., "November 28, 2025")
        slide_index: Slide position (default 0)
        platform: Target platform for dimensions (default: "instagram")

    Returns:
        ImageResult with final URL
    """
    # Get platform-specific dimensions
    dims = PLATFORM_DIMENSIONS.get(platform, PLATFORM_DIMENSIONS["instagram"])
    variant = f"{platform}_title_card"

    try:
        # Step 1: Supabase Edge Function SVG overlay for TITLE CARD (with semaphore + retry)
        # Uses platform-specific variant and dimensions
        async with SUPABASE_SEM:
            svg_content = await retry_with_backoff(
                lambda: generate_svg_overlay(
                    image_url="",  # Title card has no background image
                    headline="Today's Top 5 AI Stories",  # Title card headline
                    category="",  # Empty category for title card
                    footer="",  # Empty footer for title card
                    ratio=dims["ratio"],  # Platform-specific ratio
                    post_id=f"title-{datetime.now().strftime('%Y%m%d')}",
                    variant=variant,  # ← Platform-specific variant (e.g., "linkedin_title_card")
                    title_date=title_date  # ← Formatted date (e.g., "November 28, 2025")
                ),
                service_name="Supabase Edge"
            )

        # Step 2: Cloudinary SVG-to-PNG conversion (with semaphore + retry)
        async with CLOUDINARY_SEM:
            final_url = await retry_with_backoff(
                lambda: upload_svg_to_cloudinary(
                    svg_content,
                    filename=f"pivot5-title-{datetime.now().strftime('%Y%m%d')}.svg"
                ),
                service_name="Cloudinary"
            )

        return ImageResult(
            slide_index=slide_index,
            status="success",
            url=final_url,
            type="title"
        )

    except Exception as e:
        # Will be caught by worker and added to results
        raise


async def process_story_slide(story: dict, slide_index: int, platform: str = "instagram") -> ImageResult:
    """
    Process story slide with semaphore-controlled API calls and retry logic.

    Pipeline: Gemini resize → Upload temp → Supabase Edge SVG → Cloudinary upload

    Args:
        story: Story dict with image_raw_url, headline, label
        slide_index: Slide position (1-5)
        platform: Target platform for dimensions (default: "instagram")

    Returns:
        ImageResult with final URL
    """
    # Get platform-specific dimensions
    dims = PLATFORM_DIMENSIONS.get(platform, PLATFORM_DIMENSIONS["instagram"])

    try:
        image_raw_url = story.get("image_raw_url")
        headline = story.get("headline", "")
        label = story.get("label", "AI NEWS")

        if not image_raw_url:
            raise ValueError(f"Story {slide_index} missing image_raw_url")

        # Step 1: Gemini resize to platform-specific dimensions (with semaphore + retry)
        async with OPENAI_SEM:
            resized_png_bytes = await retry_with_backoff(
                lambda: resize_image_for_platform(image_raw_url, platform),
                service_name="Gemini"
            )

        # Step 2: Upload temp PNG for Supabase Edge to use (with semaphore + retry)
        async with CLOUDINARY_SEM:
            temp_image_url = await retry_with_backoff(
                lambda: upload_temp_image_to_cloudinary(
                    resized_png_bytes,
                    filename=f"pivot5-temp-{story.get('recordId', slide_index)}.png"
                ),
                service_name="Cloudinary"
            )

        # Step 3: Supabase Edge Function SVG overlay (with semaphore + retry)
        async with SUPABASE_SEM:
            svg_content = await retry_with_backoff(
                lambda: generate_svg_overlay(
                    image_url=temp_image_url,
                    headline=headline,
                    category=label.upper(),
                    footer="",
                    ratio=dims["ratio"],  # Platform-specific ratio
                    post_id=story.get("recordId", f"story-{slide_index}")
                ),
                service_name="Supabase Edge"
            )

        # Step 4: Cloudinary SVG-to-PNG final conversion (with semaphore + retry)
        async with CLOUDINARY_SEM:
            final_url = await retry_with_backoff(
                lambda: upload_svg_to_cloudinary(
                    svg_content,
                    filename=f"pivot5-story-{story.get('recordId', slide_index)}.svg"
                ),
                service_name="Cloudinary"
            )

        return ImageResult(
            slide_index=slide_index,
            status="success",
            url=final_url,
            type="story"
        )

    except Exception as e:
        # Will be caught by worker and added to results
        raise


async def upload_temp_image_to_cloudinary(image_bytes: bytes, filename: str) -> str:
    """
    Upload PNG image to Cloudinary using unsigned upload preset.

    Uses your client's unsigned upload (no API key needed).

    Args:
        image_bytes: PNG image bytes
        filename: Filename for Cloudinary

    Returns:
        Cloudinary secure_url
    """
    settings = get_settings()

    if not settings.cloudinary_cloud_name or not settings.cloudinary_upload_preset:
        raise ValueError("Cloudinary not configured (missing CLOUDINARY_CLOUD_NAME or CLOUDINARY_UPLOAD_PRESET)")

    # Build Cloudinary upload URL
    upload_url = f"https://api.cloudinary.com/v1_1/{settings.cloudinary_cloud_name}/image/upload"

    # Unsigned upload with preset
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            upload_url,
            files={
                "file": (filename, image_bytes, "image/png")
            },
            data={
                "upload_preset": settings.cloudinary_upload_preset,
                "folder": "pivot5/temp",
            }
        )
        response.raise_for_status()

    result = response.json()
    secure_url = result.get("secure_url")

    if not secure_url:
        raise ValueError(f"Cloudinary upload failed: {result}")

    return secure_url


async def upload_svg_to_cloudinary(svg_content: str, filename: str) -> str:
    """
    Upload SVG to Cloudinary using unsigned upload and convert to PNG.

    Uses the svg_2_png preset which automatically converts SVG → PNG.

    Args:
        svg_content: SVG content as string
        filename: Filename for Cloudinary

    Returns:
        Cloudinary secure_url for PNG version
    """
    settings = get_settings()

    if not settings.cloudinary_cloud_name or not settings.cloudinary_upload_preset:
        raise ValueError("Cloudinary not configured (missing CLOUDINARY_CLOUD_NAME or CLOUDINARY_UPLOAD_PRESET)")

    # Build Cloudinary upload URL
    upload_url = f"https://api.cloudinary.com/v1_1/{settings.cloudinary_cloud_name}/image/upload"

    # Convert SVG string to bytes
    svg_bytes = svg_content.encode('utf-8')

    # Unsigned upload with preset (svg_2_png preset handles SVG → PNG conversion)
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            upload_url,
            files={
                "file": (filename, svg_bytes, "image/svg+xml")
            },
            data={
                "upload_preset": settings.cloudinary_upload_preset,  # svg_2_png
                "folder": "pivot5/final",
            }
        )
        response.raise_for_status()

    result = response.json()
    secure_url = result.get("secure_url")

    if not secure_url:
        raise ValueError(f"Cloudinary SVG upload failed: {result}")

    # Cloudinary returns PNG URL automatically via the svg_2_png preset
    return secure_url
