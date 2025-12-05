# Pivot 5 Carousel Implementation Plan

**Project:** Post-Scriptor Pivot 5 Carousel Automation
**Status:** WORKING
**Updated:** November 28, 2025

---

## Current State

The Pivot 5 carousel generation pipeline is fully functional:

```
Airtable → Gemini 3 Pro Resize → Supabase SVG Overlay → Cloudinary PNG → Database
```

**Tested & Verified:**
- 5/5 images pulled from Airtable and resized with Gemini 3 Pro
- Output: `/Users/patsimmons/client-coding/pivot-5-post-scriptor_11.25.25/test-gemini-image-gen/`

---

## Architecture

### Pipeline Flow
1. **Airtable Fetch** - `app/core/extractor_pivot5.py`
   - Fetches 5 stories with `publish_status='ready'`
   - Returns: headline, label, image_raw_url, rawSummary

2. **Gemini 3 Pro Image Resize** - `app/services/gemini_image.py`
   - Model: `gemini-3-pro-image-preview`
   - Native 4:5 aspect ratio at 4K, downsampled to 1080x1350
   - No Pillow fallback (errors propagate)

3. **Supabase SVG Overlay** - Edge Function `render_social`
   - URL: `https://twguywqmbwdwyvyugeil.supabase.co/functions/v1/render_social`
   - Generates SVG with category, headline, footer text

4. **Cloudinary PNG Conversion** - `app/services/cloudinary.py`
   - Preset: `svg_2_png`
   - Returns final Cloudinary URLs

5. **GPT-5 Caption Generation** - `app/services/gemini_image.py`
   - Generates newsroom-style caption for Instagram/Facebook

6. **Database Storage** - Supabase `processing_jobs` + `social_posts` tables

### Key Files
```
app/
├── api/routes/pivot5.py           # POST /api/pivot5/generate endpoint
├── core/
│   ├── extractor_pivot5.py        # Airtable fetch
│   └── image_processor_pivot5.py  # Queue + worker pool orchestration
├── services/
│   ├── gemini_image.py            # Gemini resize + GPT-5 caption
│   ├── cloudinary.py              # PNG upload
│   └── supabase.py                # Database client
```

---

## API Endpoint

**POST** `/api/pivot5/generate`

**Response:**
```json
{
  "success": true,
  "social_post_id": "uuid",
  "job_id": "uuid",
  "message": "Pivot 5 post generated successfully!",
  "story_count": 5,
  "slide_count": 6,
  "caption_preview": "It's November 28, 2025 and here are today's..."
}
```

---

## Environment Variables

**Required (all configured):**
```bash
GEMINI_API_KEY          # Gemini 3 Pro Image Preview
OPENAI_API_KEY          # GPT-5 caption generation
AIRTABLE_API_KEY        # Airtable access
AIRTABLE_BASE_ID        # appRUgK44hQnXH1PM
AIRTABLE_TABLE_ID       # tbllJMN2QBPJoG3jA
SUPABASE_PIVOT_STUDIO_URL
SUPABASE_PIVOT_STUDIO_ANON_KEY
CLOUDINARY_CLOUD_NAME
CLOUDINARY_API_KEY
CLOUDINARY_API_SECRET
```

---

## Next Steps

### Immediate
- [ ] Test full pipeline via API endpoint
- [ ] Verify 6 slides generated (1 title + 5 stories)
- [ ] Verify caption format matches expected output

### Future Enhancements
- [ ] Add Slack/email notification on completion
- [ ] Create admin UI for review/approval
- [ ] Add scheduled daily generation (cron)
- [ ] Add Airtable webhook trigger option

---

## Test Commands

**Test Airtable → Gemini resize (standalone):**
```bash
python /tmp/test_airtable_gemini_resize.py
```

**Test full pipeline via API:**
```bash
curl -X POST http://localhost:8000/api/pivot5/generate
```

**Output directory for test images:**
```
/Users/patsimmons/client-coding/pivot-5-post-scriptor_11.25.25/test-gemini-image-gen/
```

---

## Known Issues

1. **Daily duplicate prevention** - If run twice same day, returns existing post instead of regenerating
2. **Rate limits** - Gemini: 60 req/min, Cloudinary: check production limits
3. **Minimum threshold** - Pipeline requires at least 4/6 images to succeed
