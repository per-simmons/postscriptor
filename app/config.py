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

    # ----- Ayrshare (Social Media API) -----
    # Handles all platforms: Instagram, TikTok, LinkedIn, Twitter, Facebook
    # Supports multi-tenant user profiles for scaling
    ayrshare_api_key: str = ""

    # ----- Cloudinary -----
    cloudinary_url: str = ""
    cloudinary_cloud_name: str = ""
    cloudinary_api_key: str = ""
    cloudinary_api_secret: str = ""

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
