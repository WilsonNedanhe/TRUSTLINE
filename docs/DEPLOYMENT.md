# TrustLine — Deployment Guide

## Overview

TrustLine deploys as a single Docker container. FastAPI serves both the
compiled React frontend and the API, so no separate web server is
required.

## Quick start (local Docker)

```bash
# 1. Build the image
docker build -t trustline:rc1 .

# 2. Run with your credentials
docker run -p 8000:8000 \
  -e CAIMEX_API_KEY=sk-...your_key... \
  -e APP_ENV=production \
  -e CORS_ORIGINS=http://localhost:8000 \
  trustline:rc1

# 3. Open http://localhost:8000
```

## Render deployment

1. Push the repository to GitHub (ensure `.env` is in `.gitignore`).
2. Create a new Render **Web Service** using **Dockerfile**.
3. Add required environment variables from the Render dashboard:

| Variable | Required | Default | Notes |
|---|---|---|---|
| `CAIMEX_API_KEY` | Yes | — | Never commit |
| `CAIMEX_BASE_URL` | No | `https://api.caimex.ai/v1` | |
| `CAIMEX_MODEL` | No | `caimex/auto` | |
| `CAIMEX_TIMEOUT` | No | `30` | seconds |
| `CAIMEX_MAX_RETRIES` | No | `2` | |
| `APP_ENV` | Yes | `development` | Set to `production` |
| `APP_DEBUG` | No | `false` | Must be `false` in prod |
| `LOG_LEVEL` | No | `INFO` | Use `WARNING` in prod |
| `RATE_LIMIT_RPM` | No | `10` | Per-client per-minute |
| `RATE_LIMIT_GLOBAL_RPM` | No | `100` | |
| `RATE_LIMIT_CONCURRENT` | No | `5` | |
| `MAX_REQUEST_BODY_BYTES` | No | `16384` | |
| `CORS_ORIGINS` | Yes | `http://localhost:5173` | Set to your domain |
| `SCREENSHOT_ENABLED` | No | `false` | Keep disabled for MVP |
| `CAIMEX_VISION_MODEL` | No | `` | Leave blank |

4. Set **Health check path** to `/api/health`.
5. Deploy and verify at `https://your-app.onrender.com/api/health`.

## Production build commands

```bash
# Frontend (run once before Docker build, or inside the Dockerfile)
cd frontend
npm ci
npm run build

# Backend (from project root)
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1
```

## Rollback

```bash
# In Render: select the previous deploy and click "Redeploy"
# In Docker:
docker pull trustline:previous-tag
docker stop $(docker ps -q --filter name=trustline)
docker run -d --name trustline -p 8000:8000 --env-file .env trustline:previous-tag
```

## Hosting limitations

- **In-memory rate limiting** is not shared across multiple workers or
  restarts. For multi-instance scaling add Redis.
- Render free tier sleeps after inactivity; use a paid plan for
  hackathon demos.
- CAIMEx inference latency is 3–18 s; size your Render plan accordingly
  (at least 512 MB RAM).
