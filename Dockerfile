# ============================================================
# TrustLine — multi-stage production Docker build
#
# Stage 1: Build the React/TypeScript frontend
# Stage 2: Build the Python production image
#
# No secrets appear in any layer. All runtime configuration
# is supplied via environment variables at run time.
# ============================================================

# ---- Stage 1: Frontend build --------------------------------
FROM node:20-alpine AS frontend-builder
WORKDIR /frontend

# Install dependencies first (layer-cached when package files unchanged)
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund

# Copy source and build
COPY frontend/ ./
RUN npm run build
# Output: /frontend/dist


# ---- Stage 2: Python production image ----------------------
FROM python:3.13-slim AS runtime

# Non-root user for the application process
RUN groupadd --gid 1001 appgroup \
 && useradd --uid 1001 --gid appgroup --shell /bin/bash --create-home appuser

WORKDIR /app

# Install Python dependencies before copying application code
# (better layer cache when only code changes)
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source
COPY app/ ./app/
COPY app/data/ ./app/data/

# Copy the compiled frontend into the location main.py expects
COPY --from=frontend-builder /frontend/dist ./frontend/dist/

# Ensure non-root user owns the runtime directory
RUN chown -R appuser:appgroup /app

USER appuser

# Render and other PaaS platforms inject PORT; default to 8000 locally
ENV PORT=8000

# Expose the port for documentation — the actual binding uses $PORT
EXPOSE 8000

# Production entrypoint: no --reload, no debug, bind to $PORT
CMD uvicorn app.main:app \
    --host 0.0.0.0 \
    --port "${PORT}" \
    --workers 1 \
    --no-access-log
