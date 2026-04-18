# Sandhi Docker Quick Start

## TL;DR

```bash
# 1. Setup environment
cp .env.example .env

# 2. Start production (optimized builds)
docker compose up --build -d

# 3. Start development (hot reload)
docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build

# 4. Check status
docker compose ps

# 5. View logs
docker compose logs -f

# 6. Stop everything
docker compose down
```

## Essential Commands

### Build & Start
```bash
# Production (detached)
docker compose up --build -d

# Development (with logs)
docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build

# Rebuild single service
docker compose build backend
docker compose up -d backend
```

### Status & Logs
```bash
# Check health
docker compose ps

# All logs (follow)
docker compose logs -f

# Backend logs only
docker compose logs -f backend

# Last 100 lines
docker compose logs --tail=100
```

### Stop & Clean
```bash
# Stop services (keep volumes)
docker compose down

# Stop and remove volumes (WARNING: deletes database)
docker compose down -v

# Remove all unused Docker resources
docker system prune -a
```

### Debugging
```bash
# Shell into backend
docker compose exec backend /bin/sh

# Shell into frontend
docker compose exec frontend /bin/sh

# Run Python command
docker compose exec backend python -c "print('Hello')"

# Check container stats
docker stats
```

### Database Operations
```bash
# Backup database
cp sandhi.db sandhi_backup_$(date +%Y%m%d).db

# Restore database
docker compose down
cp sandhi_backup_YYYYMMDD.db sandhi.db
docker compose up -d

# Access SQLite shell
docker compose exec backend sqlite3 /app/data/sandhi.db
```

## Ports

- **Frontend**: http://localhost:3000
- **Backend**: http://localhost:8001
- **API Docs**: http://localhost:8001/docs

## File Locations

```
/Users/gaura/Sandhi/
├── docker/
│   ├── backend/Dockerfile          # Backend image
│   ├── frontend/
│   │   ├── Dockerfile              # Frontend image (prod)
│   │   └── nginx.conf              # Nginx config
│   └── entrypoint.sh               # Backend startup
├── docker-compose.yml              # Production
├── docker-compose.dev.yml          # Development
├── Dockerfile.dev.frontend         # Frontend (dev)
├── .dockerignore                   # Build exclusions
└── .env.example                    # Environment template
```

## Environment Variables

Edit `.env` file:

```bash
# Application
SANDHI_ENV=production

# Frontend
VITE_API_BASE=http://localhost:8001/api

# Email (optional)
EMAIL_PROVIDER=resend
RESEND_API_KEY=your_key_here

# SMS (optional)
SMS_PROVIDER=twilio
TWILIO_ACCOUNT_SID=your_sid
TWILIO_AUTH_TOKEN=your_token
TWILIO_FROM_NUMBER=+1234567890
```

## Troubleshooting

### Port already in use
```bash
# Find and kill process
lsof -ti:8001 | xargs kill -9

# Or change port in docker-compose.yml
ports: ["8002:8001"]
```

### Build fails
```bash
# Clear cache and rebuild
docker compose build --no-cache

# Check Docker disk space
docker system df
docker system prune -a
```

### Container won't start
```bash
# Check logs
docker compose logs backend

# Check health
docker compose ps

# Run interactively
docker compose run --rm backend /bin/sh
```

### Database locked
```bash
# Stop all services
docker compose down

# Check for other processes
lsof sandhi.db

# Restart
docker compose up -d
```

## Performance Tips

### Speed up builds
```bash
# Use BuildKit
export DOCKER_BUILDKIT=1
docker compose build

# Parallel builds
docker compose build --parallel
```

### Reduce memory usage
```bash
# Limit container resources
# Add to docker-compose.yml under each service:
deploy:
  resources:
    limits:
      memory: 512M
```

### Clean up regularly
```bash
# Remove stopped containers
docker container prune

# Remove unused images
docker image prune -a

# Remove unused volumes
docker volume prune
```

## Development Workflow

### 1. Initial Setup
```bash
git clone <repo>
cd Sandhi
cp .env.example .env
docker compose up --build
```

### 2. Daily Development
```bash
# Start dev environment
docker compose -f docker-compose.yml -f docker-compose.dev.yml up

# Code changes auto-reload
# Edit files in sandhi_cli/ or Sandhi UI/

# Stop when done
Ctrl+C
docker compose down
```

### 3. Testing
```bash
# Backend tests
docker compose exec backend pytest

# Frontend tests
docker compose exec frontend npm test

# Integration tests
pytest tests/test_integration.py
```

### 4. Deployment
```bash
# Build production images
docker compose build

# Tag for registry
docker tag sandhi-backend:latest myregistry/sandhi-backend:v0.6
docker tag sandhi-frontend:latest myregistry/sandhi-frontend:v0.6

# Push to registry
docker push myregistry/sandhi-backend:v0.6
docker push myregistry/sandhi-frontend:v0.6

# Deploy on server
ssh server "cd /opt/sandhi && docker compose pull && docker compose up -d"
```

## Health Checks

### Check if services are healthy
```bash
docker compose ps
# Look for "(healthy)" status
```

### Manual health checks
```bash
# Backend
curl http://localhost:8001/api/now

# Frontend
curl http://localhost:3000

# API through frontend proxy
curl http://localhost:3000/api/now
```

## Security Checklist

- [ ] Copy `.env.example` to `.env`
- [ ] Update all `YOUR_KEY_HERE` values in `.env`
- [ ] Never commit `.env` to git
- [ ] Use strong, unique secrets
- [ ] Enable SSL/TLS in production (use Caddy/nginx reverse proxy)
- [ ] Regularly update base images: `docker compose build --pull`
- [ ] Scan for vulnerabilities: `docker scan sandhi-backend`
- [ ] Review logs for suspicious activity
- [ ] Backup database regularly

## Support

For detailed information, see:
- **DOCKER_DEPLOYMENT.md** - Complete deployment guide
- **CONTAINERIZATION_REPORT.md** - Technical details and analysis
- **README.md** - Application documentation

## Quick Reference

| Command | Description |
|---------|-------------|
| `docker compose up -d` | Start production (background) |
| `docker compose up --build` | Rebuild and start |
| `docker compose down` | Stop all services |
| `docker compose ps` | Check status |
| `docker compose logs -f` | View logs (follow) |
| `docker compose exec backend /bin/sh` | Backend shell |
| `docker compose restart backend` | Restart backend |
| `docker system prune -a` | Clean up everything |

---

Last Updated: 2026-04-03
