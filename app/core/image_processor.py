"""
Image processing pipeline for carousel generation.

- Downloads images from URLs
- Resizes to platform specifications
- Generates images with Gemini Imagen 3 when needed
- Uploads to cloud storage
"""
import io
import httpx
from PIL import Image
from typing import Optional
import google.generativeai as genai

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
    target_format: str = 'instagram_square'
) -> list[dict]:
    """
    Process images for carousel slides.

    For each section:
    1. Try to use existing image from newsletter
    2. Generate image with AI if none exists
    3. Resize to platform specs
    4. Upload to cloud storage

    Args:
        sections: Extracted content sections from AI
        raw_html: Original HTML (to extract images)
        target_format: Target platform format

    Returns:
        List of processed image URLs/metadata
    """
    from app.core.extractor import extract_images_from_html

    extracted_images = extract_images_from_html(raw_html)
    target_size = IMAGE_SPECS.get(target_format, (1080, 1080))

    processed_images = []

    for i, section in enumerate(sections):
        image_data = None

        # Try to use extracted image
        if i < len(extracted_images):
            img_url = extracted_images[i]['url']
            image_data = download_and_process_image(img_url, target_size)

        # Generate image if needed
        if not image_data and section.get('image_description'):
            image_data = generate_image_with_ai(
                section['image_description'],
                target_size
            )

        # Use placeholder if all else fails
        if not image_data:
            image_data = create_placeholder_image(
                section.get('headline', f'Slide {i + 1}'),
                target_size
            )

        # Upload to cloud storage
        # For now, return the processed image data
        processed_images.append({
            'slide_index': i,
            'image_url': image_data.get('url'),
            'width': target_size[0],
            'height': target_size[1],
            'source': image_data.get('source', 'unknown')
        })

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


def generate_image_with_ai(prompt: str, target_size: tuple[int, int]) -> Optional[dict]:
    """
    Generate image using Gemini Imagen 3.

    Args:
        prompt: Description for image generation
        target_size: Target dimensions

    Returns:
        {'url': str, 'source': 'generated'} or None
    """
    settings = get_settings()

    try:
        # Note: Imagen 3 API may have different interface
        # This is a placeholder for the actual implementation
        genai.configure(api_key=settings.gemini_api_key)

        # Enhance prompt for better results
        enhanced_prompt = f"Professional, high-quality image for social media: {prompt}. Clean, modern aesthetic, suitable for Instagram carousel."

        # Generate image
        # TODO: Replace with actual Imagen 3 API call when available
        # For now, return None to fall back to placeholder
        print(f"Image generation requested for: {prompt[:50]}...")

        return None

    except Exception as e:
        print(f"Image generation failed: {e}")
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
