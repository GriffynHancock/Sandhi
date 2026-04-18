# Sandhi Alpha-0.6 Docker Deployment Guide

## Overview

This document provides comprehensive instructions for deploying the Sandhi full-stack application using Docker containers. The application consists of:

- **Backend**: Python 3.13 FastAPI server (port 8001)
- **Frontend**: React + Vite served by nginx (port 3000 -> 80)
- **Database**: SQLite (mounted as volume)
- **Ephemeris Data**: Swiss Ephemeris files (mounted as volume)

## Architecture

```
┌─────────────────────────────────────────────────┐
│  Frontend Container (nginx:alpine)              │
│  Port: 3000 -> 80                               │
│  - Serves React SPA                             │
│  - Proxies /api/* to backend                    │
│  - Gzip compression + caching                   │
└────────────────┬────────────────────────────────┘
                 │
                 │ HTTP Proxy
                 │
┌────────────────▼────────────────────────────────┐
│  Backend Container (python:3.13-slim)           │
│  Port: 8001                                     │
│  - FastAPI application                          │
│  - Astrological calculations                    │
│  - Message queue processing                     │
└─────────────────────────────────────────────────┘
     │                    │
     │ Volume Mount       │ Volume Mount
     │                    │
┌────▼─────────┐    ┌────▼────────────┐
│  sandhi.db   │    │  ephe/ (Swiss   │
│  (SQLite)    │    │  Ephemeris)     │
└──────────────┘    └─────────────────┘
```

## File Structure

```
/Users/gaura/Sandhi/
├── docker/
│   ├── backend/
│   │   └── Dockerfile              # Backend multi-stage build
│   ├── frontend/
│   │   ├── Dockerfile              # Frontend multi-stage build
│   │   └── nginx.conf              # Nginx configuration
│   └── entrypoint.sh               # Backend startup script
├── docker-compose.yml              # Production configuration
├── docker-compose.dev.yml          # Development overrides
├── Dockerfile.dev.frontend         # Frontend dev Dockerfile
├── .dockerignore                   # Docker build exclusions
└── .env.example                    # Environment variable template
```

## Prerequisites

- Docker Engine 20.10+ or Docker Desktop
- Docker Compose V2 (comes with Docker Desktop)
- At least 2GB free disk space
- Ports 3000 and 8001 available

## Quick Start

### 1. Environment Setup

```bash
# Copy environment template
cp .env.example .env

# Edit .env and configure your settings
nano .env
```

### 2. Production Deployment

```bash
# Build and start all services
docker compose up --build

# Or run in detached mode (background)
docker compose up --build -d

# View logs
docker compose logs -f

# Stop services
docker compose down

# Stop and remove volumes (WARNING: deletes database)
docker compose down -v
```

### 3. Development Deployment (with Hot Reload)

```bash
# Start with development overrides
docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build

# Backend will auto-reload on code changes in sandhi_cli/
# Frontend will auto-reload on code changes in Sandhi UI/
```

## Image Details

### Backend Image

**Base**: `python:3.13-slim`

**Build Strategy**: Multi-stage
- Stage 1 (builder): Installs dependencies with gcc/g++
- Stage 2 (runtime): Copies installed packages to minimal image

**Optimizations**:
- Non-root user (sandhi:sandhi)
- No cache files (--no-cache-dir)
- PYTHONDONTWRITEBYTECODE=1 (no .pyc files)
- Multi-stage reduces final size

**Estimated Size**: ~140-150 MB

**Build Time**: ~2-3 minutes (first build)

### Frontend Image

**Base**: `nginx:alpine`

**Build Strategy**: Multi-stage
- Stage 1 (builder): Node.js 18 Alpine, runs `npm ci` and `npm run build`
- Stage 2 (runtime): Nginx Alpine, serves static build files

**Optimizations**:
- Alpine Linux (minimal base)
- Non-root nginx user
- Gzip compression enabled
- Static asset caching (1 year)
- SPA routing configured

**Estimated Size**: ~35-45 MB

**Build Time**: ~3-5 minutes (first build)

## Health Checks

### Backend
- **Endpoint**: `GET /api/now`
- **Interval**: 30s
- **Timeout**: 10s
- **Start Period**: 40s (allows for initialization)
- **Retries**: 3

### Frontend
- **Endpoint**: `GET /`
- **Interval**: 30s
- **Timeout**: 10s
- **Start Period**: 10s
- **Retries**: 3

## Volume Mounts

### Required Mounts

1. **Database** (Read/Write)
   ```yaml
   - ./sandhi.db:/app/data/sandhi.db
   ```

2. **Ephemeris Data** (Read-Only)
   ```yaml
   - ./ephe:/app/ephe:ro
   ```

### Optional Mounts

3. **Logs** (Read/Write)
   ```yaml
   - ./logs:/app/logs
   ```

## Network Configuration

- **Network Name**: `sandhi-network`
- **Driver**: bridge (default)
- **Internal DNS**: Services can reach each other by service name
  - Backend: `http://backend:8001`
  - Frontend: `http://frontend:80`

## Environment Variables

See `.env.example` for full list. Key variables:

### Application
- `SANDHI_ENV`: environment (development/staging/production)
- `DB_PATH`: database file path inside container

### Frontend
- `VITE_API_BASE`: API URL for frontend build

### Email
- `EMAIL_PROVIDER`: resend/sendgrid/mailgun
- `RESEND_API_KEY`: Resend API key

### SMS
- `SMS_PROVIDER`: twilio/vonage
- `TWILIO_ACCOUNT_SID`: Twilio account SID
- `TWILIO_AUTH_TOKEN`: Twilio auth token
- `TWILIO_FROM_NUMBER`: Twilio phone number

## Common Commands

### View Logs
```bash
# All services
docker compose logs -f

# Specific service
docker compose logs -f backend
docker compose logs -f frontend
```

### Restart Services
```bash
# Restart all
docker compose restart

# Restart specific service
docker compose restart backend
```

### Execute Commands in Container
```bash
# Backend shell
docker compose exec backend /bin/sh

# Run Python script
docker compose exec backend python -m sandhi_cli.some_script

# Frontend shell
docker compose exec frontend /bin/sh
```

### Database Operations
```bash
# Backup database
docker compose exec backend sqlite3 /app/data/sandhi.db ".backup '/app/data/sandhi_backup.db'"

# Copy backup to host
docker compose cp backend:/app/data/sandhi_backup.db ./sandhi_backup.db
```

### Rebuild Specific Service
```bash
# Rebuild backend only
docker compose build backend
docker compose up -d backend

# Rebuild frontend only
docker compose build frontend
docker compose up -d frontend
```

## Troubleshooting

### Port Already in Use
```bash
# Find process using port 8001
lsof -ti:8001 | xargs kill -9

# Or change port in docker-compose.yml
ports:
  - "8002:8001"  # Use 8002 on host
```

### Database Permission Issues
```bash
# Ensure database file is writable
chmod 666 sandhi.db

# Or create fresh database (WARNING: deletes data)
rm sandhi.db
docker compose up
```

### Backend Not Starting
```bash
# Check logs
docker compose logs backend

# Common issues:
# - Missing environment variables (check .env)
# - Database locked (stop other processes)
# - Ephemeris files missing (check ephe/ directory)
```

### Frontend Build Fails
```bash
# Check Node.js memory
docker compose build frontend --build-arg NODE_OPTIONS="--max-old-space-size=4096"

# Clear build cache
docker compose build --no-cache frontend
```

### Container Crashes Immediately
```bash
# Check exit code and logs
docker compose ps
docker compose logs backend

# Run container interactively for debugging
docker compose run --rm backend /bin/sh
```

## Performance Tuning

### Production Optimizations

1. **Enable Resource Limits**
   ```yaml
   services:
     backend:
       deploy:
         resources:
           limits:
             cpus: '1.0'
             memory: 512M
           reservations:
             cpus: '0.5'
             memory: 256M
   ```

2. **Use BuildKit for Faster Builds**
   ```bash
   DOCKER_BUILDKIT=1 docker compose build
   ```

3. **Prune Unused Resources**
   ```bash
   docker system prune -a --volumes
   ```

### Development Optimizations

1. **Use Build Cache**
   - Ensure `COPY` commands ordered correctly (dependencies before source)
   - Use `.dockerignore` to exclude unnecessary files

2. **Disable Restart Policies**
   - Already configured in `docker-compose.dev.yml`

## Security Considerations

### Implemented
- Non-root users in containers
- Read-only mounts where applicable
- Security headers in nginx
- No hardcoded secrets (use .env)
- Minimal base images

### Recommendations
- Use Docker secrets for production
- Enable TLS/SSL termination (reverse proxy)
- Regular security updates
- Scan images: `docker scan sandhi-backend`
- Implement rate limiting at nginx level

## CI/CD Integration

### GitHub Actions Example
```yaml
name: Build and Push Docker Images

on:
  push:
    branches: [main]

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Build images
        run: docker compose build

      - name: Run tests
        run: |
          docker compose up -d
          # Run your tests here
          docker compose down
```

## Deployment Targets

### Local Development
- Use `docker-compose.dev.yml` for hot reload
- Mount source code as volumes
- Access at http://localhost:3000

### Staging/Production
- Use `docker-compose.yml` for optimized builds
- Configure proper environment variables
- Use reverse proxy (nginx/Caddy) for SSL
- Set up monitoring (Prometheus + Grafana)

### Cloud Platforms

#### Docker Compose on VPS
```bash
# Transfer files
scp -r . user@server:/opt/sandhi/

# SSH into server
ssh user@server

# Deploy
cd /opt/sandhi
docker compose up -d
```

#### AWS ECS
- Push images to ECR
- Create ECS task definitions
- Configure ALB for load balancing

#### Azure Container Instances
- Use existing `azure_setup_and_deploy.sh` script
- Adapt for Docker image deployment

## Monitoring

### Container Stats
```bash
# Real-time stats
docker stats

# Resource usage
docker compose top
```

### Health Check Status
```bash
# Check health
docker compose ps

# Inspect health
docker inspect --format='{{json .State.Health}}' sandhi-backend
```

## Backup and Restore

### Backup
```bash
# Stop containers
docker compose down

# Backup database
cp sandhi.db sandhi_backup_$(date +%Y%m%d).db

# Backup volumes
docker run --rm -v sandhi_data:/data -v $(pwd):/backup alpine tar czf /backup/volumes_backup.tar.gz /data

# Restart
docker compose up -d
```

### Restore
```bash
# Stop containers
docker compose down

# Restore database
cp sandhi_backup_YYYYMMDD.db sandhi.db

# Restart
docker compose up -d
```

## Cost Estimates

### Build Resources
- **Disk Space**: ~500MB (images + layers)
- **RAM**: 512MB minimum per container
- **CPU**: 1 core recommended
- **Build Time**: 5-8 minutes initial, 30s-2min incremental

### Runtime Resources (Idle)
- **Backend**: ~100MB RAM, <5% CPU
- **Frontend**: ~20MB RAM, <1% CPU
- **Total**: ~120MB RAM

### Runtime Resources (Active)
- **Backend**: ~200-300MB RAM, 10-30% CPU
- **Frontend**: ~20-30MB RAM, 1-5% CPU
- **Total**: ~250-350MB RAM

## Support

For issues or questions:
- Check logs: `docker compose logs`
- Review troubleshooting section above
- Consult main README.md for application-specific issues

---

**Last Updated**: 2026-04-03
**Docker Version**: 20.10+
**Docker Compose Version**: V2
