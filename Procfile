# Railway Procfile - defines process types
# Deploy multiple services on Railway

# Main API server
web: uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}

# Background job worker
worker: python -m scripts.worker

# Scheduler for periodic jobs (RSS polling)
scheduler: python -m scripts.scheduler
