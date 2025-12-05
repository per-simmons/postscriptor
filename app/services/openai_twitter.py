"""
OpenAI GPT-5 service for Twitter thread content generation.

Generates engagement questions and thread content for individual Twitter posts.
Each story gets its own post with a question that invites smart discussion.
"""
import re
import httpx
from app.config import get_settings


def strip_html_tags(text: str) -> str:
    """Remove HTML tags from text for plain text output."""
    if not text:
        return ""
    return re.sub(r'<[^>]+>', '', text)


async def generate_engagement_questions(stories: list[dict]) -> list[dict]:
    """
    Generate engagement questions for Twitter threads using GPT-5.

    Prompt from n8n workflow:
    "For each story, generate an engagement question that invites smart discussion.
    - 1 sentence, plain English, 12-18 words
    - Framed as a this-or-that style tension
    - Should help readers think about impact, risk, or what happens next"

    Args:
        stories: List of story dicts with headline, rawSummary, b1, b2, b3

    Returns:
        List of dicts with: order, headline, content, question, bullets
        [
            {
                "order": 1,
                "headline": "Story headline",
                "content": "Thread content with bullet points",
                "question": "Engagement question?",
                "bullets": ["b1", "b2", "b3"]
            }
        ]

    Raises:
        httpx.HTTPError: If OpenAI API request fails
    """
    settings = get_settings()

    # Build the stories context for GPT-5
    stories_context = []
    for i, story in enumerate(stories[:5]):
        headline = story.get("headline", f"Story {i+1}")
        summary = story.get("rawSummary", "")
        b1 = story.get("b1", "")
        b2 = story.get("b2", "")
        b3 = story.get("b3", "")

        stories_context.append(f"""
## Story {i+1}
Headline: {headline}
Summary: {summary}
Bullet 1: {b1}
Bullet 2: {b2}
Bullet 3: {b3}
""")

    stories_text = "\n".join(stories_context)

    # System prompt for engagement question generation (EXACT n8n prompt)
    system_prompt = """For each story, generate an engagement question that invites smart discussion.

INPUT per story:
- Headline
- 3 bullet points (b1, b2, b3)

TASK:
Write one short question that invites smart discussion.
Keep the wording simple.
Do not summarize the story.
Do not ask for general opinions like "What do you think?"
The question must highlight a clear tension or choice in the story.

OUTPUT RULES:
- 1 sentence
- plain English
- 12-18 words
- framed as a this-or-that style tension
- should help readers think about impact, risk, or what happens next
- no jargon, no hype

EXAMPLES OF THE STYLE:
- "Does this change how people buy things, or does it mainly pressure the retailers?"
- "Is this a step toward daily workflow adoption, or is distribution still the real blocker?"
- "Does this speed up agents, or does it raise new risks for bigger teams?"

Return JSON array:
[
  {"order": 1, "question": "..."},
  {"order": 2, "question": "..."},
  ...
]

Return valid JSON only, no extra text."""

    # Build user prompt matching n8n format exactly
    user_prompt = "Generate engagement questions for each of the following stories:\n\n"
    for i, story in enumerate(stories[:5]):
        headline = story.get("headline", f"Story {i+1}")
        b1 = story.get("b1", "")
        b2 = story.get("b2", "")
        b3 = story.get("b3", "")
        user_prompt += f"""## Story {i+1}
Headline: {headline}
Bullet 1: {b1}
Bullet 2: {b2}
Bullet 3: {b3}

"""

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
                "response_format": {"type": "json_object"},
            }
        )
        response.raise_for_status()

    result = response.json()
    content = result.get("choices", [{}])[0].get("message", {}).get("content", "")

    if not content:
        raise ValueError("GPT-5 response missing content")

    # Parse JSON response
    import json
    try:
        # GPT-5 may return {"questions": [...]} or just [...]
        parsed = json.loads(content)
        if isinstance(parsed, dict) and "questions" in parsed:
            questions_list = parsed["questions"]
        elif isinstance(parsed, list):
            questions_list = parsed
        else:
            questions_list = list(parsed.values())[0] if parsed else []
    except json.JSONDecodeError as e:
        raise ValueError(f"Failed to parse GPT-5 JSON response: {e}")

    # Merge questions back with original story data
    result_list = []
    for i, story in enumerate(stories[:5]):
        question_data = questions_list[i] if i < len(questions_list) else {}

        result_list.append({
            "order": i + 1,
            "headline": story.get("headline", ""),
            "content": story.get("rawSummary", ""),
            "question": question_data.get("question", "What do you think?"),
            "bullets": [
                story.get("b1", ""),
                story.get("b2", ""),
                story.get("b3", ""),
            ]
        })

    return result_list


async def generate_twitter_thread_content(stories: list[dict]) -> list[dict]:
    """
    Generate complete Twitter thread content for each story.

    THREAD STRUCTURE (5 tweets per story):
    - Tweet 1: Headline (with infographic image)
    - Tweet 2: Bullet point 1 (b1)
    - Tweet 3: Bullet point 2 (b2)
    - Tweet 4: Bullet point 3 (b3)
    - Tweet 5: Engagement question

    Args:
        stories: List of story dicts with headline, rawSummary, b1, b2, b3

    Returns:
        List of thread content dicts ready for posting:
        [
            {
                "order": 1,
                "headline": "Story headline",
                "b1": "First bullet point",
                "b2": "Second bullet point",
                "b3": "Third bullet point",
                "question": "Engagement question?",
                "image_needed": True
            }
        ]
    """
    # First generate engagement questions
    stories_with_questions = await generate_engagement_questions(stories)

    # Format each story for 5-tweet thread structure
    thread_content = []
    for story in stories_with_questions:
        headline = story["headline"]
        question = story["question"]

        # Get raw bullets directly (matching n8n format - no bullet markers)
        # Strip HTML tags from Airtable content
        b1 = strip_html_tags(story["bullets"][0]) if len(story["bullets"]) > 0 else ""
        b2 = strip_html_tags(story["bullets"][1]) if len(story["bullets"]) > 1 else ""
        b3 = strip_html_tags(story["bullets"][2]) if len(story["bullets"]) > 2 else ""

        # Return structured data for 5-tweet thread
        # Each field becomes a separate tweet in the thread
        thread_content.append({
            "order": story["order"],
            "headline": headline,
            "b1": b1,
            "b2": b2,
            "b3": b3,
            "question": question,
            "image_needed": True
        })

    return thread_content
