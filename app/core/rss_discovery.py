"""
Automatic RSS feed discovery from newsletter URLs.

Supports: Ghost, Substack, Beehiiv, WordPress, Buttondown, Medium, Blogger, and more.
"""
import httpx
from bs4 import BeautifulSoup
import feedparser
from urllib.parse import urljoin, urlparse
from typing import Optional

# Platform detection patterns
PLATFORM_PATTERNS = {
    'ghost': {
        'detect': ['.ghost.io', '/ghost/'],
        'rss_path': '/rss/'
    },
    'substack': {
        'detect': ['.substack.com'],
        'rss_path': '/feed'
    },
    'beehiiv': {
        'detect': ['.beehiiv.com'],
        'rss_path': '/rss.xml'
    },
    'wordpress': {
        'detect': ['wp-content', 'wordpress', '/wp-'],
        'rss_path': '/feed/'
    },
    'buttondown': {
        'detect': ['buttondown.email', 'buttondown.com'],
        'rss_path': '/rss'
    },
    'medium': {
        'detect': ['medium.com'],
        'rss_path': '/feed/'
    },
    'blogger': {
        'detect': ['.blogspot.com', '.blogger.com'],
        'rss_path': '/feeds/posts/default'
    },
    'convertkit': {
        'detect': ['.kit.com', 'convertkit'],
        'rss_path': None  # No native RSS
    },
    'mailchimp': {
        'detect': ['campaign-archive.com', 'mailchimp'],
        'rss_path': None  # Complex URL format
    }
}

# Common RSS paths to try (in priority order)
COMMON_RSS_PATHS = [
    '/rss/',
    '/feed/',
    '/feed',
    '/rss',
    '/rss.xml',
    '/feed.xml',
    '/atom.xml',
    '/index.xml',
    '/?feed=rss2',
    '/feeds/posts/default',
    '/blog/rss',
    '/blog/feed',
]


async def discover_rss_feed(newsletter_url: str) -> dict:
    """
    Auto-discover RSS feed from any newsletter URL.

    Args:
        newsletter_url: The newsletter homepage URL

    Returns:
        {
            'success': bool,
            'feed_url': str | None,
            'feed_title': str | None,
            'platform': str | None,  # 'ghost', 'substack', etc.
            'method': str,  # 'link_tag', 'platform_pattern', 'common_path', 'href_scan'
            'error': str | None
        }
    """
    async with httpx.AsyncClient(follow_redirects=True, timeout=15) as client:
        try:
            response = await client.get(newsletter_url)
            html = response.text
            base_url = str(response.url)
        except httpx.TimeoutException:
            return {'success': False, 'error': 'Request timed out'}
        except Exception as e:
            return {'success': False, 'error': f'Failed to fetch URL: {str(e)}'}

    soup = BeautifulSoup(html, 'html.parser')

    # Detect platform
    platform = detect_platform(base_url, html)

    # Strategy 1: Check <link rel="alternate"> tags (most reliable)
    feed_url = find_link_tag_feed(soup, base_url)
    if feed_url:
        is_valid, feed_title = await validate_feed(feed_url)
        if is_valid:
            return {
                'success': True,
                'feed_url': feed_url,
                'feed_title': feed_title,
                'platform': platform,
                'method': 'link_tag'
            }

    # Strategy 2: Platform-specific patterns
    if platform and platform in PLATFORM_PATTERNS:
        rss_path = PLATFORM_PATTERNS[platform].get('rss_path')
        if rss_path:
            feed_url = urljoin(base_url, rss_path)
            is_valid, feed_title = await validate_feed(feed_url)
            if is_valid:
                return {
                    'success': True,
                    'feed_url': feed_url,
                    'feed_title': feed_title,
                    'platform': platform,
                    'method': 'platform_pattern'
                }

    # Strategy 3: Try common RSS paths
    for path in COMMON_RSS_PATHS:
        feed_url = urljoin(base_url, path)
        is_valid, feed_title = await validate_feed(feed_url)
        if is_valid:
            return {
                'success': True,
                'feed_url': feed_url,
                'feed_title': feed_title,
                'platform': platform,
                'method': 'common_path'
            }

    # Strategy 4: Scan <a> tags for RSS/feed links
    feed_url = find_href_feed(soup, base_url)
    if feed_url:
        is_valid, feed_title = await validate_feed(feed_url)
        if is_valid:
            return {
                'success': True,
                'feed_url': feed_url,
                'feed_title': feed_title,
                'platform': platform,
                'method': 'href_scan'
            }

    # No feed found
    error_msg = "No RSS feed found"
    if platform in ['convertkit', 'mailchimp']:
        error_msg = f"{platform.title()} doesn't provide standard RSS feeds. Please provide the RSS URL directly."

    return {'success': False, 'error': error_msg, 'platform': platform}


def find_link_tag_feed(soup: BeautifulSoup, base_url: str) -> Optional[str]:
    """Find RSS/Atom feed from <link> tags."""
    for link in soup.find_all('link', rel='alternate'):
        link_type = link.get('type', '').lower()
        if 'rss' in link_type or 'atom' in link_type or 'xml' in link_type:
            href = link.get('href')
            if href:
                return urljoin(base_url, href)

    # Also check for rel="feed"
    for link in soup.find_all('link', rel='feed'):
        href = link.get('href')
        if href:
            return urljoin(base_url, href)

    return None


def find_href_feed(soup: BeautifulSoup, base_url: str) -> Optional[str]:
    """Scan anchor tags for RSS/feed links."""
    feed_keywords = ['rss', 'feed', 'atom', 'xml', 'subscribe']

    for a in soup.find_all('a', href=True):
        href = a['href'].lower()
        text = a.get_text().lower()

        # Check if href or link text contains feed-related keywords
        if any(kw in href for kw in feed_keywords):
            full_url = urljoin(base_url, a['href'])
            # Skip subscription links that aren't feeds
            if 'subscribe' in href and 'feed' not in href:
                continue
            return full_url

        if any(kw in text for kw in ['rss', 'feed', 'atom']):
            full_url = urljoin(base_url, a['href'])
            return full_url

    return None


def detect_platform(url: str, html: str = "") -> Optional[str]:
    """Detect newsletter platform from URL and page content."""
    url_lower = url.lower()
    html_lower = html.lower()

    for platform, config in PLATFORM_PATTERNS.items():
        for pattern in config['detect']:
            if pattern in url_lower or pattern in html_lower:
                return platform

    # Additional detection from meta tags or page content
    if 'ghost' in html_lower:
        return 'ghost'
    if 'substack' in html_lower:
        return 'substack'
    if 'beehiiv' in html_lower:
        return 'beehiiv'

    return None


async def validate_feed(feed_url: str) -> tuple[bool, Optional[str]]:
    """
    Verify URL returns valid RSS/Atom feed.

    Returns:
        (is_valid: bool, feed_title: str | None)
    """
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(feed_url)

            if response.status_code != 200:
                return False, None

            content_type = response.headers.get('content-type', '').lower()

            # Quick check - if HTML, probably not a feed
            if 'text/html' in content_type and 'xml' not in content_type:
                # But parse anyway, some feeds serve as text/html
                pass

            feed = feedparser.parse(response.text)

            # Valid if it has entries or at least a title
            if feed.entries or feed.feed.get('title'):
                return True, feed.feed.get('title')

            # Check for valid RSS/Atom structure
            if feed.bozo == 0:  # No parsing errors
                return True, feed.feed.get('title')

            return False, None

    except Exception:
        return False, None


async def get_feed_preview(feed_url: str, max_entries: int = 3) -> dict:
    """
    Get a preview of a feed's content.

    Returns:
        {
            'title': str,
            'description': str,
            'entries': [{'title': str, 'published': str, 'link': str}]
        }
    """
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(feed_url)
            feed = feedparser.parse(response.text)

            entries = []
            for entry in feed.entries[:max_entries]:
                entries.append({
                    'title': entry.get('title', 'Untitled'),
                    'published': entry.get('published', ''),
                    'link': entry.get('link', ''),
                })

            return {
                'title': feed.feed.get('title', 'Unknown'),
                'description': feed.feed.get('description', ''),
                'entries': entries,
            }

    except Exception as e:
        return {'error': str(e)}
