"""
Airtable content extraction for Pivot 5 workflow.

Fetches 5 AI story records from Airtable and structures them for carousel generation.
"""
from pyairtable import Api
from app.config import get_settings


def fetch_airtable_stories(limit: int = 5) -> dict:
    """
    Fetch AI stories from Airtable.

    Args:
        limit: Number of stories to fetch (default 5)

    Returns:
        Structured dict with stories array and metadata

    Raises:
        ValueError: If not exactly 5 published stories found
    """
    settings = get_settings()

    # Initialize Airtable API
    api = Api(settings.airtable_api_key)
    table = api.table(settings.airtable_base_id, settings.airtable_table_id)

    # Fetch records with publish_status='ready', sorted by last_updated descending
    # This gets the 5 most recently updated stories
    records = table.all(
        formula="{publish_status}='ready'",
        sort=["-last_updated"],  # Sort by last_updated descending (most recent first)
        max_records=limit
    )

    # Extract and normalize fields
    stories = []
    for record in records:
        fields = record.get('fields', {})

        # Get image URL and ensure it uses HTTPS (not HTTP)
        image_url = fields.get('image_raw_url', fields.get('Image', fields.get('image', '')))
        if isinstance(image_url, str) and image_url.startswith('http://'):
            image_url = image_url.replace('http://', 'https://', 1)

        stories.append({
            "recordId": record.get('id', ''),
            "source_record_id": fields.get('source_record_id', fields.get('Source', '')),
            "headline": fields.get('headline', fields.get('Headline', '')),
            "label": fields.get('label', fields.get('Label', '')),
            "image_raw_url": image_url,
            "publish_status": fields.get('publish_status', fields.get('Status', '')),
            "rawSummary": fields.get('Raw', fields.get('rawSummary', '')),
            "order": fields.get('order', fields.get('Order', 0)),
            "last_updated": fields.get('last_updated', record.get('createdTime')),
            # Bullet points for Twitter thread content
            "b1": fields.get('b1', fields.get('B1', '')),
            "b2": fields.get('b2', fields.get('B2', '')),
            "b3": fields.get('b3', fields.get('B3', '')),
        })

    # Validate exactly 5 stories (matching n8n workflow logic)
    if len(stories) != limit:
        raise ValueError(f"Expected {limit} published stories, found {len(stories)}")

    # Return structured data
    return {
        "stories": stories,
        "story_count": len(stories),
        "newsletter_type": "pivot5_daily_news",  # Type for Pivot 5
        "tone": "professional",
    }


def extract_story_slide(story: dict, index: int) -> dict:
    """
    Extract a single story into a slide structure.

    Args:
        story: Story dict from Airtable
        index: Slide index (0-4)

    Returns:
        Slide dict matching carousel format
    """
    return {
        "slide_type": "story",
        "headline": story.get("headline", ""),
        "body_text": story.get("rawSummary", ""),
        "image_url": None,  # Will be populated by image processor
        "has_image": True,
        "order": index,
        "metadata": {
            "recordId": story.get("recordId", ""),
            "label": story.get("label", ""),
            "image_raw_url": story.get("image_raw_url", ""),
        }
    }
