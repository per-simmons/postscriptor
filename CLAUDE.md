# Postscriptor - Claude Code Instructions

## CRITICAL RULES - DO NOT VIOLATE

**NEVER change the OpenAI model name from `gpt-5`.** The model is gpt-5. Do not suggest gpt-4o, gpt-4-turbo, or any other model. GPT-5 is correct.

---

## SUPABASE CONFIGURATION (IMPORTANT!)

**MCP Server:** `supa-personal` (NOT supabase-mediaco!)
**Project ID:** `twguywqmbwdwyvyugeil`
**Project Name:** Postscriptor

When running SQL or Supabase operations, ALWAYS use:
```
mcp__supa-personal__execute_sql
mcp__supa-personal__list_tables
etc.
```

With project_id: `twguywqmbwdwyvyugeil`

## Quick Commands

Delete all Pivot 5 posts (to force fresh regeneration):
```sql
-- Run with mcp__supa-personal__execute_sql, project_id="twguywqmbwdwyvyugeil"
DELETE FROM social_posts WHERE job_id IN (
  SELECT id FROM processing_jobs WHERE source_type = 'pivot5_airtable'
);
DELETE FROM processing_jobs WHERE source_type = 'pivot5_airtable';
```

## Project Overview

- **Backend:** FastAPI (Python) on port 8000
- **Frontend:** Next.js on port 3000
- **Database:** Supabase (Postgres)
- **Edge Functions:** Supabase Edge Functions (render_social)

## Key Files

- Backend API: `app/api/routes/pivot5.py`
- Image Processing: `app/core/image_processor_pivot5.py`
- Airtable Extraction: `app/core/extractor_pivot5.py`
- Frontend Page: `frontend/src/app/pivot5/page.tsx`
