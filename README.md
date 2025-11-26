# Postscriptor

Convert newsletters to social media carousel posts automatically using AI.

## Architecture

- **Frontend**: Next.js 16 with shadcn/ui (amber-minimal theme)
- **Backend**: FastAPI with RQ (Redis Queue) for background jobs
- **Database**: Supabase (PostgreSQL)
- **AI**: Google Gemini 2.0 Flash for content extraction
- **Social Publishing**: Ayrshare API (Instagram, LinkedIn, TikTok, Twitter, Facebook)
- **Image Hosting**: Cloudinary

## Deploy to Render

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy)

### Services Deployed

| Service | Type | Description |
|---------|------|-------------|
| `postscriptor-api` | Web Service | FastAPI backend |
| `postscriptor-frontend` | Web Service | Next.js frontend |
| `postscriptor-worker` | Background Worker | RQ job processor |
| `postscriptor-redis` | Redis | Job queue |
| `postscriptor-poller` | Cron Job | RSS feed poller (every 5 min) |

### Required Environment Variables

Set these in Render Dashboard for each service:

```
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your-anon-key
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key
GEMINI_API_KEY=your-gemini-api-key
AYRSHARE_API_KEY=your-ayrshare-api-key
CLOUDINARY_URL=cloudinary://API_KEY:API_SECRET@CLOUD_NAME
```

## Local Development

### Prerequisites

- Python 3.11+
- Node.js 18+
- Redis running locally
- Supabase project

### Backend

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy environment variables
cp .env.example .env
# Edit .env with your values

# Run API server
uvicorn app.main:app --reload

# In another terminal, run worker
rq worker --url redis://localhost:6379 high default low
```

### Frontend

```bash
cd frontend

# Install dependencies
npm install

# Run dev server
npm run dev
```

## How It Works

1. **User adds newsletter URL** → RSS feed is discovered automatically
2. **Feed is polled every 5 minutes** → New articles detected
3. **AI extracts content** → Gemini 2.0 Flash identifies key points, quotes, sections
4. **Images are processed** → Downloaded, cropped to 1080x1350 for carousel
5. **Carousel slides generated** → Title, content, quote, CTA slides created
6. **User approves posts** → Edit captions, hashtags, select platforms
7. **Published via Ayrshare** → One API for all social platforms

## Project Structure

```
├── app/                    # FastAPI backend
│   ├── api/routes/         # API endpoints
│   ├── core/               # Business logic
│   ├── jobs/               # RQ background tasks
│   └── services/           # External service clients
├── frontend/               # Next.js frontend
│   ├── src/app/            # Pages
│   ├── src/components/     # UI components
│   └── src/lib/            # Utilities
├── scripts/                # CLI scripts
├── render.yaml             # Render deployment blueprint
├── Dockerfile              # API container
├── Dockerfile.worker       # Worker container
└── Dockerfile.cron         # Cron job container
```

## License

MIT
