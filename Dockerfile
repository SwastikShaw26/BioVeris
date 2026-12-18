# Stage 1: Build the React frontend
FROM node:20-slim AS frontend-build

# Set working directory
WORKDIR /app

# Copy package files first for caching
COPY frontend/package.json /app/
COPY frontend/package-lock.json /app/

# Install dependencies
RUN npm ci

# Copy remaining frontend source
COPY frontend/ /app/

# Build the application
RUN npm run build

# Stage 2: Backend with frontend assets
FROM python:3.11-slim

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libexpat1 \
    libxml2 \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements first for caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Build-time smoke test: verify libsbml, tellurium, roadrunner imports
RUN python -c "import libsbml; import tellurium; import roadrunner; print('Dependencies OK')"

# Copy backend and AI explainer source
COPY backend/ ./backend/
COPY ai_explainer/ ./ai_explainer/

# Copy built frontend from Stage 1 into the path expected by backend/api.py
# _FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"
# From backend/api.py at /app/backend/api.py, this resolves to /app/frontend/dist
COPY --from=frontend-build /app/dist /app/frontend/dist

# Expose FastAPI port
EXPOSE 8000

# Environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    ENVIRONMENT=production \
    PORT=8000

# Health check — uses PORT env var and Python http client
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import http.client; port = int(__import__('os').environ.get('PORT', '8000')); conn = http.client.HTTPConnection('127.0.0.1', port, timeout=5); conn.request('GET', '/health'); resp = conn.getresponse(); conn.close(); exit(0 if resp.status == 200 else 1)" || exit 1

# Start the server with PORT environment variable support (Render sets this)
CMD ["sh", "-c", "exec python -m uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]