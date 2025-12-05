# Pivot 5 Cron Job Setup Plan

**Created:** November 29, 2025 @ 1:52 PM ET
**Status:** Planning

---

## Overview

Automate daily social media posting for Pivot 5 across four platforms with staggered cron jobs:

| Platform | Cron Time (ET) | Script | Status |
|----------|----------------|--------|--------|
| Facebook/Instagram | 4:35 AM | `scripts/fb_ig_cron.py` | Pending |
| LinkedIn | 4:45 AM | `scripts/linkedin_cron.py` | Pending |
| Twitter/X | 4:50 AM | `scripts/twitter_cron.py` | Pending |
| **Video Shorts** | **5:05 AM** | `scripts/video_cron.py` | **Pending** |

**Notes:**
- Twitter implementation details are in `Twitter-Addition-11-29-25.md`
- **Video/Animated Image implementation details are in `Social-Video-Automation-Animated-Image-Migration-11-29-25-200pm.md`**

---

## Cron Schedule (Weekdays M-F)

```
# Pivot 5 Social Media Automation
# All times in Eastern Time (America/New_York)

# 4:35 AM ET - Facebook/Instagram carousel generation + scheduling
35 4 * * 1-5 /path/to/scripts/fb_ig_cron.sh >> /var/log/pivot5/fb_ig_cron.log 2>&1

# 4:45 AM ET - LinkedIn carousel generation + scheduling
45 4 * * 1-5 /path/to/scripts/linkedin_cron.sh >> /var/log/pivot5/linkedin_cron.log 2>&1

# 4:50 AM ET - Twitter thread generation + scheduling
50 4 * * 1-5 /path/to/scripts/twitter_cron.sh >> /var/log/pivot5/twitter_cron.log 2>&1

# 5:05 AM ET - Video Shorts (Animated Images) generation + scheduling
5 5 * * 1-5 /path/to/scripts/video_cron.sh >> /var/log/pivot5/video_cron.log 2>&1
```

---

## Platform 1: Facebook/Instagram

### Schedule
- **Cron runs:** 4:35 AM ET
- **Posts publish:** 5:00 AM ET (single carousel post to both platforms)

### Workflow
1. Fetch 5 stories from Airtable (`publish_status='ready'`)
2. Generate 6-slide carousel via Gemini (4:5 ratio, 1080x1350)
3. Upload images to Cloudinary
4. Schedule carousel via Ayrshare to Facebook + Instagram
5. Update Airtable status to `posted_fb_ig`
6. Log results to Supabase

### Script: `/scripts/fb_ig_cron.py`

```python
#!/usr/bin/env python3
"""
Pivot 5 Facebook/Instagram Cron Job
Schedule: 4:35 AM ET weekdays (M-F)
Posts scheduled: 5:00 AM ET (carousel to FB + IG)
"""
import asyncio
import logging
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from zoneinfo import ZoneInfo
from app.core.extractor_pivot5 import fetch_airtable_stories
from app.core.image_processor_pivot5 import process_pivot5_carousel
from app.services.ayrshare_pivot5 import publish_pivot5_carousel
from app.services.supabase import get_supabase_client

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
)
logger = logging.getLogger(__name__)


async def run_fb_ig_cron():
    """Generate and schedule Facebook/Instagram carousel."""
    eastern = ZoneInfo("America/New_York")
    now = datetime.now(eastern)

    logger.info("=" * 60)
    logger.info(f"PIVOT 5 FB/IG CRON - {now.strftime('%Y-%m-%d %H:%M:%S %Z')}")
    logger.info("=" * 60)

    try:
        # Step 1: Fetch stories
        logger.info("Step 1: Fetching stories from Airtable...")
        airtable_data = fetch_airtable_stories(limit=5)
        stories = airtable_data["stories"]
        logger.info(f"Fetched {len(stories)} stories")

        # Step 2: Generate carousel (4:5 ratio for FB/IG)
        logger.info("Step 2: Generating carousel images...")
        result = await process_pivot5_carousel(
            stories=stories,
            platform="instagram"  # Uses 4:5 ratio (1080x1350)
        )
        logger.info(f"Generated {len(result.get('slides', []))} slides")

        # Step 3: Schedule for 5:00 AM ET
        schedule_time = now.replace(hour=5, minute=0, second=0, microsecond=0)
        if schedule_time <= now:
            schedule_time += timedelta(days=1)

        schedule_utc = schedule_time.astimezone(ZoneInfo("UTC"))
        schedule_str = schedule_utc.strftime("%Y-%m-%dT%H:%M:%SZ")

        logger.info(f"Step 3: Scheduling for {schedule_str}...")

        # Step 4: Publish via Ayrshare
        publish_result = await publish_pivot5_carousel(
            slides=result["slides"],
            caption=result["caption"],
            platforms=["facebook", "instagram"],
            schedule_time=schedule_str
        )

        logger.info(f"Scheduled successfully: {publish_result.get('id')}")

        # Step 5: Save to Supabase
        supabase = get_supabase_client()
        job_data = {
            "source_type": "pivot5_fb_ig_cron",
            "post_guid": f"pivot5-fb-ig-cron-{now.strftime('%Y%m%d')}",
            "post_title": f"Pivot 5 FB/IG Cron - {now.strftime('%B %d, %Y')}",
            "status": "scheduled",
            "source_metadata": {
                "scheduled_time": schedule_str,
                "platforms": ["facebook", "instagram"],
            },
        }
        supabase.table("processing_jobs").insert(job_data).execute()

        logger.info("=" * 60)
        logger.info("SUCCESS - FB/IG carousel scheduled")
        logger.info("=" * 60)

        return publish_result

    except Exception as e:
        logger.exception(f"CRON JOB FAILED: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(run_fb_ig_cron())
```

---

## Platform 2: LinkedIn

### Schedule
- **Cron runs:** 4:45 AM ET
- **Posts publish:** 5:00 AM ET (single carousel post)

### Workflow
1. Fetch 5 stories from Airtable (`publish_status='ready'`)
2. Generate 6-slide carousel via Gemini (1.91:1 ratio, 1200x627)
3. Upload images to Cloudinary
4. Schedule carousel via Ayrshare to LinkedIn
5. Update Airtable status to `posted_linkedin`
6. Log results to Supabase

### Script: `/scripts/linkedin_cron.py`

```python
#!/usr/bin/env python3
"""
Pivot 5 LinkedIn Cron Job
Schedule: 4:45 AM ET weekdays (M-F)
Posts scheduled: 5:00 AM ET (carousel to LinkedIn)
"""
import asyncio
import logging
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from zoneinfo import ZoneInfo
from app.core.extractor_pivot5 import fetch_airtable_stories
from app.core.image_processor_pivot5 import process_pivot5_carousel
from app.services.ayrshare_pivot5 import publish_pivot5_carousel
from app.services.supabase import get_supabase_client

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
)
logger = logging.getLogger(__name__)


async def run_linkedin_cron():
    """Generate and schedule LinkedIn carousel."""
    eastern = ZoneInfo("America/New_York")
    now = datetime.now(eastern)

    logger.info("=" * 60)
    logger.info(f"PIVOT 5 LINKEDIN CRON - {now.strftime('%Y-%m-%d %H:%M:%S %Z')}")
    logger.info("=" * 60)

    try:
        # Step 1: Fetch stories
        logger.info("Step 1: Fetching stories from Airtable...")
        airtable_data = fetch_airtable_stories(limit=5)
        stories = airtable_data["stories"]
        logger.info(f"Fetched {len(stories)} stories")

        # Step 2: Generate carousel (1.91:1 ratio for LinkedIn)
        logger.info("Step 2: Generating carousel images...")
        result = await process_pivot5_carousel(
            stories=stories,
            platform="linkedin"  # Uses 1.91:1 ratio (1200x627)
        )
        logger.info(f"Generated {len(result.get('slides', []))} slides")

        # Step 3: Schedule for 5:00 AM ET
        schedule_time = now.replace(hour=5, minute=0, second=0, microsecond=0)
        if schedule_time <= now:
            schedule_time += timedelta(days=1)

        schedule_utc = schedule_time.astimezone(ZoneInfo("UTC"))
        schedule_str = schedule_utc.strftime("%Y-%m-%dT%H:%M:%SZ")

        logger.info(f"Step 3: Scheduling for {schedule_str}...")

        # Step 4: Publish via Ayrshare
        publish_result = await publish_pivot5_carousel(
            slides=result["slides"],
            caption=result["caption"],
            platforms=["linkedin"],
            schedule_time=schedule_str
        )

        logger.info(f"Scheduled successfully: {publish_result.get('id')}")

        # Step 5: Save to Supabase
        supabase = get_supabase_client()
        job_data = {
            "source_type": "pivot5_linkedin_cron",
            "post_guid": f"pivot5-linkedin-cron-{now.strftime('%Y%m%d')}",
            "post_title": f"Pivot 5 LinkedIn Cron - {now.strftime('%B %d, %Y')}",
            "status": "scheduled",
            "source_metadata": {
                "scheduled_time": schedule_str,
                "platforms": ["linkedin"],
            },
        }
        supabase.table("processing_jobs").insert(job_data).execute()

        logger.info("=" * 60)
        logger.info("SUCCESS - LinkedIn carousel scheduled")
        logger.info("=" * 60)

        return publish_result

    except Exception as e:
        logger.exception(f"CRON JOB FAILED: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(run_linkedin_cron())
```

---

## Platform 3: Twitter/X

### Schedule
- **Cron runs:** 4:50 AM ET
- **Posts publish:** 5:00, 5:15, 5:30, 5:45, 6:00 AM ET (5 threads, staggered)

**See:** `Twitter-Addition-11-29-25.md` for full implementation details.

**Status:** Still outstanding - script needs to be created.

---

## Platform 4: Video Shorts (Animated Images)

### Schedule
- **Cron runs:** 5:05 AM ET
- **Videos publish:** 6:00, 6:15, 6:30, 6:45, 7:00 AM ET (5 videos, staggered)

### Workflow
1. Fetch 5 stories from Airtable (`publish_status='ready'`)
2. Generate 9:16 infographic images via Gemini (1080x1920)
3. Animate each image via Kling 2.5 Turbo Pro (Replicate API)
4. Stitch 5 animated clips into single video via Replicate
5. Add background music via Cloudinary
6. Schedule video via Ayrshare to YouTube Shorts, TikTok, Instagram Reels
7. Log results to Supabase

### Script: `/scripts/video_cron.py`

**See:** `Social-Video-Automation-Animated-Image-Migration-11-29-25-200pm.md` for full implementation details.

**Key simplification:** Uses `replicate.run()` which handles all polling internally - no prediction ID management needed.

**Status:** Pending - script and Python services need to be created.

---

## Wrapper Scripts

Each Python script needs a bash wrapper to handle environment variables:

### `/scripts/fb_ig_cron.sh`
```bash
#!/bin/bash
cd /Users/patsimmons/client-coding/pivot-5-post-scriptor_11.25.25
source .env
source venv/bin/activate
python scripts/fb_ig_cron.py
```

### `/scripts/linkedin_cron.sh`
```bash
#!/bin/bash
cd /Users/patsimmons/client-coding/pivot-5-post-scriptor_11.25.25
source .env
source venv/bin/activate
python scripts/linkedin_cron.py
```

### `/scripts/twitter_cron.sh`
```bash
#!/bin/bash
cd /Users/patsimmons/client-coding/pivot-5-post-scriptor_11.25.25
source .env
source venv/bin/activate
python scripts/twitter_cron.py
```

### `/scripts/video_cron.sh`
```bash
#!/bin/bash
cd /Users/patsimmons/client-coding/pivot-5-post-scriptor_11.25.25
source .env
source venv/bin/activate
python scripts/video_cron.py
```

---

## Environment Variables Required

All cron jobs need access to:

```bash
# Airtable
AIRTABLE_API_KEY=xxx
AIRTABLE_BASE_ID=xxx

# AI Services
GOOGLE_API_KEY=xxx      # Gemini
OPENAI_API_KEY=xxx      # GPT-5

# Storage
CLOUDINARY_URL=xxx      # For FB/IG/LinkedIn images + video music overlay
# (Twitter uses Ayrshare direct upload)

# Video Generation (Replicate)
REPLICATE_API_TOKEN=xxx # For Kling 2.5 animated images

# Database
SUPABASE_URL=xxx
SUPABASE_KEY=xxx

# Publishing
AYRSHARE_API_KEY=xxx    # 8D5519F6-16DF4E8C-B8C0D554-E0B72E76
```

---

## Log Files

```bash
# Create log directory
sudo mkdir -p /var/log/pivot5
sudo chown $USER:$USER /var/log/pivot5

# Log locations:
/var/log/pivot5/fb_ig_cron.log
/var/log/pivot5/linkedin_cron.log
/var/log/pivot5/twitter_cron.log
/var/log/pivot5/video_cron.log
```

---

## Crontab Setup

```bash
# Edit crontab
crontab -e

# Add these lines (adjust paths):
35 4 * * 1-5 /Users/patsimmons/client-coding/pivot-5-post-scriptor_11.25.25/scripts/fb_ig_cron.sh >> /var/log/pivot5/fb_ig_cron.log 2>&1
45 4 * * 1-5 /Users/patsimmons/client-coding/pivot-5-post-scriptor_11.25.25/scripts/linkedin_cron.sh >> /var/log/pivot5/linkedin_cron.log 2>&1
50 4 * * 1-5 /Users/patsimmons/client-coding/pivot-5-post-scriptor_11.25.25/scripts/twitter_cron.sh >> /var/log/pivot5/twitter_cron.log 2>&1
5 5 * * 1-5 /Users/patsimmons/client-coding/pivot-5-post-scriptor_11.25.25/scripts/video_cron.sh >> /var/log/pivot5/video_cron.log 2>&1
```

---

## Outstanding Tasks

- [ ] Create `/scripts/fb_ig_cron.py`
- [ ] Create `/scripts/linkedin_cron.py`
- [ ] Create `/scripts/twitter_cron.py` (see `Twitter-Addition-11-29-25.md`)
- [ ] Create `/scripts/video_cron.py` (see `Social-Video-Automation-Animated-Image-Migration-11-29-25-200pm.md`)
- [ ] Create Python services for video pipeline (`app/services/replicate_video.py`)
- [ ] Create wrapper shell scripts
- [ ] Set up log directory
- [ ] Configure crontab
- [ ] Test each script manually
- [ ] Monitor first automated runs
- [ ] Add error alerting (Slack/Discord webhook)

---

## Timeline Summary

| Time (ET) | Event |
|-----------|-------|
| 4:35 AM | FB/IG cron runs, generates carousel, schedules for 5:00 AM |
| 4:45 AM | LinkedIn cron runs, generates carousel, schedules for 5:00 AM |
| 4:50 AM | Twitter cron runs, generates 5 threads, schedules staggered |
| 5:00 AM | FB/IG carousel publishes |
| 5:00 AM | LinkedIn carousel publishes |
| 5:00 AM | Twitter thread 1 publishes |
| 5:05 AM | Video cron runs, generates animated images, schedules staggered |
| 5:15 AM | Twitter thread 2 publishes |
| 5:30 AM | Twitter thread 3 publishes |
| 5:45 AM | Twitter thread 4 publishes |
| 6:00 AM | Twitter thread 5 publishes |
| 6:00 AM | Video Short 1 publishes (YouTube Shorts, TikTok, IG Reels) |
| 6:15 AM | Video Short 2 publishes |
| 6:30 AM | Video Short 3 publishes |
| 6:45 AM | Video Short 4 publishes |
| 7:00 AM | Video Short 5 publishes |
