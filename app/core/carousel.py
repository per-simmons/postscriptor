"""
Carousel slide generation and assembly.

Takes extracted content and processed images to create
platform-ready carousel slides.
"""
from typing import Optional
from enum import Enum


class SlideType(Enum):
    HEADER = "header"
    CONTENT = "content"
    QUOTE = "quote"
    STATS = "stats"
    CTA = "cta"


# Carousel style configurations
CAROUSEL_STYLES = {
    'minimal': {
        'background_color': '#ffffff',
        'text_color': '#1a1a1a',
        'accent_color': '#0066cc',
        'font_style': 'clean',
        'show_branding': False,
    },
    'branded': {
        'background_color': '#1a1a2e',
        'text_color': '#ffffff',
        'accent_color': '#e94560',
        'font_style': 'bold',
        'show_branding': True,
    },
    'magazine': {
        'background_color': '#f5f5f5',
        'text_color': '#2d2d2d',
        'accent_color': '#ff6b6b',
        'font_style': 'editorial',
        'show_branding': True,
    },
}


def generate_carousel_slides(
    extracted_content: dict,
    processed_images: list[dict],
    style: str = 'minimal',
    max_slides: int = 10,
    include_header: bool = True,
    include_cta: bool = True
) -> list[dict]:
    """
    Generate carousel slides from extracted content.

    Args:
        extracted_content: AI-extracted content with sections
        processed_images: Processed image URLs
        style: Carousel style ('minimal', 'branded', 'magazine')
        max_slides: Maximum number of slides
        include_header: Include title slide
        include_cta: Include call-to-action slide

    Returns:
        List of slide dictionaries ready for rendering
    """
    style_config = CAROUSEL_STYLES.get(style, CAROUSEL_STYLES['minimal'])
    slides = []

    # Header slide
    if include_header:
        header_slide = create_header_slide(
            title=extracted_content.get('overall_theme', 'Newsletter Update'),
            style_config=style_config
        )
        slides.append(header_slide)

    # Content slides
    sections = extracted_content.get('sections', [])
    for i, section in enumerate(sections):
        if len(slides) >= max_slides - (1 if include_cta else 0):
            break

        # Get corresponding image
        image_data = None
        if i < len(processed_images):
            image_data = processed_images[i]

        content_slide = create_content_slide(
            section=section,
            image_data=image_data,
            slide_number=len(slides) + 1,
            style_config=style_config
        )
        slides.append(content_slide)

    # CTA slide
    if include_cta and len(slides) < max_slides:
        cta_slide = create_cta_slide(
            text="Subscribe for more!",
            style_config=style_config
        )
        slides.append(cta_slide)

    return slides


def create_header_slide(title: str, style_config: dict) -> dict:
    """Create the header/title slide."""
    return {
        'slide_number': 1,
        'slide_type': SlideType.HEADER.value,
        'headline': title[:50] if len(title) > 50 else title,
        'body_text': '',
        'image_url': None,
        'background_color': style_config['background_color'],
        'text_color': style_config['text_color'],
        'is_enabled': True,
    }


def create_content_slide(
    section: dict,
    image_data: Optional[dict],
    slide_number: int,
    style_config: dict
) -> dict:
    """Create a content slide."""
    return {
        'slide_number': slide_number,
        'slide_type': SlideType.CONTENT.value,
        'headline': section.get('headline', '')[:50],
        'body_text': section.get('body_text', '')[:150],
        'key_points': section.get('key_points', []),
        'image_url': image_data.get('url') if image_data else None,
        'background_color': style_config['background_color'],
        'text_color': style_config['text_color'],
        'is_enabled': True,
    }


def create_cta_slide(text: str, style_config: dict) -> dict:
    """Create the call-to-action slide."""
    return {
        'slide_number': 99,  # Will be renumbered
        'slide_type': SlideType.CTA.value,
        'headline': text,
        'body_text': 'Tap the link in bio',
        'image_url': None,
        'background_color': style_config['accent_color'],
        'text_color': '#ffffff',
        'is_enabled': True,
    }


def adapt_slides_for_platform(
    slides: list[dict],
    platform: str
) -> list[dict]:
    """
    Adapt slides for a specific platform.

    Different platforms have different:
    - Max slide counts
    - Aspect ratios
    - Text length limits
    """
    platform_limits = {
        'instagram': {'max_slides': 10, 'headline_max': 50, 'body_max': 150},
        'tiktok': {'max_slides': 10, 'headline_max': 40, 'body_max': 100},
        'linkedin': {'max_slides': 10, 'headline_max': 60, 'body_max': 200},
        'twitter': {'max_slides': 4, 'headline_max': 40, 'body_max': 100},
        'facebook': {'max_slides': 10, 'headline_max': 50, 'body_max': 150},
    }

    limits = platform_limits.get(platform, platform_limits['instagram'])

    adapted = []
    for slide in slides[:limits['max_slides']]:
        adapted_slide = slide.copy()

        # Truncate text to platform limits
        if len(adapted_slide.get('headline', '')) > limits['headline_max']:
            adapted_slide['headline'] = adapted_slide['headline'][:limits['headline_max'] - 3] + '...'

        if len(adapted_slide.get('body_text', '')) > limits['body_max']:
            adapted_slide['body_text'] = adapted_slide['body_text'][:limits['body_max'] - 3] + '...'

        adapted.append(adapted_slide)

    return adapted


def generate_caption(
    extracted_content: dict,
    platform: str,
    max_length: int = 2200
) -> str:
    """
    Generate a caption for the carousel post.

    Args:
        extracted_content: AI-extracted content
        platform: Target platform
        max_length: Max caption length

    Returns:
        Platform-appropriate caption string
    """
    base_caption = extracted_content.get('suggested_caption', '')
    hashtags = extracted_content.get('suggested_hashtags', [])

    # Platform-specific formatting
    if platform == 'instagram':
        # Instagram: Caption + line breaks + hashtags
        hashtag_str = ' '.join(f'#{tag}' for tag in hashtags[:30])
        caption = f"{base_caption}\n\n.\n.\n.\n\n{hashtag_str}"

    elif platform == 'twitter':
        # Twitter: Short caption, limited hashtags
        hashtag_str = ' '.join(f'#{tag}' for tag in hashtags[:3])
        caption = f"{base_caption[:200]} {hashtag_str}"

    elif platform == 'linkedin':
        # LinkedIn: Professional, no excessive hashtags
        hashtag_str = ' '.join(f'#{tag}' for tag in hashtags[:5])
        caption = f"{base_caption}\n\n{hashtag_str}"

    elif platform == 'tiktok':
        # TikTok: Short and punchy
        hashtag_str = ' '.join(f'#{tag}' for tag in hashtags[:10])
        caption = f"{base_caption[:100]} {hashtag_str}"

    else:
        # Default
        hashtag_str = ' '.join(f'#{tag}' for tag in hashtags[:10])
        caption = f"{base_caption}\n\n{hashtag_str}"

    return caption[:max_length]
