"""
Postscriptor - FastAPI Application Entry Point
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.api.routes import health, feeds, jobs, posts, platforms, pivot5, video, logs, auth


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan - startup and shutdown events."""
    # Startup
    settings = get_settings()
    print(f"🚀 Starting {settings.app_name} in {settings.app_env} mode")

    # Initialize scheduler for RSS polling (only if not in test mode)
    if settings.app_env != "test":
        from app.jobs.scheduler import init_scheduler
        init_scheduler()

    yield

    # Shutdown
    print(f"👋 Shutting down {settings.app_name}")


# Create FastAPI app
app = FastAPI(
    title="Postscriptor",
    description="Convert newsletters to social media carousel posts",
    version="2.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health.router, tags=["Health"])
app.include_router(feeds.router, prefix="/feeds", tags=["RSS Feeds"])
app.include_router(jobs.router, prefix="/jobs", tags=["Processing Jobs"])
app.include_router(posts.router, prefix="/posts", tags=["Social Posts"])
app.include_router(platforms.router, prefix="/platforms", tags=["Platform Connections"])
app.include_router(pivot5.router, prefix="/pivot5", tags=["Pivot 5"])
app.include_router(video.router, prefix="/video", tags=["Video"])
app.include_router(logs.router, prefix="/logs", tags=["Execution Logs"])
app.include_router(auth.router, prefix="/auth", tags=["Authentication"])


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "Postscriptor",
        "version": "2.0.0",
        "status": "running",
        "docs": "/docs"
    }
