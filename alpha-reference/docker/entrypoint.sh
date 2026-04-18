#!/bin/sh
set -e

echo "[Sandhi Backend] Starting initialization..."

# Check if database file exists, if not create it
if [ ! -f /app/data/sandhi.db ]; then
    echo "[DB] Database file not found, will be created by init_db()"
fi

# The database initialization and migrations are handled by api_v2.py on startup
# via init_database() function which:
# 1. Calls init_db() to create tables
# 2. Runs migration files from /app/migrations/

echo "[Sandhi Backend] Database initialization will be handled by FastAPI startup"
echo "[Sandhi Backend] Starting uvicorn server..."

# Execute the main command (start the FastAPI server)
exec "$@"
