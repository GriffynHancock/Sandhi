# Sandhi Demo Guide

How to generate a realistic dataset and spin up the Docker demo in one go.

---

## How it works

```
scripts/generate_test_data.py
        │
        ▼
  sandhi.db  (SQLite file on your machine)
        │
        ▼ mounted as volume
docker-compose up
        │
        ▼
  backend:8001  +  frontend:80
```

The database lives on your machine. Docker mounts it read/write at startup — no rebuild needed to refresh data.

---

## Prerequisites

- Python 3.13+ with a virtual environment (`.venv`)
- Docker Desktop running
- Project cloned and `cd`'d into the root

---

## Step 1 — Install Python dependencies

```bash
source .venv/bin/activate
pip install -r requirements.txt
```

The data generator uses `faker`, which is in `requirements.txt`.

---

## Step 2 — Generate the demo data

Run from the **project root**:

```bash
source .venv/bin/activate
python scripts/generate_test_data.py
```

This creates (or overwrites) `sandhi.db` with:

| Table | Count |
|-------|-------|
| Clients | 50 (varied categories: cold/warm/hot/VIP) |
| Appointments | ~300 (spread across upcoming months) |
| Interactions | ~200 (call logs, emails, notes) |
| Financials | Derived from appointments |
| Message queue | Pre-seeded broadcast messages |
| Routines | Reusable astrological trigger templates |

You'll see a statistics summary printed when it finishes.

**To regenerate from scratch at any time:**

```bash
rm sandhi.db
python scripts/generate_test_data.py
```

---

## Step 3 — Set up your `.env`

```bash
cp .env.example .env
```

For a demo with no live comms (dry-run mode), leave `EMAIL_PROVIDER` and `SMS_PROVIDER` empty in `.env`:

```env
EMAIL_PROVIDER=
SMS_PROVIDER=
```

This means messages queue up but nothing actually sends — safe for demos.

If you want live SMS/email during the demo, fill in the provider credentials in `.env` before starting Docker.

> **Security note:** `.env.example` contains placeholder credential fields. Never commit a filled-in `.env` to git — it's already in `.gitignore`.

---

## Step 4 — Start the Docker stack

```bash
docker-compose up --build
```

`--build` is only needed the first time (or after code changes). Subsequent demos:

```bash
docker-compose up
```

Wait for both health checks to pass. You'll see:

```
sandhi-backend   | INFO:     Application startup complete.
sandhi-frontend  | ...nginx started
```

---

## Step 5 — Open the demo

| Service | URL |
|---------|-----|
| Frontend UI | http://localhost |
| Backend API | http://localhost:8001/api/now |

---

## Resetting mid-demo

To wipe and regenerate data without stopping Docker:

```bash
# In a separate terminal (Docker keeps running)
source .venv/bin/activate
rm sandhi.db
python scripts/generate_test_data.py
```

The backend will pick up the new database on the next request (SQLite opens the file per-connection).

---

## Stopping

```bash
docker-compose down
```

Your `sandhi.db` is preserved on disk — start again any time with `docker-compose up`.

---

## Troubleshooting

**`sandhi.db not found` error on backend startup**

The volume mount `./sandhi.db:/app/data/sandhi.db` requires the file to exist before Docker starts. Run Step 3 first.

**Backend health check failing**

```bash
docker logs sandhi-backend
```

Most common cause: missing ephemeris files in `./ephe/`. The `.se1` files must be present — they're excluded from git by `.gitignore`. Copy them from your local `ephe/` directory if they're missing.

**Port 80 already in use**

Edit `docker-compose.yml` to change the frontend port:

```yaml
ports:
  - "3000:80"   # use 3000 instead of 80
```

Then access the UI at `http://localhost:3000`.

**Frontend shows "Cannot connect to API"**

Check `VITE_API_BASE` in your `.env`. For local Docker it should be:

```env
VITE_API_BASE=http://localhost:8001/api
```
