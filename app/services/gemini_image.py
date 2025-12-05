"""
Gemini Image API service for Pivot 5 image resizing.

Uses Gemini 3 Pro Image with native aspect ratio support to resize images
to platform-specific dimensions.
"""
import httpx
import io
import asyncio
from PIL import Image
from google import genai
from google.genai import types
from app.config import get_settings


# Platform-specific dimensions for image resizing
PLATFORM_DIMENSIONS = {
    "instagram": {"ratio": "4:5", "width": 1080, "height": 1350},
    "facebook": {"ratio": "4:5", "width": 1080, "height": 1350},
    "linkedin": {"ratio": "1.91:1", "width": 1200, "height": 627},
}


async def resize_image_for_platform(image_url: str, platform: str = "instagram") -> bytes:
    """
    Resize image to platform-specific dimensions using Gemini 3 Pro Image.

    Platform dimensions:
    - Instagram/Facebook: 1080x1350 (4:5 ratio)
    - LinkedIn: 1200x627 (1.91:1 ratio)
    - Twitter: 1200x675 (16:9 ratio)

    Args:
        image_url: URL of the source image to resize
        platform: Target platform (default: "instagram")

    Returns:
        PNG image bytes at platform-specific dimensions

    Raises:
        httpx.HTTPError: If image download fails
        ValueError: If response format is unexpected
    """
    dims = PLATFORM_DIMENSIONS.get(platform, PLATFORM_DIMENSIONS["instagram"])
    settings = get_settings()

    # Step 1: Download original image
    async with httpx.AsyncClient(timeout=30.0) as client:
        img_response = await client.get(image_url, follow_redirects=True)
        img_response.raise_for_status()
        image_data = img_response.content

    # Step 2: Call Gemini Image Generation API
    client = genai.Client(api_key=settings.gemini_api_key)

    # Load image for reference
    source_image = Image.open(io.BytesIO(image_data))

    # Gemini SDK is synchronous, wrap in asyncio.to_thread
    response = await asyncio.to_thread(
        client.models.generate_content,
        model="gemini-3-pro-image-preview",
        contents=[
            f"Recreate this image exactly as shown in {dims['ratio']} aspect ratio, "
            "preserving all details, colors, composition, and subject matter. "
            "Do not add overlays, text, or modifications; only resize to the target ratio.",
            source_image,
        ],
        config=types.GenerateContentConfig(
            response_modalities=['IMAGE'],
            image_config=types.ImageConfig(
                aspect_ratio=dims["ratio"],
                image_size="4K"
            ),
        )
    )

    # Extract generated image
    gemini_image = None
    for part in response.parts:
        if part.inline_data:
            gemini_image = part.as_image()
            break

    if not gemini_image:
        raise ValueError("Gemini response missing image data")

    # Step 3: Convert Gemini Image to PIL Image, then downsample to exact platform size
    pil_image = Image.open(io.BytesIO(gemini_image.image_bytes))
    pil_image = pil_image.resize((dims["width"], dims["height"]), Image.Resampling.LANCZOS)

    # Convert to PNG bytes
    output = io.BytesIO()
    pil_image.save(output, format='PNG', optimize=True)
    png_bytes = output.getvalue()

    return png_bytes


async def resize_image_for_instagram(image_url: str) -> bytes:
    """
    Resize image to Instagram feed dimensions (1080x1350) using Gemini 3 Pro Image.

    ⚠️ CRITICAL: Drop-in replacement for OpenAI implementation
    - Model: gemini-3-pro-image-preview
    - Aspect Ratio: 4:5 (native Instagram ratio)
    - Size: 4K then downsample to 1080x1350
    - Prompt: "Recreate this image exactly in 4:5 aspect ratio, preserving all details"

    Args:
        image_url: URL of the source image to resize

    Returns:
        PNG image bytes at 1080x1350 dimensions

    Raises:
        httpx.HTTPError: If image download fails
        ValueError: If response format is unexpected
    """
    settings = get_settings()

    # Step 1: Download original image
    async with httpx.AsyncClient(timeout=30.0) as client:
        img_response = await client.get(image_url, follow_redirects=True)
        img_response.raise_for_status()
        image_data = img_response.content

    # Step 2: Call Gemini Image Generation API
    # Initialize Gemini client
    client = genai.Client(api_key=settings.gemini_api_key)

    # Load image for reference
    source_image = Image.open(io.BytesIO(image_data))

    # Gemini SDK is synchronous, wrap in asyncio.to_thread
    response = await asyncio.to_thread(
        client.models.generate_content,
        model="gemini-3-pro-image-preview",
        contents=[
            "Recreate this image exactly as shown in 4:5 aspect ratio, "
            "preserving all details, colors, composition, and subject matter. "
            "Do not add overlays, text, or modifications; only resize to 4:5 ratio.",
            source_image,
        ],
        config=types.GenerateContentConfig(
            response_modalities=['IMAGE'],
            image_config=types.ImageConfig(
                aspect_ratio="4:5",  # Native Instagram ratio
                image_size="4K"       # 4K resolution (Gemini 3 Pro supports up to 4K)
            ),
        )
    )

    # Extract generated image
    gemini_image = None
    for part in response.parts:
        if part.inline_data:
            gemini_image = part.as_image()
            break

    if not gemini_image:
        raise ValueError("Gemini response missing image data")

    # Step 3: Convert Gemini Image to PIL Image, then downsample from 4K @ 4:5 to 1080x1350 (exact Instagram size)
    pil_image = Image.open(io.BytesIO(gemini_image.image_bytes))
    pil_image = pil_image.resize((1080, 1350), Image.Resampling.LANCZOS)

    # Convert to PNG bytes
    output = io.BytesIO()
    pil_image.save(output, format='PNG', optimize=True)
    png_bytes = output.getvalue()

    return png_bytes


async def generate_caption_with_gpt5(stories: list[dict], title_date: str) -> str:
    """
    Generate Instagram/Facebook carousel caption using GPT-5.

    ⚠️ NOTE: This function is NOT being migrated to Gemini.
    It remains unchanged and uses OpenAI GPT-5 for caption generation.

    Matches n8n workflow GPT-5 caption generation prompt exactly.

    Args:
        stories: List of 5 story dicts with 'rawSummary' field
        title_date: Formatted date string (e.g., "November 28, 2025")

    Returns:
        Generated caption text

    Raises:
        httpx.HTTPError: If OpenAI API request fails
    """
    settings = get_settings()

    # Build user prompt with story summaries (matching n8n workflow lines 579-580)
    story_summaries = "\n\n".join([
        f"## Story {i+1}\nRaw summary: {story.get('rawSummary', '')}"
        for i, story in enumerate(stories[:5])
    ])

    user_prompt = f"""# Your Objective
Read then synthesize and summarize the following stories. There will be 3 - 5 stories depending on the day.

Do not copy the rawSummary verbatim—sound like a human editor that synthesizes stories.

For each story, craft 2–3 punchy sentences that synthesize the story exactly like a news editor would. Don't ever just repeat the stories verbatim. Summarize each.

Tone is professional, concise and helpful like your talking to a work colleague.


{story_summaries}
"""

    # System prompt (matching n8n workflow lines 575-576)
    system_prompt = f"""Write a newsroom-style carousel caption that summarizes up to five AI stories.

Start the caption with today's date for example:

"It's {title_date} and here are today's top news stories in AI"

For each story, craft 2–3 punchy sentences that synthesize the story exactly like a news editor would. Don't ever just repeat the stories verbatim. Summarize each.

Tone is professional, concise and helpful like your talking to a work colleague.

Format each story like the below. If there are less than stories, don't include the 4/5.

Make sure to do one paragraph in between.


1 / …

2 / …

3 / …

4 / ...

5 / …


Want AI briefs like this directly in your inbox ?

Subscribe to the Pivot 5 newsletter via the link in our bio.

No hashtags, no em dashes, no emojis, no extra CTA text."""

    # Call OpenAI Chat Completions API with gpt-5
    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.openai_api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": "gpt-5",
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            }
        )
        response.raise_for_status()

    result = response.json()
    caption = result.get("choices", [{}])[0].get("message", {}).get("content", "")

    if not caption:
        raise ValueError("GPT-5 response missing caption content")

    return caption
