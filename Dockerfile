# ==============================================================================
# Dockerfile for CogniRetain LMS (FastAPI + PyTorch CPU + IndoBERT)
# ==============================================================================
FROM python:3.11-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    OMP_NUM_THREADS=4 \
    MKL_NUM_THREADS=4

# Set working directory
WORKDIR /app

# Install system dependencies (build-essential, libpq for PostgreSQL, curl for healthcheck)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .

# Install PyTorch CPU-only first (hemat ukuran image ~2GB dibandingkan CUDA wheel)
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu && \
    pip install --no-cache-dir -r requirements.txt

# Copy application source code
COPY . .

# Create necessary physical storage directories
RUN mkdir -p app/static storage/uploads/images storage/submissions storage/staging/questions

# Expose port
EXPOSE 8000

# Healthcheck
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:8000/auth/login || exit 1

# Run with Gunicorn + UvicornWorker (Production Ready)
# 2-4 worker threads per core, timeout dinaikkan ke 120s karena model startup IndoBERT butuh waktu
CMD ["gunicorn", "main:app", "-w", "2", "-k", "uvicorn.workers.UvicornWorker", "-b", "0.0.0.0:8000", "--timeout", "180"]
