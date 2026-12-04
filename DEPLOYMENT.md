# TrustLine ZW — Production Deployment Checklist

This document provides a comprehensive checklist for deploying TrustLine ZW to production.

## Table of Contents
- [Prerequisites](#prerequisites)
- [Environment Configuration](#environment-configuration)
- [Backend Deployment](#backend-deployment)
- [Frontend Deployment](#frontend-deployment)
- [Post-Deployment Verification](#post-deployment-verification)
- [Monitoring and Observability](#monitoring-and-observability)
- [Security Hardening](#security-hardening)
- [Known Limitations](#known-limitations)
- [Rollback Procedure](#rollback-procedure)

---

## Prerequisites

### Required Services
- [ ] **CAIMEx API Access**: Valid API key for `api.caimex.ai` with DeepSeek model access
- [ ] **Python 3.11+**: Backend runtime
- [ ] **Node.js 20+**: Frontend build tooling
- [ ] **Reverse Proxy**: Nginx or similar for HTTPS termination and static file serving
- [ ] **SSL/TLS Certificate**: For HTTPS (Let's Encrypt recommended)
- [ ] **Domain Name**: Configured DNS records pointing to your server

### Infrastructure Requirements
- **CPU**: 2+ cores recommended (AI inference can be CPU-intensive during fallback scenarios)
- **RAM**: 2GB minimum (4GB recommended for production load)
- **Disk**: 10GB minimum
- **Network**: Stable outbound HTTPS connectivity to `api.caimex.ai`

---

## Environment Configuration

### 1. Backend Environment Variables

Create a `.env` file in the backend root directory. **DO NOT commit this file to version control.**

```bash
# Copy the example and customize
cp .env.example .env
nano .env
```

**Critical variables to configure:**

```bash
# CAIMEx API credentials (REQUIRED)
OPENAI_API_KEY=sk-...your-caimex-api-key...
OPENAI_BASE_URL=https://api.caimex.ai/v1

# Model configuration
OPENAI_MODEL=deepseek-v4-flash
OPENAI_TIMEOUT=30

# CORS origins — MUST be restrictive in production
CORS_ORIGINS=https://trustline.yourdomain.com

# Rate limiting (adjust based on expected traffic)
RATE_LIMIT_RPM=10          # Requests per minute per client
RATE_LIMIT_GLOBAL_RPM=100  # Global requests per minute
RATE_LIMIT_CONCURRENT=5    # Max concurrent AI inferences

# Request body size limit (bytes)
MAX_REQUEST_BODY_BYTES=10000

# Log level
LOG_LEVEL=INFO
```

**Security checklist:**
- [ ] `OPENAI_API_KEY` is set to your production CAIMEx key
- [ ] `CORS_ORIGINS` contains only your production domain(s), comma-separated
- [ ] Rate limits are set appropriately for expected load
- [ ] `LOG_LEVEL=INFO` or `WARNING` (not `DEBUG` in production)

### 2. Frontend Environment Variables

If your frontend is served from a different origin than the backend, configure:

```bash
# In frontend/.env.production
VITE_API_BASE_URL=https://api.trustline.yourdomain.com
```

Otherwise, the frontend defaults to relative `/api/v1` paths (recommended for reverse-proxy setup).

---

## Backend Deployment

### Option A: Systemd Service (Recommended)

1. **Install Python dependencies:**
   ```bash
   cd /opt/trustline  # or your chosen deployment directory
   python3.11 -m venv .venv
   source .venv/bin/activate
   pip install --no-cache-dir -r requirements.txt
   ```

2. **Create systemd service file** (`/etc/systemd/system/trustline-api.service`):
   ```ini
   [Unit]
   Description=TrustLine ZW API Server
   After=network.target

   [Service]
   Type=exec
   User=trustline  # Create a dedicated user
   Group=trustline
   WorkingDirectory=/opt/trustline
   Environment="PATH=/opt/trustline/.venv/bin"
   EnvironmentFile=/opt/trustline/.env
   ExecStart=/opt/trustline/.venv/bin/uvicorn app.main:app \
       --host 0.0.0.0 \
       --port 8000 \
       --workers 4 \
       --log-config logging.yaml
   Restart=always
   RestartSec=5

   [Install]
   WantedBy=multi-user.target
   ```

3. **Enable and start the service:**
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable trustline-api
   sudo systemctl start trustline-api
   sudo systemctl status trustline-api
   ```

4. **Verify backend is running:**
   ```bash
   curl http://localhost:8000/api/health
   # Should return: {"status": "ok", "metrics": {...}}
   ```

### Option B: Docker

1. **Create `Dockerfile` in backend root:**
   ```dockerfile
   FROM python:3.11-slim
   WORKDIR /app
   COPY requirements.txt .
   RUN pip install --no-cache-dir -r requirements.txt
   COPY . .
   EXPOSE 8000
   CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
   ```

2. **Build and run:**
   ```bash
   docker build -t trustline-api .
   docker run -d \
     --name trustline-api \
     --restart unless-stopped \
     -p 8000:8000 \
     --env-file .env \
     trustline-api
   ```

---

## Frontend Deployment

### 1. Build the Production Bundle

```bash
cd frontend
npm ci --production=false  # Install all dependencies including devDependencies
npm run build
```

This creates a `dist/` directory with optimized static assets.

### 2. Serve with Nginx

**Example Nginx configuration** (`/etc/nginx/sites-available/trustline`):

```nginx
server {
    listen 443 ssl http2;
    server_name trustline.yourdomain.com;

    ssl_certificate /etc/letsencrypt/live/trustline.yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/trustline.yourdomain.com/privkey.pem;

    # Security headers (backend also sets these, but defense-in-depth)
    add_header X-Frame-Options "DENY" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;
    add_header Content-Security-Policy "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self' https://api.caimex.ai;" always;

    # Serve frontend static files
    location / {
        root /opt/trustline/frontend/dist;
        try_files $uri $uri/ /index.html;
        expires 1h;
        add_header Cache-Control "public, immutable";
    }

    # Proxy API requests to backend
    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 60s;
        proxy_connect_timeout 10s;

        # Rate limiting (nginx layer)
        limit_req zone=api_zone burst=20 nodelay;
    }

    # Health check endpoint (no rate limit)
    location = /api/health {
        proxy_pass http://127.0.0.1:8000;
        access_log off;
    }
}

# Redirect HTTP to HTTPS
server {
    listen 80;
    server_name trustline.yourdomain.com;
    return 301 https://$server_name$request_uri;
}

# Rate limit zone definition (add to http block in nginx.conf)
limit_req_zone $binary_remote_addr zone=api_zone:10m rate=20r/m;
```

**Enable the site:**
```bash
sudo ln -s /etc/nginx/sites-available/trustline /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

---

## Post-Deployment Verification

### 1. Health Check
```bash
curl https://trustline.yourdomain.com/api/health
# Expected: 200 OK with {"status":"ok","metrics":{...}}
```

### 2. Frontend Accessibility
- [ ] Open `https://trustline.yourdomain.com` in a browser
- [ ] Verify landing page loads with branding and hero section
- [ ] Verify navigation between Home and Check Message pages
- [ ] Verify language selector (English, Shona, Ndebele)

### 3. End-to-End Analysis Flow
- [ ] Paste a test message (e.g., "Send your EcoCash PIN to 0771234567")
- [ ] Submit analysis
- [ ] Verify verdict card appears with risk level, red flags, actions
- [ ] Verify `LIVE_AI` badge appears (indicates successful CAIMEx connection)

### 4. Rate Limiting
```bash
# Rapid-fire 15 requests (should trigger 429 after 10)
for i in {1..15}; do
  curl -X POST https://trustline.yourdomain.com/api/v1/scam/analyze \
    -H "Content-Type: application/json" \
    -d '{"message":"test","language":"en"}' \
    -w "%{http_code}\n" -o /dev/null -s
done
# Expected: First 10 return 200, next 5 return 429
```

### 5. Security Headers
```bash
curl -I https://trustline.yourdomain.com/api/v1/scam/analyze
# Verify presence of:
# X-Frame-Options: DENY
# X-Content-Type-Options: nosniff
# Referrer-Policy: strict-origin-when-cross-origin
```

### 6. Fallback Behavior
- [ ] Temporarily set `OPENAI_API_KEY=invalid` and restart backend
- [ ] Submit a message
- [ ] Verify `FALLBACK` badge appears with rule-based verdict
- [ ] Restore valid API key and restart

---

## Monitoring and Observability

### 1. Metrics Endpoint

The `/api/health` endpoint returns live metrics:

```json
{
  "status": "ok",
  "metrics": {
    "live_analyses": 150,
    "fallback_responses": 3,
    "rate_limited": 12,
    "errors": 1,
    "concurrent_inferences": 2,
    "avg_latency_ms": 8234.5,
    "total_prompt_tokens": 45600,
    "total_completion_tokens": 12300
  }
}
```

**Recommended monitoring:**
- [ ] Set up periodic health check (every 30s)
- [ ] Alert on `status != "ok"`
- [ ] Alert on `fallback_responses / (live_analyses + fallback_responses) > 0.1` (>10% fallback rate)
- [ ] Alert on `avg_latency_ms > 15000` (>15 seconds indicates CAIMEx slowness)
- [ ] Track `rate_limited` counter to adjust limits if needed

### 2. Log Aggregation

**Backend logs** (via uvicorn) include:
- Request/response cycles with latency
- Redaction events (without logging original content)
- Rate limit triggers
- Fallback activations with reason
- Consistency validation failures

**Example log output:**
```
INFO:     127.0.0.1:52341 - "POST /api/v1/scam/analyze HTTP/1.1" 200 OK [8.5s]
INFO:     Sensitive information redacted before AI transmission.
WARNING:  Consistency check failed: SCAM verdict with LOW risk. Raising to MEDIUM.
INFO:     Fallback activated: CAIMEx connection timeout
```

**Recommended setup:**
- [ ] Forward logs to centralized system (ELK, Loki, CloudWatch)
- [ ] Set up alerts for `ERROR` or `CRITICAL` level logs
- [ ] Monitor `Fallback activated` warnings

### 3. CAIMEx API Usage

Track CAIMEx costs via their dashboard:
- **Model**: `deepseek-v4-flash` (~$0.14 per 1M input tokens, ~$0.56 per 1M output tokens)
- **Estimated cost per analysis**: ~$0.001–0.002 USD
- **Daily traffic of 1000 analyses**: ~$1–2 USD/day

---

## Security Hardening

### 1. Rate Limiting — Multi-Layer

**Application layer** (already implemented):
- 10 requests/minute per client (configurable via `RATE_LIMIT_RPM`)
- 100 requests/minute globally (configurable via `RATE_LIMIT_GLOBAL_RPM`)
- 5 concurrent AI inferences per client (configurable via `RATE_LIMIT_CONCURRENT`)

**Nginx layer** (recommended addition):
```nginx
limit_req_zone $binary_remote_addr zone=api_zone:10m rate=20r/m;
limit_req zone=api_zone burst=20 nodelay;
```

**Firewall layer** (optional):
```bash
# UFW example: limit SSH, allow HTTP/HTTPS
sudo ufw limit ssh
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
```

### 2. HTTPS Only
- [ ] Obtain SSL certificate (Let's Encrypt via Certbot)
- [ ] Configure Nginx to redirect HTTP → HTTPS
- [ ] Enable HSTS header:
   ```nginx
   add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
   ```

### 3. Secrets Management
- [ ] Never commit `.env` to version control (`.gitignore` already configured)
- [ ] Use environment-specific keys (dev vs production)
- [ ] Rotate CAIMEx API key every 90 days
- [ ] Restrict file permissions: `chmod 600 .env`

### 4. CORS Lockdown
- [ ] Set `CORS_ORIGINS` to production domain(s) only
- [ ] Do NOT use `*` wildcard in production
- [ ] Example: `CORS_ORIGINS=https://trustline.yourdomain.com,https://www.trustline.yourdomain.com`

### 5. Input Validation
Already implemented:
- ✅ 2000 character limit on messages
- ✅ Language whitelist (`en`, `sn`, `nd`)
- ✅ Redaction of sensitive data (phones, emails, IDs, PINs)
- ✅ Prompt injection detection (20+ patterns)
- ✅ Duplicate submission prevention (message hash cache)
- ✅ Request body size limit (10KB default)

### 6. Dependency Updates
```bash
# Backend (every 2 weeks)
pip list --outdated
pip install --upgrade <package>

# Frontend (every 2 weeks)
npm outdated
npm update
```

---

## Known Limitations

### 1. In-Memory State (Critical)
- **Rate limiting** and **duplicate detection** use in-memory storage.
- **Impact**: State is lost on restart, NOT shared across multiple workers/servers.
- **Workaround for multi-instance**: Deploy Redis-backed rate limiting (e.g., via `slowapi` with Redis backend).
- **Recommendation**: For single-instance deployments, this is acceptable. For horizontal scaling, implement Redis.

### 2. No Persistent Message History
- Messages are **not** stored in a database.
- Each analysis is stateless.
- **Recommendation**: If audit logs or historical analysis are required, add database integration (Phase 8+).

### 3. No User Authentication
- No login, no user accounts.
- Anyone with the URL can submit messages (rate-limited).
- **Recommendation**: For internal/organizational use, add authentication (Phase 8+).

### 4. Redaction is Best-Effort
- Pattern-based redaction cannot catch all edge cases (e.g., obfuscated numbers: `0 7 7 1 2 3 4 5 6 7`).
- **Recommendation**: Include user-facing disclaimer: "Redaction is best-effort. Avoid sharing highly sensitive information."

### 5. Fallback Verdicts are Rule-Based
- When CAIMEx is unavailable, verdicts are generated via keyword matching.
- Fallback has ~60% accuracy vs. 90%+ for live AI.
- **Recommendation**: Monitor fallback rate and investigate if >10%.

### 6. No Real-Time Threat Intelligence
- Verdicts are based solely on message content, not live scammer databases.
- **Recommendation**: Phase 8+ could integrate real-time blacklists (e.g., known scam phone numbers).

---

## Rollback Procedure

If critical issues arise post-deployment:

### 1. Quick Rollback (Frontend)
```bash
# Restore previous build
sudo rm -rf /opt/trustline/frontend/dist
sudo cp -r /opt/trustline/frontend/dist.backup /opt/trustline/frontend/dist
sudo systemctl reload nginx
```

### 2. Quick Rollback (Backend)
```bash
# Stop service, revert code, restart
sudo systemctl stop trustline-api
cd /opt/trustline
git checkout <previous-commit-hash>
source .venv/bin/activate
pip install -r requirements.txt
sudo systemctl start trustline-api
```

### 3. Verify Rollback
```bash
curl https://trustline.yourdomain.com/api/health
# Check version in logs or via custom /version endpoint
```

---

## Support and Troubleshooting

### Common Issues

**1. 503 Service Unavailable**
- **Cause**: Backend not running or Nginx proxy misconfigured.
- **Fix**: Check `sudo systemctl status trustline-api` and Nginx logs.

**2. High Fallback Rate**
- **Cause**: CAIMEx API key invalid, network issues, or quota exceeded.
- **Fix**: Verify `OPENAI_API_KEY` and check CAIMEx dashboard for quota/billing status.

**3. CORS Errors in Browser**
- **Cause**: `CORS_ORIGINS` not set or doesn't match frontend origin.
- **Fix**: Update `.env` with correct origin, restart backend.

**4. 429 Rate Limit Errors**
- **Cause**: Client exceeding 10 req/min, or global limit hit.
- **Fix**: Increase `RATE_LIMIT_RPM` or `RATE_LIMIT_GLOBAL_RPM` if legitimate traffic. Investigate if attack.

---

## Checklist Summary

**Pre-Deployment:**
- [ ] CAIMEx API key obtained and tested
- [ ] `.env` configured with production values
- [ ] CORS origins set to production domain only
- [ ] SSL certificate installed
- [ ] DNS records configured

**Deployment:**
- [ ] Backend service running (systemd or Docker)
- [ ] Frontend built and served via Nginx
- [ ] Reverse proxy configured for `/api` → backend
- [ ] Security headers verified

**Post-Deployment:**
- [ ] Health check returns 200 OK
- [ ] End-to-end analysis flow tested
- [ ] Rate limiting verified (429 after threshold)
- [ ] Fallback behavior tested
- [ ] Monitoring/alerting configured

**Ongoing Maintenance:**
- [ ] Monitor `/api/health` metrics daily
- [ ] Review logs weekly for errors/anomalies
- [ ] Update dependencies every 2 weeks
- [ ] Rotate CAIMEx API key every 90 days

---

**Document Version**: 1.0  
**Last Updated**: 2026-12-04  
**Author**: TrustLine ZW Development Team
