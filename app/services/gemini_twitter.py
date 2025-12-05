"""
Gemini Image API service for Twitter 1:1 square infographics.

Uses Gemini 3 Pro Image to generate square infographics for Twitter posts.
Twitter format: 1:1 aspect ratio (1080x1080) for optimal mobile viewing.
"""
import httpx
import io
import asyncio
from PIL import Image
from google import genai
from google.genai import types
from app.config import get_settings


# Twitter dimensions (1:1 square)
TWITTER_DIMENSIONS = {"ratio": "1:1", "width": 1080, "height": 1080}


async def generate_twitter_infographic(
    story: dict,
    source_image_url: str | None = None
) -> bytes:
    """
    Generate 1:1 square infographic for Twitter using Gemini 3 Pro Image.

    Prompt from n8n workflow:
    "Create a simple, clean square infographic for this AI news story.
    Make it readable on a mobile phone. Use minimal text, clear typography,
    and a professional color scheme."

    Args:
        story: Story dict with headline, b1, b2, b3 bullet points
        source_image_url: Optional source image URL to incorporate

    Returns:
        PNG image bytes at 1080x1080 dimensions

    Raises:
        httpx.HTTPError: If image download fails
        ValueError: If response format is unexpected
    """
    settings = get_settings()
    dims = TWITTER_DIMENSIONS

    # Build the infographic prompt (EXACT n8n format)
    headline = story.get("headline", "AI News")
    label = story.get("label", "AI")
    raw_summary = story.get("rawSummary", "")[:500]  # First 500 chars like n8n
    b1 = story.get("b1", "")
    b2 = story.get("b2", "")
    b3 = story.get("b3", "")

    # Use EXACT n8n prompt with "Soft watercolor aesthetic"
    infographic_prompt = f"""Create a simple, clean square infographic for this AI news story. Make it readable on a mobile phone. Use minimal text, clear typography, and a professional color scheme.

Headline: {headline}
Category: {label}

Story Summary:
{raw_summary}

Key Points:
- {b1}
- {b2}
- {b3}

Style: Soft watercolor aesthetic. Modern, clean, professional news graphic. No clutter."""

    # Initialize Gemini client
    client = genai.Client(api_key=settings.gemini_api_key)

    # If we have a source image, include it for style reference
    contents = [infographic_prompt]

    if source_image_url:
        try:
            async with httpx.AsyncClient(timeout=30.0) as http_client:
                img_response = await http_client.get(source_image_url, follow_redirects=True)
                img_response.raise_for_status()
                source_image = Image.open(io.BytesIO(img_response.content))
                contents.insert(0, "Use this image as style reference:")
                contents.insert(1, source_image)
        except Exception as e:
            print(f"Warning: Could not load source image for style reference: {e}")

    # Gemini SDK is synchronous, wrap in asyncio.to_thread
    response = await asyncio.to_thread(
        client.models.generate_content,
        model="gemini-3-pro-image-preview",
        contents=contents,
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
        raise ValueError("Gemini response missing image data for Twitter infographic")

    # Convert to PIL Image and resize to exact Twitter dimensions
    pil_image = Image.open(io.BytesIO(gemini_image.image_bytes))
    pil_image = pil_image.resize((dims["width"], dims["height"]), Image.Resampling.LANCZOS)

    # Convert to PNG bytes
    output = io.BytesIO()
    pil_image.save(output, format='PNG', optimize=True)
    png_bytes = output.getvalue()

    return png_bytes


async def resize_image_for_twitter(image_url: str) -> bytes:
    """
    Resize an existing image to Twitter 1:1 square dimensions.

    Uses Gemini to intelligently crop/resize while preserving key content.

    Args:
        image_url: URL of the source image to resize

    Returns:
        PNG image bytes at 1080x1080 dimensions
    """
    settings = get_settings()
    dims = TWITTER_DIMENSIONS

    # Download original image
    async with httpx.AsyncClient(timeout=30.0) as client:
        img_response = await client.get(image_url, follow_redirects=True)
        img_response.raise_for_status()
        image_data = img_response.content

    # Initialize Gemini client
    client = genai.Client(api_key=settings.gemini_api_key)

    # Load image for reference
    source_image = Image.open(io.BytesIO(image_data))

    # Gemini SDK is synchronous, wrap in asyncio.to_thread
    response = await asyncio.to_thread(
        client.models.generate_content,
        model="gemini-3-pro-image-preview",
        contents=[
            "Recreate this image exactly as shown in 1:1 square aspect ratio, "
            "preserving all details, colors, composition, and subject matter. "
            "Center the most important content. "
            "Do not add overlays, text, or modifications; only resize to square ratio.",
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

    # Convert to PIL Image and resize to exact dimensions
    pil_image = Image.open(io.BytesIO(gemini_image.image_bytes))
    pil_image = pil_image.resize((dims["width"], dims["height"]), Image.Resampling.LANCZOS)

    # Convert to PNG bytes
    output = io.BytesIO()
    pil_image.save(output, format='PNG', optimize=True)
    png_bytes = output.getvalue()

    return png_bytes
