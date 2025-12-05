"""
Supabase Edge Function service for Pivot 5 SVG generation.

Calls the render_social edge function to generate Instagram carousel slides with text overlays.
"""
import httpx
from app.config import get_settings


async def generate_svg_overlay(
    image_url: str,
    headline: str,
    category: str,
    footer: str,
    ratio: str = "4:5",
    post_id: str = "",
    variant: str = "",
    title_date: str = ""
) -> str:
    """
    Generate SVG overlay for carousel slide using Supabase Edge Function.

    Matches n8n workflow "Generate SVG Supabase - Instagram / Facebook" node.

    Args:
        image_url: URL of the background image (after OpenAI resize)
        headline: Main headline text for the slide
        category: Category/label for the slide (e.g., "AI NEWS")
        footer: Footer text (e.g., "PIVOT5.COM")
        ratio: Aspect ratio preset (default: "4:5" for Instagram 1080x1350)
              Valid values: "4:5", "1:1", "9:16", "1200x627", "1080x1350"
        post_id: Optional post identifier
        variant: Optional variant type (e.g., "instagram_title_card" for title slides)
        title_date: Optional formatted date for title cards (e.g., "November 28, 2025")

    Returns:
        SVG content as string

    Raises:
        httpx.HTTPError: If edge function request fails
        ValueError: If response format is unexpected
    """
    settings = get_settings()

    # Build edge function URL
    # Format: https://{PROJECT_URL}/functions/v1/{FUNCTION_NAME}
    edge_function_url = f"{settings.supabase_pivot_studio_url}/functions/v1/{settings.supabase_edge_function_name}"

    # Prepare request payload (matching Edge Function interface)
    payload = {
        "ratio": ratio,
        "imageUrl": image_url,
        "category": category,
        "headline": headline,
        "postId": post_id,
        "footer": footer,
    }

    # Add optional title card parameters if provided
    if variant:
        payload["variant"] = variant
    if title_date:
        payload["titleDate"] = title_date

    # DEBUG: Log payload being sent to Edge Function
    import json
    print(f"\n🔍 Edge Function Request Payload:")
    print(f"   URL: {edge_function_url}")
    print(f"   Payload: {json.dumps(payload, indent=2)}")

    # Call Supabase Edge Function with fallback for 404
    async with httpx.AsyncClient(timeout=60.0) as client:
        try:
            response = await client.post(
                edge_function_url,
                headers={
                    "Authorization": f"Bearer {settings.supabase_pivot_studio_anon_key}",
                    "Content-Type": "application/json",
                },
                json=payload
            )
            response.raise_for_status()

            # Extract SVG content from response
            content_type = response.headers.get("content-type", "")

            if "xml" in content_type or "svg" in content_type:
                # Direct SVG response
                svg_content = response.text
            else:
                # JSON wrapper response
                result = response.json()
                svg_content = result.get("svg") or result.get("data") or result.get("content")

                if not svg_content:
                    raise ValueError(f"Edge function response missing SVG content. Got: {result}")

            return svg_content

        except httpx.HTTPStatusError as e:
            # DEBUG: Log error response details
            print(f"\n❌ Edge Function Error Response:")
            print(f"   Status: {e.response.status_code}")
            print(f"   Headers: {dict(e.response.headers)}")
            try:
                error_body = e.response.text
                print(f"   Body: {error_body[:500]}")  # First 500 chars
            except:
                print(f"   Body: (could not read)")

            if e.response.status_code == 404:
                # Edge Function not deployed - use local fallback
                print(f"   ⚠️  Edge Function not found (404), using local SVG fallback")
                return _generate_svg_fallback(
                    image_url=image_url,
                    headline=headline,
                    category=category,
                    footer=footer,
                    ratio=ratio
                )
            else:
                raise


async def generate_title_slide_svg(title_date: str, footer: str = "PIVOT5.COM") -> str:
    """
    Generate SVG for title slide (slide 0).

    Args:
        title_date: Formatted date string (e.g., "November 28, 2025")
        footer: Footer text (default: "PIVOT5.COM")

    Returns:
        SVG content as string
    """
    # Title slide uses special template with date as headline
    return await generate_svg_overlay(
        image_url="",  # Title slide may not need background image
        headline=f"Today's Top 5 AI Stories\n{title_date}",
        category="DAILY BRIEF",
        footer=footer,
        ratio="4:5",  # Instagram 4:5 ratio (1080x1350)
        post_id="title"
    )


def _generate_svg_fallback(
    image_url: str,
    headline: str,
    category: str,
    footer: str,
    ratio: str = "4:5"
) -> str:
    """
    Generate a simple SVG with text overlay as fallback when Edge Function is unavailable.

    This is a temporary solution for testing. The actual Edge Function will provide
    much better styling and layout.

    Args:
        image_url: Background image URL (embedded in SVG)
        headline: Main headline text
        category: Category label
        footer: Footer text
        ratio: Aspect ratio (default: "4:5" for Instagram)

    Returns:
        SVG content as string
    """
    # Instagram 4:5 ratio dimensions
    width = 1080
    height = 1350

    # Break headline into lines (max 40 chars per line)
    def wrap_text(text: str, max_chars: int = 40) -> list[str]:
        words = text.split()
        lines = []
        current_line = []

        for word in words:
            test_line = ' '.join(current_line + [word])
            if len(test_line) <= max_chars:
                current_line.append(word)
            else:
                if current_line:
                    lines.append(' '.join(current_line))
                current_line = [word]

        if current_line:
            lines.append(' '.join(current_line))

        return lines

    headline_lines = wrap_text(headline, max_chars=35)

    # Build SVG
    svg = f'''<svg width="{width}" height="{height}" xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink">
  <defs>
    <linearGradient id="bg-gradient" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" style="stop-color:#1a1a2e;stop-opacity:1" />
      <stop offset="100%" style="stop-color:#0f0f1e;stop-opacity:1" />
    </linearGradient>
    <filter id="text-shadow">
      <feGaussianBlur in="SourceAlpha" stdDeviation="4"/>
      <feOffset dx="0" dy="2" result="offsetblur"/>
      <feComponentTransfer>
        <feFuncA type="linear" slope="0.5"/>
      </feComponentTransfer>
      <feMerge>
        <feMergeNode/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
  </defs>

  <!-- Background -->
  <rect width="{width}" height="{height}" fill="url(#bg-gradient)"/>

  <!-- Background image (if provided) -->'''

    if image_url:
        svg += f'''
  <image href="{image_url}" x="0" y="0" width="{width}" height="{height}" opacity="0.3" preserveAspectRatio="xMidYMid slice"/>'''

    # Category label at top
    svg += f'''

  <!-- Category Label -->
  <rect x="40" y="60" width="{len(category) * 20 + 40}" height="50" fill="#FF6B6B" opacity="0.9" rx="8"/>
  <text x="60" y="95" font-family="Arial, sans-serif" font-size="24" font-weight="bold" fill="white">{category}</text>

  <!-- Headline -->'''

    # Add headline lines
    y_start = 200
    line_height = 70
    for i, line in enumerate(headline_lines[:5]):  # Max 5 lines
        y = y_start + (i * line_height)
        svg += f'''
  <text x="40" y="{y}" font-family="Arial, sans-serif" font-size="56" font-weight="bold" fill="white" filter="url(#text-shadow)">{line}</text>'''

    # Footer (only render if not empty)
    if footer:
        svg += f'''

  <!-- Footer -->
  <text x="40" y="{height - 60}" font-family="Arial, sans-serif" font-size="28" font-weight="600" fill="#FF6B6B">{footer}</text>'''

    svg += '''

</svg>'''

    return svg
