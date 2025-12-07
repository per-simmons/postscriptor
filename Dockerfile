# =============================================
# POSTSCRIPTOR - Production Dockerfile
# =============================================
FROM python:3.11-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PIP_NO_CACHE_DIR=1

# Set work directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    # For Pillow image processing
    libjpeg-dev \
    zlib1g-dev \
    libpng-dev \
    # For HTTP requests
    ca-certificates \
    # Cleanup
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --upgrade pip && \
    pip install -r requirements.txt

# Copy application code
COPY app/ ./app/
COPY scripts/ ./scripts/

# Create non-root user for security
RUN useradd -m -u 1000 appuser && \
    chown -R appuser:appuser /app
USER appuser

# Expose port
EXPOSE 8000

# Default command - Render requires $PORT env var
CMD uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}
