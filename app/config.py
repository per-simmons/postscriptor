"""
Application configuration - loads from environment variables.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # ----- Application -----
    app_name: str = "Postscriptor"
    app_env: str = "development"
    app_debug: bool = True
    app_secret_key: str = "change-this-in-production"

    # ----- Supabase -----
    supabase_url: str
    supabase_anon_key: str
    supabase_service_role_key: str
    supabase_jwt_secret: str = ""

    # ----- Redis -----
    redis_url: str = "redis://localhost:6379"

    # ----- Gemini AI -----
    gemini_api_key: str
    image_generation_delay_seconds: float = 1.0  # Delay between image generations to avoid rate limits

    # ----- Ayrshare (Social Media API) -----
    # Handles all platforms: Instagram, TikTok, LinkedIn, Twitter, Facebook
    # Supports multi-tenant user profiles for scaling
    ayrshare_api_key: str = ""

    # ----- OpenAI (Pivot 5 image resizing + caption generation) -----
    openai_api_key: str = ""

    # ----- Airtable (Pivot 5 data source) -----
    airtable_api_key: str = ""
    airtable_base_id: str = ""
    airtable_table_id: str = ""

    # ----- Supabase Pivot Studio (Edge Functions) -----
    supabase_pivot_studio_url: str = ""
    supabase_pivot_studio_anon_key: str = ""
    supabase_edge_function_name: str = "render_social"

    # ----- Cloudinary (unsigned upload) -----
    cloudinary_url: str = ""
    cloudinary_cloud_name: str = ""
    cloudinary_upload_preset: str = ""
    cloudinary_api_key: str = ""
    cloudinary_api_secret: str = ""

    # ----- Replicate (Video Animation) -----
    replicate_api_key: str = ""

    # ----- RSS Polling -----
    rss_poll_interval_minutes: int = 5

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        # Also load .env.local if it exists (higher priority)
        extra = "ignore"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
