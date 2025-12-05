# Pivot 5 Post-Scriptor Development Plan

**Project:** Multi-Platform Social Post Generation
**Status:** Phase 2 - Twitter Integration COMPLETE, Phase 3 - Cron Automation
**Updated:** November 29, 2025

---

## Completed Work

### Session 1 - Instagram/Facebook Foundation
- [x] Combined Instagram/Facebook into single platform card
- [x] Added Ayrshare publish service (`/app/services/ayrshare_pivot5.py`)
- [x] Added `/pivot5/publish/{post_id}` endpoint
- [x] Updated Recent Posts to show platform icons
- [x] Added `Pivot5PublishResponse` type to frontend

### Session 2 - Multi-Platform Support
- [x] Unified caption format (removed LinkedIn-specific hashtags)
- [x] Added `platform` parameter to `process_pivot5_carousel()`
- [x] Added platform-specific dimensions dictionary
- [x] Updated API route to pass platform parameter
- [x] Added `platform` column to `social_posts` table in Supabase

### Session 3 - Twitter/X Integration (Nov 29, 2025) ✅ COMPLETE
- [x] Created Twitter image generator (`/app/services/gemini_twitter.py`)
- [x] Created Twitter thread content generator (`/app/services/openai_twitter.py`)
- [x] Created Twitter Ayrshare service (`/app/services/ayrshare_twitter.py`)
- [x] Added `/pivot5/generate-twitter` endpoint
- [x] Added `/pivot5/publish-twitter/{post_id}` endpoint
- [x] Fixed n8n-style thread posting (single API call with `twitterOptions.thread: true`)
- [x] Fixed 280-char truncation per tweet segment
- [x] Fixed Ayrshare `scheduleDate` format (Zulu UTC with Z suffix)
- [x] Tested full E2E flow - **5/5 threads published successfully**

**Verified Twitter Thread URLs (Nov 29, 2025):**
- https://twitter.com/pivot_5ai/status/1994839894653386810
- https://twitter.com/pivot_5ai/status/1994839931252822037
- https://twitter.com/pivot_5ai/status/1994839969274216862
- https://twitter.com/pivot_5ai/status/1994840007828206025
- https://twitter.com/pivot_5ai/status/1994840047376302544

---

## Current Sprint: Cron Job Automation

### Goal
Automatically run Twitter generation + scheduling at **4:50 AM ET** every weekday, with posts scheduled to publish at **5:00, 5:15, 5:30, 5:45, 6:00 AM ET**.

### Architecture Options

#### Option A: Python Script + System Cron (Recommended)
Simple, reliable, runs on local machine or server.

**Implementation:**
1. Create standalone script: `/scripts/twitter_cron.py`
2. Add crontab entry for 4:50 AM ET weekdays
3. Log output to `/var/log/pivot5/twitter_cron.log`

```python
# /scripts/twitter_cron.py
"""
Pivot 5 Twitter Cron Job
Runs at 4:50 AM ET weekdays to generate and schedule Twitter threads.
"""
import asyncio
from datetime import datetime
from zoneinfo import ZoneInfo

from app.core.extractor_pivot5 import fetch_airtable_stories
from app.services.gemini_twitter import generate_twitter_infographic
from app.services.openai_twitter import generate_twitter_thread_content
from app.services.ayrshare_twitter import (
    upload_image_to_ayrshare,
    post_twitter_story_thread,
    get_scheduled_times,
)
from app.services.supabase import get_supabase_client

async def main():
    # ... (same logic as test_full_twitter_e2e.py but with scheduling)
    scheduled_times = get_scheduled_times(count=5)  # 5:00, 5:15, 5:30, 5:45, 6:00 AM ET
    # ... post with schedule_time parameter
```

**Crontab Entry:**
```bash
# Run at 4:50 AM ET (9:50 AM UTC) Monday-Friday
50 9 * * 1-5 cd /path/to/pivot-5-post-scriptor && /path/to/venv/bin/python scripts/twitter_cron.py >> /var/log/pivot5/twitter_cron.log 2>&1
```

#### Option B: n8n Workflow
Use existing n8n instance at `https://pulsetrade.app.n8n.cloud`.

**Pros:** Visual workflow, built-in scheduling, retry logic
**Cons:** Requires maintaining separate n8n workflow

#### Option C: FastAPI Background Task + APScheduler
Run scheduler within the FastAPI app.

**Pros:** No external cron dependency
**Cons:** Requires app to be running 24/7

---

### Implementation Plan

#### Task 1: Create Twitter Cron Script
**File:** `/scripts/twitter_cron.py`
**Status:** Ready to implement

```python
#!/usr/bin/env python3
"""
Pivot 5 Twitter Cron Job
Schedule: 4:50 AM ET weekdays (M-F)
Posts scheduled: 5:00, 5:15, 5:30, 5:45, 6:00 AM ET
"""
import asyncio
import logging
import sys
from datetime import datetime
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from zoneinfo import ZoneInfo
from app.core.extractor_pivot5 import fetch_airtable_stories
from app.services.gemini_twitter import generate_twitter_infographic
from app.services.openai_twitter import generate_twitter_thread_content
from app.services.ayrshare_twitter import (
    upload_image_to_ayrshare,
    post_twitter_story_thread,
    get_scheduled_times,
)
from app.services.supabase import get_supabase_client

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('/var/log/pivot5/twitter_cron.log')
    ]
)
logger = logging.getLogger(__name__)


async def run_twitter_cron():
    """Main cron job logic."""
    eastern = ZoneInfo("America/New_York")
    now = datetime.now(eastern)

    logger.info("=" * 60)
    logger.info(f"PIVOT 5 TWITTER CRON JOB - {now.strftime('%Y-%m-%d %H:%M:%S %Z')}")
    logger.info("=" * 60)

    try:
        # Step 1: Fetch stories from Airtable
        logger.info("Step 1: Fetching stories from Airtable...")
        airtable_data = fetch_airtable_stories(limit=5)
        stories = airtable_data["stories"]
        logger.info(f"Fetched {len(stories)} stories")

        if len(stories) < 5:
            logger.warning(f"Only {len(stories)} stories available (expected 5)")

        # Step 2: Generate thread content via GPT
        logger.info("Step 2: Generating thread content...")
        thread_content = await generate_twitter_thread_content(stories)
        logger.info(f"Generated {len(thread_content)} thread structures")

        # Step 3: Generate infographics and upload to Ayrshare
        logger.info("Step 3: Generating infographics + uploading...")
        twitter_posts = []

        for i, (story, thread) in enumerate(zip(stories, thread_content)):
            logger.info(f"  Story {i+1}/{len(stories)}: {story.get('headline', 'N/A')[:50]}...")

            try:
                # Generate infographic
                infographic_bytes = await generate_twitter_infographic(
                    story=story,
                    source_image_url=story.get("image_raw_url")
                )
                logger.info(f"    - Infographic: {len(infographic_bytes)} bytes")

                # Upload to Ayrshare
                filename = f"pivot5_twitter_{now.strftime('%Y%m%d')}_story_{i+1}.png"
                media_url = await upload_image_to_ayrshare(infographic_bytes, filename)
                logger.info(f"    - Uploaded: {media_url[:60]}...")

            except Exception as e:
                logger.error(f"    - ERROR: {e}")
                media_url = None

            twitter_posts.append({
                "order": i + 1,
                "headline": thread["headline"],
                "b1": thread["b1"],
                "b2": thread["b2"],
                "b3": thread["b3"],
                "question": thread["question"],
                "media_url": media_url,
            })

        # Step 4: Schedule posts (5:00, 5:15, 5:30, 5:45, 6:00 AM ET)
        logger.info("Step 4: Scheduling posts...")
        scheduled_times = get_scheduled_times(count=len(twitter_posts))

        results = []
        for i, (post, schedule_time) in enumerate(zip(twitter_posts, scheduled_times)):
            if not post.get("media_url"):
                logger.warning(f"  Thread {i+1}: SKIPPED (no image)")
                results.append({"success": False, "error": "No image"})
                continue

            try:
                result = await post_twitter_story_thread(
                    story_data=post,
                    media_url=post["media_url"],
                    schedule_time=schedule_time  # SCHEDULED, not immediate
                )
                results.append(result)

                if result.get("success"):
                    logger.info(f"  Thread {i+1}: SCHEDULED for {schedule_time}")
                else:
                    logger.error(f"  Thread {i+1}: FAILED - {result.get('error')}")

            except Exception as e:
                logger.error(f"  Thread {i+1}: ERROR - {e}")
                results.append({"success": False, "error": str(e)})

        # Step 5: Save to Supabase
        logger.info("Step 5: Saving to Supabase...")
        supabase = get_supabase_client()

        job_data = {
            "feed_id": None,
            "source_type": "pivot5_twitter_cron",
            "source_metadata": {
                "story_count": len(stories),
                "run_date": now.strftime("%Y-%m-%d"),
                "scheduled_times": scheduled_times,
            },
            "post_guid": f"pivot5-twitter-cron-{now.strftime('%Y%m%d')}",
            "post_title": f"Pivot 5 Twitter Cron - {now.strftime('%B %d, %Y')}",
            "status": "scheduled",
            "started_at": datetime.utcnow().isoformat(),
            "completed_at": datetime.utcnow().isoformat(),
        }

        job_result = supabase.table("processing_jobs").insert(job_data).execute()
        job_id = job_result.data[0]["id"]
        logger.info(f"  Created job: {job_id}")

        # Summary
        successful = [r for r in results if r.get("success")]
        logger.info("=" * 60)
        logger.info("SUMMARY")
        logger.info(f"  Total: {len(results)}")
        logger.info(f"  Scheduled: {len(successful)}")
        logger.info(f"  Failed: {len(results) - len(successful)}")
        logger.info("=" * 60)

        return results

    except Exception as e:
        logger.exception(f"CRON JOB FAILED: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(run_twitter_cron())
```

#### Task 2: Set Up Crontab
```bash
# Create log directory
sudo mkdir -p /var/log/pivot5
sudo chown $USER:$USER /var/log/pivot5

# Add crontab entry (4:50 AM ET = 9:50 AM UTC during EST, 8:50 AM UTC during EDT)
# Using America/New_York timezone handling in the script itself
crontab -e

# Add this line (adjust path as needed):
50 4 * * 1-5 cd /Users/patsimmons/client-coding/pivot-5-post-scriptor_11.25.25 && /Users/patsimmons/client-coding/pivot-5-post-scriptor_11.25.25/venv/bin/python scripts/twitter_cron.py >> /var/log/pivot5/twitter_cron.log 2>&1
```

#### Task 3: Environment Variables
Ensure these are available to the cron job:
- `AIRTABLE_API_KEY`
- `AIRTABLE_BASE_ID`
- `GOOGLE_API_KEY` (for Gemini)
- `OPENAI_API_KEY`
- `SUPABASE_URL`
- `SUPABASE_KEY`

**Option:** Create `/scripts/twitter_cron.sh` wrapper:
```bash
#!/bin/bash
cd /Users/patsimmons/client-coding/pivot-5-post-scriptor_11.25.25
source .env
source venv/bin/activate
python scripts/twitter_cron.py
```

#### Task 4: Monitoring & Alerts (Optional)
- Add Slack/Discord webhook for job completion notifications
- Add error alerting for failures
- Dashboard to view scheduled posts

---

## Critical Files Reference

| File | Purpose |
|------|---------|
| `/app/api/routes/pivot5.py` | API endpoints (generate-twitter, publish-twitter) |
| `/app/services/gemini_twitter.py` | Gemini 1:1 infographic generation |
| `/app/services/openai_twitter.py` | GPT thread content + engagement questions |
| `/app/services/ayrshare_twitter.py` | Ayrshare posting with thread support |
| `/app/core/extractor_pivot5.py` | Airtable story fetcher |
| `/scripts/twitter_cron.py` | **NEW** - Cron job script |

---

## CRITICAL RULES

1. **NEVER change OpenAI model from "gpt-5"** - This is intentional
2. **Twitter uses 1:1 ratio** - Not 4:5 like Instagram/Facebook
3. **Each tweet segment must be <280 chars** - Truncated before concatenating
4. **Use `twitterOptions.thread: true`** - Single API call, Ayrshare splits
5. **Ayrshare scheduleDate format:** `YYYY-MM-DDThh:mm:ssZ` (Zulu UTC)

---

## Ayrshare API Reference

### Thread Posting (Working Config)
```python
payload = {
    "post": "headline\n\nb1\n\nb2\n\nb3\n\nquestion",  # Ayrshare splits on \n\n
    "platforms": ["twitter"],
    "twitterOptions": {
        "thread": True,
        "threadNumber": False,
        "mediaUrls": [image_url, None, None, None, None]  # Image on first tweet only
    },
    "scheduleDate": "2025-11-30T10:00:00Z"  # Optional, omit for immediate
}
```

### Twitter Schedule (5 posts staggered)
| Post | Time (ET) | UTC (EST) | UTC (EDT) |
|------|-----------|-----------|-----------|
| 1 | 5:00 AM | 10:00 | 09:00 |
| 2 | 5:15 AM | 10:15 | 09:15 |
| 3 | 5:30 AM | 10:30 | 09:30 |
| 4 | 5:45 AM | 10:45 | 09:45 |
| 5 | 6:00 AM | 11:00 | 10:00 |

---

## Next Steps

1. [ ] Create `/scripts/twitter_cron.py` (Task 1 above)
2. [ ] Create wrapper script with env vars
3. [ ] Set up crontab entry
4. [ ] Test with manual run
5. [ ] Monitor first automated run
6. [ ] Add Slack notifications (optional)
