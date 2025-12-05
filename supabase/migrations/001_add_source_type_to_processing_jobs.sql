-- =============================================
-- Migration: Add source_type and source_metadata to processing_jobs
-- Purpose: Support multiple content sources (RSS feeds + Pivot 5 Airtable)
-- Date: 2025-11-28
-- =============================================

-- Step 1: Add source_type column (discriminator for job source)
-- Default to 'rss' for backward compatibility with existing jobs
ALTER TABLE processing_jobs
ADD COLUMN IF NOT EXISTS source_type TEXT DEFAULT 'rss' CHECK (source_type IN ('rss', 'pivot5_airtable'));

-- Step 2: Add source_metadata column for source-specific data
-- For RSS: can store feed_id reference
-- For Pivot 5: will store airtable_record_id, airtable_table_id, etc.
ALTER TABLE processing_jobs
ADD COLUMN IF NOT EXISTS source_metadata JSONB DEFAULT '{}'::jsonb;

-- Step 3: Make feed_id nullable (Pivot 5 jobs won't have a feed_id)
-- Drop existing foreign key constraint
ALTER TABLE processing_jobs
DROP CONSTRAINT IF EXISTS processing_jobs_feed_id_fkey;

-- Make column nullable
ALTER TABLE processing_jobs
ALTER COLUMN feed_id DROP NOT NULL;

-- Re-add foreign key constraint with nullable support
ALTER TABLE processing_jobs
ADD CONSTRAINT processing_jobs_feed_id_fkey
FOREIGN KEY (feed_id) REFERENCES rss_feeds(id) ON DELETE CASCADE;

-- Step 4: Update unique constraint to allow multiple Pivot 5 jobs with same guid
-- (Airtable records may get processed multiple times)
-- Drop existing unique constraint
ALTER TABLE processing_jobs
DROP CONSTRAINT IF EXISTS processing_jobs_feed_id_post_guid_key;

-- Add new partial unique constraint (only enforce for RSS jobs)
CREATE UNIQUE INDEX IF NOT EXISTS processing_jobs_rss_unique
ON processing_jobs (feed_id, post_guid)
WHERE source_type = 'rss' AND feed_id IS NOT NULL;

-- Step 5: Backfill existing rows to have source_type = 'rss'
UPDATE processing_jobs
SET source_type = 'rss',
    source_metadata = jsonb_build_object('feed_id', feed_id::text)
WHERE source_type IS NULL OR source_type = 'rss';

-- Step 6: Add index on source_type for efficient queries
CREATE INDEX IF NOT EXISTS idx_processing_jobs_source_type
ON processing_jobs (source_type);

-- Step 7: Add comment for documentation
COMMENT ON COLUMN processing_jobs.source_type IS 'Source of the job: rss (newsletter feeds) or pivot5_airtable (Pivot 5 Airtable records)';
COMMENT ON COLUMN processing_jobs.source_metadata IS 'Source-specific metadata (JSONB): For RSS: {feed_id}. For Pivot 5: {airtable_record_id, airtable_table_id, story_data}';
