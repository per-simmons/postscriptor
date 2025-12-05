"""
Image processing pipeline for carousel generation.

- Downloads images from URLs
- Resizes to platform specifications
- Generates images with Gemini Imagen 3 when needed
- Uploads to cloud storage
"""
import io
import time
import httpx
from PIL import Image
from typing import Optional
from google import genai
from google.genai import types

from app.config import get_settings

# Platform-specific image dimensions
IMAGE_SPECS = {
    'instagram_square': (1080, 1080),      # 1:1
    'instagram_portrait': (1080, 1350),    # 4:5
    'tiktok': (1080, 1920),                # 9:16
    'linkedin': (1080, 1080),              # 1:1
    'twitter': (1200, 675),                # 16:9
    'facebook': (1080, 1080),              # 1:1
}


def process_carousel_images(
    sections: list[dict],
    raw_html: str,
    target_format: str = 'instagram_square',
    article_text: str = ""
) -> list[dict]:
    """
    Process images for carousel slides.

    NEW STRATEGY: Generate ALL images with AI based on the article text.
    No longer extracts images from newsletter HTML.

    For each section:
    1. Generate image with AI using article context
    2. Resize to platform specs
    3. Upload to cloud storage

    Args:
        sections: Extracted content sections from AI
        raw_html: Original HTML (no longer used for image extraction)
        target_format: Target platform format
        article_text: Full article text to provide context for image generation

    Returns:
        List of processed image URLs/metadata
    """
    print(f"\n🖼️  Starting AI image generation for {len(sections)} sections...")
    target_size = IMAGE_SPECS.get(target_format, (1080, 1080))

    settings = get_settings()
    rate_limit_delay = settings.image_generation_delay_seconds

    processed_images = []

    for i, section in enumerate(sections):
        print(f"\n   Processing section {i+1}/{len(sections)}: {section.get('headline', 'No headline')[:50]}")
        image_data = None

        # Generate image with AI (always, no fallback to extracted images)
        if section.get('image_description'):
            print(f"   - Generating image with AI...")
            print(f"   - Prompt: {section['image_description'][:80]}...")
            image_data = generate_image_with_ai(
                section['image_description'],
                target_size,
                article_context=article_text
            )
            if image_data and image_data.get('url'):
                print(f"   ✓ Generated image: {image_data['url'][:60]}...")
            else:
                print(f"   ✗ Image generation failed or returned None")

        # Use placeholder if generation fails
        if not image_data:
            print(f"   - Creating placeholder image")
            image_data = create_placeholder_image(
                section.get('headline', f'Slide {i + 1}'),
                target_size
            )

        # Return the processed image data
        processed_images.append({
            'slide_index': i,
            'url': image_data.get('url'),
            'width': target_size[0],
            'height': target_size[1],
            'source': image_data.get('source', 'unknown')
        })
        print(f"   → Final image URL: {image_data.get('url', 'None')[:60] if image_data.get('url') else 'None'}")

        # Rate limiting: Add delay between image generations (except after last image)
        if i < len(sections) - 1 and image_data and image_data.get('source') == 'generated':
            print(f"   ⏱️  Rate limit delay: {rate_limit_delay}s...")
            time.sleep(rate_limit_delay)

    print(f"\n✓ Image processing complete: {len(processed_images)} images processed\n")
    return processed_images


def download_and_process_image(
    url: str,
    target_size: tuple[int, int]
) -> Optional[dict]:
    """
    Download image from URL and process it.

    Returns:
        {'url': str, 'source': 'downloaded'} or None
    """
    try:
        # Download image
        response = httpx.get(url, timeout=30, follow_redirects=True)
        response.raise_for_status()

        # Open with Pillow
        img = Image.open(io.BytesIO(response.content))

        # Convert to RGB if necessary
        if img.mode in ('RGBA', 'P'):
            img = img.convert('RGB')

        # Smart crop and resize
        img = smart_crop_resize(img, target_size)

        # Save to bytes
        output = io.BytesIO()
        img.save(output, format='PNG', optimize=True)
        output.seek(0)

        # Upload to cloud storage
        uploaded_url = upload_to_storage(output.read(), f"slide_{hash(url)}.png")

        return {'url': uploaded_url or url, 'source': 'downloaded'}

    except Exception as e:
        print(f"Failed to process image {url}: {e}")
        return None


def smart_crop_resize(img: Image.Image, target_size: tuple[int, int]) -> Image.Image:
    """
    Intelligently crop and resize image to target dimensions.
    Centers the crop on the most important part of the image.
    """
    target_width, target_height = target_size
    target_ratio = target_width / target_height

    img_width, img_height = img.size
    img_ratio = img_width / img_height

    if img_ratio > target_ratio:
        # Image is wider - crop sides
        new_width = int(img_height * target_ratio)
        left = (img_width - new_width) // 2
        img = img.crop((left, 0, left + new_width, img_height))
    else:
        # Image is taller - crop top/bottom
        new_height = int(img_width / target_ratio)
        top = (img_height - new_height) // 2
        img = img.crop((0, top, img_width, top + new_height))

    # Resize to target
    img = img.resize(target_size, Image.Resampling.LANCZOS)

    return img


def generate_image_with_ai(
    prompt: str,
    target_size: tuple[int, int],
    article_context: str = ""
) -> Optional[dict]:
    """
    Generate image using Gemini 2.5 Flash Image.

    NEW STRATEGY: Uses article context for better image generation.
    Removed hardcoded style guide - will be replaced with user's custom prompt.

    Args:
        prompt: Description for image generation
        target_size: Target dimensions
        article_context: Full article text for context (optional)

    Returns:
        {'url': str, 'source': 'generated'} or None
    """
    settings = get_settings()

    try:
        # Initialize Gemini client
        client = genai.Client(api_key=settings.gemini_api_key)

        # Calculate aspect ratio from target size
        width, height = target_size
        ratio = width / height

        # Map to closest supported aspect ratio
        if ratio < 0.8:
            aspect_ratio = '9:16'  # Portrait
        elif ratio > 1.3:
            aspect_ratio = '16:9'  # Landscape
        else:
            aspect_ratio = '1:1'   # Square

        # Build enhanced prompt with article context
        # Format: "Here is an article: [text]. Generate an image for: [section description]"
        if article_context:
            article_preview = article_context[:500] + "..." if len(article_context) > 500 else article_context
            enhanced_prompt = f"Here is an article: {article_preview}\n\nGenerate an image for: {prompt}\n\nNo text overlay."
        else:
            enhanced_prompt = f"{prompt}. No text overlay."

        print(f"Generating image with Gemini 2.5 Flash: {prompt[:50]}...")

        # Generate image using Gemini 2.5 Flash Image
        response = client.models.generate_content(
            model='gemini-2.5-flash-image',
            contents=enhanced_prompt,
            config=types.GenerateContentConfig(
                response_modalities=['IMAGE'],
                image_config=types.ImageConfig(
                    aspect_ratio=aspect_ratio
                )
            )
        )

        # Extract generated image
        for part in response.parts:
            if part.inline_data:
                # Convert to PIL Image
                image_bytes = part.inline_data.data
                img = Image.open(io.BytesIO(image_bytes))

                # Resize to exact target size
                img = img.resize(target_size, Image.Resampling.LANCZOS)

                # Save to bytes
                output = io.BytesIO()
                img.save(output, format='PNG', optimize=True)
                output.seek(0)

                # Upload to storage
                uploaded_url = upload_to_storage(
                    output.read(),
                    f"generated_{hash(prompt)}.png"
                )

                print(f"✓ Image generated successfully: {uploaded_url}")

                return {'url': uploaded_url, 'source': 'generated'}

        print("No image generated in response")
        return None

    except Exception as e:
        print(f"Image generation failed: {e}")
        import traceback
        traceback.print_exc()
        return None


def create_placeholder_image(text: str, target_size: tuple[int, int]) -> dict:
    """
    Create a simple placeholder image with text.
    Used when no image is available.
    """
    from PIL import ImageDraw, ImageFont

    # Create gradient background
    img = Image.new('RGB', target_size, color='#1a1a2e')

    # Add text
    draw = ImageDraw.Draw(img)

    # Use default font (or load custom)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 48)
    except:
        font = ImageFont.load_default()

    # Center text
    text = text[:30] + '...' if len(text) > 30 else text

    # Calculate text position
    bbox = draw.textbbox((0, 0), text, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]

    x = (target_size[0] - text_width) // 2
    y = (target_size[1] - text_height) // 2

    draw.text((x, y), text, fill='#ffffff', font=font)

    # Save to bytes
    output = io.BytesIO()
    img.save(output, format='PNG')
    output.seek(0)

    # Upload to storage
    uploaded_url = upload_to_storage(output.read(), f"placeholder_{hash(text)}.png")

    return {'url': uploaded_url, 'source': 'placeholder'}


def upload_to_storage(image_bytes: bytes, filename: str) -> Optional[str]:
    """
    Upload image to cloud storage (Cloudinary or Supabase Storage).

    Returns the public URL of the uploaded image.
    """
    settings = get_settings()

    # Try Cloudinary first
    if settings.cloudinary_cloud_name:
        return upload_to_cloudinary(image_bytes, filename)

    # Fall back to Supabase Storage
    return upload_to_supabase_storage(image_bytes, filename)


def upload_to_cloudinary(image_bytes: bytes, filename: str) -> Optional[str]:
    """Upload image to Cloudinary."""
    try:
        import cloudinary
        import cloudinary.uploader

        settings = get_settings()

        cloudinary.config(
            cloud_name=settings.cloudinary_cloud_name,
            api_key=settings.cloudinary_api_key,
            api_secret=settings.cloudinary_api_secret
        )

        result = cloudinary.uploader.upload(
            image_bytes,
            public_id=filename.rsplit('.', 1)[0],
            folder='postscriptor'
        )

        return result['secure_url']

    except Exception as e:
        print(f"Cloudinary upload failed: {e}")
        return None


def upload_to_supabase_storage(image_bytes: bytes, filename: str) -> Optional[str]:
    """Upload image to Supabase Storage."""
    try:
        from app.services.supabase import get_supabase_client

        supabase = get_supabase_client()
        bucket_name = 'carousel-images'

        # Upload file
        result = supabase.storage.from_(bucket_name).upload(
            filename,
            image_bytes,
            {'content-type': 'image/png'}
        )

        # Get public URL
        url = supabase.storage.from_(bucket_name).get_public_url(filename)

        return url

    except Exception as e:
        print(f"Supabase storage upload failed: {e}")
        return None
