"""
AI-powered content extraction using Gemini 2.0 Flash.

Extracts structured content from newsletter HTML for carousel generation.
"""
import json
from google import genai
from google.genai import types
from bs4 import BeautifulSoup

from app.config import get_settings


def get_gemini_client():
    """Initialize Gemini client."""
    settings = get_settings()
    client = genai.Client(api_key=settings.gemini_api_key)
    return client


EXTRACTION_PROMPT = """
You are analyzing a newsletter to convert it into social media carousel posts.

Newsletter Title: {title}

Newsletter Content:
{content}

Analyze this newsletter and return a JSON response with the following structure:

{{
    "newsletter_type": "listicle" | "story" | "news_roundup" | "tutorial" | "opinion" | "curated_links",

    "sections": [
        {{
            "headline": "Short, punchy headline (max 50 chars)",
            "body_text": "Key content summary (50-100 words)",
            "key_points": ["Point 1", "Point 2"],
            "has_image": true/false,
            "image_description": "Description for AI image generation if no image exists"
        }}
    ],

    "overall_theme": "One sentence describing the newsletter theme",

    "suggested_caption": "Engaging 1-2 sentence caption for social media that hooks readers and makes them want to swipe through the carousel",

    "suggested_hashtags": ["hashtag1", "hashtag2", ...],

    "tone": "professional" | "casual" | "educational" | "inspiring" | "entertaining"
}}

IMPORTANT RULES:
- DO NOT use any emojis anywhere in your response
- Generate an engaging caption that works for Instagram/LinkedIn carousel posts
- Extract 3-10 sections depending on content length
- Each section should work as a standalone carousel slide
- Headlines should be attention-grabbing and concise
- Body text should be scannable and valuable
- Suggest relevant hashtags (5-10) without the # symbol
- Match the tone to the original newsletter

Return ONLY valid JSON, no markdown code blocks or additional text.
"""


def extract_newsletter_content(html_content: str, title: str = "") -> dict:
    """
    Extract structured content from newsletter HTML using Gemini AI.

    Args:
        html_content: Raw HTML content from RSS feed
        title: Newsletter post title

    Returns:
        Structured content dict with sections, hashtags, etc.
        Now includes 'article_text' key with the full cleaned text (no images)
    """
    # Clean HTML to plain text for better AI processing
    cleaned_text = clean_html(html_content)

    # Build prompt
    prompt = EXTRACTION_PROMPT.format(
        title=title,
        content=cleaned_text[:15000]  # Limit content length
    )

    try:
        # Call Gemini with new SDK
        client = get_gemini_client()
        response = client.models.generate_content(
            model='gemini-2.0-flash-exp',
            contents=prompt
        )

        # Parse JSON response
        result_text = response.text.strip()

        # Remove markdown code blocks if present
        if result_text.startswith('```'):
            result_text = result_text.split('\n', 1)[1]
        if result_text.endswith('```'):
            result_text = result_text.rsplit('\n', 1)[0]
        if result_text.startswith('json'):
            result_text = result_text[4:]

        extracted = json.loads(result_text)

        # NEW: Add the full article text (for AI image generation context)
        extracted['article_text'] = cleaned_text

        # REMOVED: No longer extracting images from HTML
        # extracted['extracted_images'] = extract_images_from_html(html_content)

        return extracted

    except json.JSONDecodeError as e:
        print(f"Failed to parse Gemini response as JSON: {e}")
        # Return fallback structure
        return create_fallback_extraction(title, cleaned_text)

    except Exception as e:
        print(f"Gemini extraction failed: {e}")
        return create_fallback_extraction(title, cleaned_text)


def clean_html(html: str) -> str:
    """Convert HTML to clean text for AI processing."""
    soup = BeautifulSoup(html, 'html.parser')

    # Remove script and style elements
    for element in soup(['script', 'style', 'nav', 'footer', 'header']):
        element.decompose()

    # Get text
    text = soup.get_text(separator='\n')

    # Clean up whitespace
    lines = [line.strip() for line in text.splitlines()]
    text = '\n'.join(line for line in lines if line)

    return text


def extract_images_from_html(html: str) -> list[dict]:
    """Extract image URLs and metadata from HTML."""
    soup = BeautifulSoup(html, 'html.parser')
    images = []

    for img in soup.find_all('img'):
        src = img.get('src', '')
        if not src or src.startswith('data:'):
            continue

        # Skip tracking pixels and tiny images
        width = img.get('width', '')
        height = img.get('height', '')

        # Handle width/height that might be floats or have units
        try:
            if width:
                width_val = int(float(str(width).replace('px', '').replace('%', '')))
                if width_val < 50:
                    continue
        except (ValueError, TypeError):
            pass  # If we can't parse, include the image

        try:
            if height:
                height_val = int(float(str(height).replace('px', '').replace('%', '')))
                if height_val < 50:
                    continue
        except (ValueError, TypeError):
            pass  # If we can't parse, include the image

        images.append({
            'url': src,
            'alt': img.get('alt', ''),
            'width': width,
            'height': height,
        })

    return images


def create_fallback_extraction(title: str, text: str) -> dict:
    """Create fallback extraction when AI fails."""
    # Split text into paragraphs
    paragraphs = [p for p in text.split('\n\n') if len(p) > 50][:5]

    sections = []
    for i, para in enumerate(paragraphs):
        sections.append({
            "headline": f"Section {i + 1}" if i > 0 else title[:50],
            "body_text": para[:200],
            "key_points": [],
            "has_image": False,
            "image_description": "Newsletter content illustration"
        })

    return {
        "newsletter_type": "story",
        "sections": sections,
        "overall_theme": title or "Newsletter update",
        "suggested_caption": f"Check out our latest insights: {title[:100]}" if title else "Check out our latest update!",
        "suggested_hashtags": ["newsletter", "update", "content"],
        "tone": "professional"
    }
