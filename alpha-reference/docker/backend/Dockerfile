# Multi-stage build for Python FastAPI backend
# Stage 1: Builder - Install dependencies
FROM python:3.13-slim AS builder

# Set working directory
WORKDIR /build

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements file
COPY requirements.txt .

# Install Python dependencies to a specific location
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# Stage 2: Runtime - Create minimal production image
FROM python:3.13-slim

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app

# Install runtime dependencies (curl for healthcheck)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN groupadd -r sandhi && useradd -r -g sandhi sandhi

# Set working directory
WORKDIR /app

# Copy installed packages from builder
COPY --from=builder /install /usr/local

# Copy application code
COPY sandhi_cli/ /app/sandhi_cli/
COPY migrations/ /app/migrations/
COPY config.json /app/config.json

# Create directories for volumes with proper permissions
RUN mkdir -p /app/ephe /app/data && \
    chown -R sandhi:sandhi /app

# Switch to non-root user
USER sandhi

# Expose port
EXPOSE 8001

# Healthcheck
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8001/api/now || exit 1

# Command to run the application
CMD ["python", "-m", "uvicorn", "sandhi_cli.api_v2:app", "--host", "0.0.0.0", "--port", "8001"]
