-- =============================================
-- POSTSCRIPTOR DATABASE SCHEMA
-- =============================================
-- Run this in Supabase SQL Editor to set up all tables
-- Project: https://twguywqmbwdwyvyugeil.supabase.co

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- =============================================
-- USER PROFILES
-- =============================================
-- Core user table (extends Supabase Auth)
CREATE TABLE IF NOT EXISTS user_profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    email TEXT,
    display_name TEXT,
    avatar_url TEXT,

    -- Ayrshare integration (for multi-tenant social publishing)
    ayrshare_profile_key TEXT,
    ayrshare_profile_id TEXT,

    -- Settings
    default_carousel_style TEXT DEFAULT 'minimal',
    default_platforms TEXT[] DEFAULT ARRAY['instagram'],
    timezone TEXT DEFAULT 'UTC',

    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- =============================================
-- RSS FEEDS
-- =============================================
-- Newsletter feeds to monitor
CREATE TABLE IF NOT EXISTS rss_feeds (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES user_profiles(id) ON DELETE CASCADE,

    -- Feed info
    feed_url TEXT NOT NULL,
    feed_title TEXT,
    newsletter_url TEXT,  -- Original newsletter URL (e.g., beehiiv.com/newsletter)
    platform TEXT,        -- ghost, substack, beehiiv, etc.

    -- Polling state
    is_active BOOLEAN DEFAULT TRUE,
    last_polled_at TIMESTAMPTZ,
    last_post_guid TEXT,  -- GUID of last processed post

    -- Default settings for this feed
    carousel_style TEXT DEFAULT 'minimal',
    max_slides INTEGER DEFAULT 10,
    default_platforms TEXT[] DEFAULT ARRAY['instagram'],
    auto_publish BOOLEAN DEFAULT FALSE,  -- If true, publish without approval

    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(user_id, feed_url)
);

-- =============================================
-- PROCESSING JOBS
-- =============================================
-- Background job tracking for newsletter processing
CREATE TABLE IF NOT EXISTS processing_jobs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    feed_id UUID REFERENCES rss_feeds(id) ON DELETE CASCADE,

    -- Post info from RSS
    post_guid TEXT NOT NULL,
    post_title TEXT,
    post_url TEXT,
    raw_html TEXT,  -- Original HTML content

    -- Processing state
    status TEXT DEFAULT 'pending',  -- pending, processing, completed, failed
    error_message TEXT,

    -- AI extraction results
    newsletter_type TEXT,
    extracted_content JSONB,  -- Full AI extraction result

    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,

    UNIQUE(feed_id, post_guid)
);

-- =============================================
-- SOCIAL POSTS
-- =============================================
-- Main social post (before platform-specific adaptation)
CREATE TABLE IF NOT EXISTS social_posts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    job_id UUID REFERENCES processing_jobs(id) ON DELETE CASCADE,
    user_id UUID REFERENCES user_profiles(id) ON DELETE CASCADE,

    -- Status
    status TEXT DEFAULT 'pending_approval',  -- pending_approval, approved, published, partially_published, failed

    -- Base content (before platform adaptation)
    base_slides JSONB,      -- Array of slide objects
    base_caption TEXT,
    base_hashtags TEXT[],

    -- Scheduling
    scheduled_for TIMESTAMPTZ,

    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    approved_at TIMESTAMPTZ,
    published_at TIMESTAMPTZ
);

-- =============================================
-- PLATFORM POSTS
-- =============================================
-- Platform-specific versions of a social post
CREATE TABLE IF NOT EXISTS platform_posts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    social_post_id UUID REFERENCES social_posts(id) ON DELETE CASCADE,

    -- Platform
    platform TEXT NOT NULL,  -- instagram, tiktok, linkedin, twitter, facebook
    is_enabled BOOLEAN DEFAULT TRUE,

    -- Platform-specific content (can override base)
    slides JSONB,
    caption TEXT,
    hashtags TEXT[],

    -- Publishing state
    publish_status TEXT DEFAULT 'pending',  -- pending, publishing, published, failed
    error_message TEXT,

    -- Platform response
    platform_post_id TEXT,   -- ID from the platform
    ayrshare_post_id TEXT,   -- ID from Ayrshare
    permalink TEXT,          -- URL to published post

    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    published_at TIMESTAMPTZ,

    UNIQUE(social_post_id, platform)
);

-- =============================================
-- PLATFORM CONNECTIONS
-- =============================================
-- Track which platforms users have connected
CREATE TABLE IF NOT EXISTS platform_connections (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES user_profiles(id) ON DELETE CASCADE,

    platform TEXT NOT NULL,
    platform_user_id TEXT,
    platform_username TEXT,

    -- Connection via Ayrshare (we don't store tokens)
    connection_source TEXT DEFAULT 'ayrshare',
    is_active BOOLEAN DEFAULT TRUE,

    -- For legacy/direct connections (deprecated)
    access_token TEXT,
    refresh_token TEXT,
    expires_at TIMESTAMPTZ,

    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(user_id, platform)
);

-- =============================================
-- CAROUSEL TEMPLATES (Future)
-- =============================================
-- Saved carousel style templates
CREATE TABLE IF NOT EXISTS carousel_templates (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES user_profiles(id) ON DELETE CASCADE,

    name TEXT NOT NULL,
    is_default BOOLEAN DEFAULT FALSE,

    -- Style settings
    background_color TEXT DEFAULT '#ffffff',
    text_color TEXT DEFAULT '#1a1a1a',
    accent_color TEXT DEFAULT '#0066cc',
    font_style TEXT DEFAULT 'clean',
    show_branding BOOLEAN DEFAULT FALSE,

    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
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
CREATE INDEX IF NOT EXISTS idx_platform_connections_user ON platform_connections(user_id);

-- =============================================
-- ROW LEVEL SECURITY (RLS)
-- =============================================
-- Enable RLS on all tables
ALTER TABLE user_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE rss_feeds ENABLE ROW LEVEL SECURITY;
ALTER TABLE processing_jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE social_posts ENABLE ROW LEVEL SECURITY;
ALTER TABLE platform_posts ENABLE ROW LEVEL SECURITY;
ALTER TABLE platform_connections ENABLE ROW LEVEL SECURITY;
ALTER TABLE carousel_templates ENABLE ROW LEVEL SECURITY;

-- User profiles: users can only see/edit their own
CREATE POLICY "Users can view own profile"
    ON user_profiles FOR SELECT
    USING (auth.uid() = id);

CREATE POLICY "Users can update own profile"
    ON user_profiles FOR UPDATE
    USING (auth.uid() = id);

-- RSS feeds: users can only manage their own feeds
CREATE POLICY "Users can view own feeds"
    ON rss_feeds FOR SELECT
    USING (auth.uid() = user_id);

CREATE POLICY "Users can create own feeds"
    ON rss_feeds FOR INSERT
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update own feeds"
    ON rss_feeds FOR UPDATE
    USING (auth.uid() = user_id);

CREATE POLICY "Users can delete own feeds"
    ON rss_feeds FOR DELETE
    USING (auth.uid() = user_id);

-- Processing jobs: users can view jobs from their feeds
CREATE POLICY "Users can view own jobs"
    ON processing_jobs FOR SELECT
    USING (
        feed_id IN (
            SELECT id FROM rss_feeds WHERE user_id = auth.uid()
        )
    );

-- Social posts: users can manage their own posts
CREATE POLICY "Users can view own posts"
    ON social_posts FOR SELECT
    USING (auth.uid() = user_id);

CREATE POLICY "Users can update own posts"
    ON social_posts FOR UPDATE
    USING (auth.uid() = user_id);

-- Platform posts: users can manage posts from their social posts
CREATE POLICY "Users can view own platform posts"
    ON platform_posts FOR SELECT
    USING (
        social_post_id IN (
            SELECT id FROM social_posts WHERE user_id = auth.uid()
        )
    );

CREATE POLICY "Users can update own platform posts"
    ON platform_posts FOR UPDATE
    USING (
        social_post_id IN (
            SELECT id FROM social_posts WHERE user_id = auth.uid()
        )
    );

-- Platform connections: users can manage their own connections
CREATE POLICY "Users can view own connections"
    ON platform_connections FOR SELECT
    USING (auth.uid() = user_id);

CREATE POLICY "Users can manage own connections"
    ON platform_connections FOR ALL
    USING (auth.uid() = user_id);

-- Carousel templates: users can manage their own templates
CREATE POLICY "Users can manage own templates"
    ON carousel_templates FOR ALL
    USING (auth.uid() = user_id);

-- =============================================
-- SERVICE ROLE BYPASS
-- =============================================
-- Allow service role to bypass RLS for background jobs
-- (Service role key is used by backend workers)

-- Processing jobs: service can insert/update
CREATE POLICY "Service can manage all jobs"
    ON processing_jobs FOR ALL
    USING (auth.role() = 'service_role');

-- Social posts: service can insert/update
CREATE POLICY "Service can manage all social posts"
    ON social_posts FOR ALL
    USING (auth.role() = 'service_role');

-- Platform posts: service can insert/update
CREATE POLICY "Service can manage all platform posts"
    ON platform_posts FOR ALL
    USING (auth.role() = 'service_role');

-- RSS feeds: service needs to read for polling
CREATE POLICY "Service can read all feeds"
    ON rss_feeds FOR SELECT
    USING (auth.role() = 'service_role');

CREATE POLICY "Service can update feeds"
    ON rss_feeds FOR UPDATE
    USING (auth.role() = 'service_role');

-- User profiles: service needs to read for Ayrshare keys
CREATE POLICY "Service can read all profiles"
    ON user_profiles FOR SELECT
    USING (auth.role() = 'service_role');

CREATE POLICY "Service can update profiles"
    ON user_profiles FOR UPDATE
    USING (auth.role() = 'service_role');

-- Platform connections: service needs to read
CREATE POLICY "Service can read all connections"
    ON platform_connections FOR SELECT
    USING (auth.role() = 'service_role');

-- =============================================
-- TRIGGERS
-- =============================================
-- Auto-update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_user_profiles_updated_at
    BEFORE UPDATE ON user_profiles
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

CREATE TRIGGER update_rss_feeds_updated_at
    BEFORE UPDATE ON rss_feeds
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

CREATE TRIGGER update_social_posts_updated_at
    BEFORE UPDATE ON social_posts
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

CREATE TRIGGER update_platform_connections_updated_at
    BEFORE UPDATE ON platform_connections
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

CREATE TRIGGER update_carousel_templates_updated_at
    BEFORE UPDATE ON carousel_templates
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

-- =============================================
-- AUTO-CREATE USER PROFILE ON SIGNUP
-- =============================================
CREATE OR REPLACE FUNCTION handle_new_user()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO user_profiles (id, email)
    VALUES (NEW.id, NEW.email);
    RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Trigger on auth.users
CREATE OR REPLACE TRIGGER on_auth_user_created
    AFTER INSERT ON auth.users
    FOR EACH ROW EXECUTE FUNCTION handle_new_user();

-- =============================================
-- DONE!
-- =============================================
-- Schema is ready. Tables created:
-- - user_profiles
-- - rss_feeds
-- - processing_jobs
-- - social_posts
-- - platform_posts
-- - platform_connections
-- - carousel_templates
