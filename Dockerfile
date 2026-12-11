# Dockerfile for BioVeris Backend
FROM python:3.11-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements first for caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Build-time smoke test: verify libsbml and tellurium imports
RUN python -c "import libsbml; import tellurium; import roadrunner; print('Dependencies OK: libsbml', libsbml.libraryVersion(), 'tellurium', tellurium.__version__)"

# Copy backend and AI explainer source
COPY backend/ ./backend/
COPY ai_explainer/ ./ai_explainer/

# Expose FastAPI port
EXPOSE 8000

# Environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    ENVIRONMENT=production \
    PORT=8000

# Health check — uses PORT env var and Python http client
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c \"\nimport http.client\nport = int(__import__('os').environ.get('PORT', '8000'))\nconn = http.client.HTTPConnection('127.0.0.1', port, timeout=5)\nconn.request('GET', '/health')\nresp = conn.getresponse()\nconn.close()\nexit(0 if resp.status == 200 else 1)\n\" || exit 1

# Start the server with PORT environment variable support (Render sets this)
CMD ["sh", "-c", "exec python -m uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]