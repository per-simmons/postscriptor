-- =============================================
-- POSTSCRIPTOR DATABASE SCHEMA (Simple Version)
-- =============================================
-- For testing without Supabase Auth
-- Run this in Supabase SQL Editor

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- =============================================
-- USER PROFILES (Standalone - no auth dependency)
-- =============================================
CREATE TABLE IF NOT EXISTS user_profiles (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email TEXT,
    display_name TEXT,

    -- Ayrshare integration
    ayrshare_profile_key TEXT,
    ayrshare_profile_id TEXT,

    -- Settings
    default_carousel_style TEXT DEFAULT 'minimal',
    default_platforms TEXT[] DEFAULT ARRAY['instagram'],

    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- =============================================
-- RSS FEEDS
-- =============================================
CREATE TABLE IF NOT EXISTS rss_feeds (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES user_profiles(id) ON DELETE CASCADE,

    feed_url TEXT NOT NULL,
    feed_title TEXT,
    newsletter_url TEXT,
    platform TEXT,

    is_active BOOLEAN DEFAULT TRUE,
    last_polled_at TIMESTAMPTZ,
    last_post_guid TEXT,

    carousel_style TEXT DEFAULT 'minimal',
    max_slides INTEGER DEFAULT 10,
    default_platforms TEXT[] DEFAULT ARRAY['instagram'],
    auto_publish BOOLEAN DEFAULT FALSE,

    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(user_id, feed_url)
);

-- =============================================
-- PROCESSING JOBS
-- =============================================
CREATE TABLE IF NOT EXISTS processing_jobs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    feed_id UUID REFERENCES rss_feeds(id) ON DELETE CASCADE,

    post_guid TEXT NOT NULL,
    post_title TEXT,
    post_url TEXT,
    raw_html TEXT,

    status TEXT DEFAULT 'pending',
    error_message TEXT,
    newsletter_type TEXT,
    extracted_content JSONB,

    created_at TIMESTAMPTZ DEFAULT NOW(),
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,

    UNIQUE(feed_id, post_guid)
);

-- =============================================
-- SOCIAL POSTS
-- =============================================
CREATE TABLE IF NOT EXISTS social_posts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    job_id UUID REFERENCES processing_jobs(id) ON DELETE CASCADE,
    user_id UUID REFERENCES user_profiles(id) ON DELETE CASCADE,

    status TEXT DEFAULT 'pending_approval',
    base_slides JSONB,
    base_caption TEXT,
    base_hashtags TEXT[],

    scheduled_for TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    approved_at TIMESTAMPTZ,
    published_at TIMESTAMPTZ
);

-- =============================================
-- PLATFORM POSTS
-- =============================================
CREATE TABLE IF NOT EXISTS platform_posts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    social_post_id UUID REFERENCES social_posts(id) ON DELETE CASCADE,

    platform TEXT NOT NULL,
    is_enabled BOOLEAN DEFAULT TRUE,

    slides JSONB,
    caption TEXT,
    hashtags TEXT[],

    publish_status TEXT DEFAULT 'pending',
    error_message TEXT,
    platform_post_id TEXT,
    ayrshare_post_id TEXT,
    permalink TEXT,

    created_at TIMESTAMPTZ DEFAULT NOW(),
    published_at TIMESTAMPTZ,

    UNIQUE(social_post_id, platform)
);

-- =============================================
-- PLATFORM CONNECTIONS
-- =============================================
CREATE TABLE IF NOT EXISTS platform_connections (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES user_profiles(id) ON DELETE CASCADE,

    platform TEXT NOT NULL,
    platform_user_id TEXT,
    platform_username TEXT,
    connection_source TEXT DEFAULT 'ayrshare',
    is_active BOOLEAN DEFAULT TRUE,

    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(user_id, platform)
);

-- =============================================
-- INDEXES
-- =============================================
CREATE INDEX IF NOT EXISTS idx_rss_feeds_user ON rss_feeds(user_id);
CREATE INDEX IF NOT EXISTS idx_rss_feeds_active ON rss_feeds(is_active) WHERE is_active = TRUE;
CREATE INDEX IF NOT EXISTS idx_processing_jobs_feed ON processing_jobs(feed_id);
CREATE INDEX IF NOT EXISTS idx_processing_jobs_status ON processing_jobs(status);
CREATE INDEX IF NOT EXISTS idx_social_posts_user ON social_posts(user_id);
CREATE INDEX IF NOT EXISTS idx_social_posts_status ON social_posts(status);
CREATE INDEX IF NOT EXISTS idx_platform_posts_social ON platform_posts(social_post_id);

-- =============================================
-- CREATE A TEST USER
-- =============================================
INSERT INTO user_profiles (id, email, display_name)
VALUES (
    'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11',
    'test@postscriptor.com',
    'Test User'
) ON CONFLICT DO NOTHING;

-- =============================================
-- DONE! Tables created:
-- - user_profiles
-- - rss_feeds
-- - processing_jobs
-- - social_posts
-- - platform_posts
-- - platform_connections
-- =============================================
SELECT 'Schema created successfully!' as status;
