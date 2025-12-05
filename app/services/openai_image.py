"""
OpenAI Image API service for Pivot 5 image resizing.

Uses OpenAI /v1/images/edits endpoint with gpt-image-1 model to resize images to Instagram 4:5 ratio.
Falls back to Pillow (PIL) resizing when OpenAI moderation blocks content.
"""
import httpx
import io
from PIL import Image
from app.config import get_settings


async def resize_with_pillow(
    image_url: str,
    target_width: int = 1080,
    target_height: int = 1350
) -> bytes:
    """
    Fallback: Resize image using Pillow (PIL) when OpenAI moderation blocks.

    Uses smart cropping that preserves the center of the image.

    Args:
        image_url: URL of the source image to resize
        target_width: Target width in pixels (default 1080 for Instagram)
        target_height: Target height in pixels (default 1350 for Instagram)

    Returns:
        PNG image bytes at specified dimensions
    """
    # Download original image
    async with httpx.AsyncClient(timeout=30.0) as client:
        img_response = await client.get(image_url, follow_redirects=True)
        img_response.raise_for_status()
        image_data = img_response.content

    # Open image with PIL
    img = Image.open(io.BytesIO(image_data))

    # Convert to RGB if needed (handles PNG with alpha, CMYK, etc.)
    if img.mode not in ('RGB', 'L'):
        img = img.convert('RGB')

    # Calculate target ratio
    target_ratio = target_width / target_height

    # Calculate current ratio
    current_ratio = img.width / img.height

    # Smart crop to preserve center
    if current_ratio > target_ratio:
        # Image is wider - crop width
        new_width = int(img.height * target_ratio)
        left = (img.width - new_width) // 2
        img = img.crop((left, 0, left + new_width, img.height))
    elif current_ratio < target_ratio:
        # Image is taller - crop height
        new_height = int(img.width / target_ratio)
        top = (img.height - new_height) // 2
        img = img.crop((0, top, img.width, top + new_height))

    # Resize to exact target dimensions
    img = img.resize((target_width, target_height), Image.Resampling.LANCZOS)

    # Save to bytes
    output = io.BytesIO()
    img.save(output, format='PNG', optimize=True)
    return output.getvalue()


async def resize_for_linkedin(image_url: str) -> bytes:
    """
    Resize image to LinkedIn recommended dimensions (1200x627).

    Uses Pillow for consistent, fast resizing with smart center-crop.

    Args:
        image_url: URL of the source image to resize

    Returns:
        PNG image bytes at 1200x627 dimensions
    """
    return await resize_with_pillow(
        image_url,
        target_width=1200,
        target_height=627
    )


async def resize_image_for_instagram(image_url: str) -> bytes:
    """
    Resize image to Instagram feed dimensions (1080x1350) using OpenAI gpt-image-1.

    ⚠️ CRITICAL: Matches n8n workflow EXACTLY - no response_format parameter.
    - Model: gpt-image-1
    - Size: 1024x1536 (closest to Instagram 4:5 ratio)
    - Prompt: "Resize this image for Instagram feed. Target 1080x1350 while keeping the subject centered. Do not add overlays; only resize."
    - Returns URL by default (NOT base64)

    Args:
        image_url: URL of the source image to resize

    Returns:
        PNG image bytes (downloaded from OpenAI-returned URL)

    Raises:
        httpx.HTTPError: If OpenAI API request fails
        ValueError: If response format is unexpected
    """
    settings = get_settings()

    # Step 1: Download original image
    async with httpx.AsyncClient(timeout=30.0) as client:
        img_response = await client.get(image_url, follow_redirects=True)
        img_response.raise_for_status()
        image_data = img_response.content

    # Step 2: Call OpenAI Image Edits API (with moderation fallback)
    # ⚠️ CRITICAL: NO response_format parameter - matches n8n exactly
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                "https://api.openai.com/v1/images/edits",
                headers={
                    "Authorization": f"Bearer {settings.openai_api_key}",
                },
                files={
                    "image": ("image.png", image_data, "image/png"),
                },
                data={
                    "model": "gpt-image-1",
                    "prompt": "Resize this image for Instagram feed. Target 1080x1350 while keeping the subject centered. Do not add overlays; only resize.",
                    "size": "1024x1536",  # Closest to Instagram 4:5 ratio (1080x1350)
                    # ⚠️ NO response_format parameter - causes 400 error!
                }
            )
            response.raise_for_status()
    except httpx.HTTPStatusError as e:
        # Check if this is a moderation block
        try:
            error_body = e.response.json()
            error_code = error_body.get("error", {}).get("code")

            if error_code == "moderation_blocked":
                # Moderation block - fall back to Pillow resizing
                print(f"\n⚠️  OpenAI moderation blocked image (content safety)")
                print(f"   Falling back to Pillow (PIL) resizing...")
                return await resize_with_pillow(image_url)
            else:
                # Other error - log and re-raise
                print(f"\n❌ OpenAI Error Response:")
                print(f"   Status: {e.response.status_code}")
                print(f"   Body: {error_body}")
                raise
        except (ValueError, KeyError):
            # Failed to parse error - log raw text and re-raise
            print(f"\n❌ OpenAI Error Response:")
            print(f"   Status: {e.response.status_code}")
            print(f"   Text: {e.response.text[:500]}")
            raise

    # Step 3: Extract image from response (handle both URL and base64 formats)
    result = response.json()
    if "data" not in result or not result["data"]:
        raise ValueError("OpenAI response missing 'data' field")

    # OpenAI may return either 'url' or 'b64_json' depending on API behavior
    first_item = result["data"][0]

    if "url" in first_item:
        # URL format - download the image
        resized_image_url = first_item["url"]
        async with httpx.AsyncClient(timeout=30.0) as client:
            img_response = await client.get(resized_image_url)
            img_response.raise_for_status()
            png_bytes = img_response.content
    elif "b64_json" in first_item:
        # Base64 format - decode directly
        import base64
        b64_json = first_item["b64_json"]
        png_bytes = base64.b64decode(b64_json)
    else:
        raise ValueError("OpenAI response missing both 'url' and 'b64_json' fields")

    return png_bytes


async def generate_caption_with_gpt5(
    stories: list[dict],
    title_date: str,
    platform: str = "instagram"
) -> str:
    """
    Generate carousel caption using GPT-5.

    Uses unified newsroom-style format for ALL platforms (Instagram, Facebook, LinkedIn, Twitter).
    Same caption format everywhere - no hashtags, no em dashes, no emojis.

    Args:
        stories: List of 5 story dicts with 'rawSummary' field
        title_date: Formatted date string (e.g., "November 28, 2025")
        platform: Target platform (kept for API compatibility, but format is unified)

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

    # Unified system prompt for ALL platforms (same caption format everywhere)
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
