#!/bin/bash

# Sandhi Demo Staging Script
# Closes any existing processes and starts fresh backend API + frontend

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_ROOT"

echo "🪐 Sandhi Demo - Staging Environment"
echo ""

# ============================================================================
# CLEANUP: Kill any existing processes on ports 3000 and 8001
# ============================================================================
echo "🧹 Cleaning up previous processes..."

# Kill processes on port 8001 (backend)
if lsof -Pi :8001 -sTCP:LISTEN -t >/dev/null 2>&1; then
    echo "  Stopping backend on port 8001..."
    kill -9 $(lsof -t -i:8001) 2>/dev/null || true
    sleep 1
fi

# Kill processes on port 3000 (frontend)
if lsof -Pi :3000 -sTCP:LISTEN -t >/dev/null 2>&1; then
    echo "  Stopping frontend on port 3000..."
    kill -9 $(lsof -t -i:3000) 2>/dev/null || true
    sleep 1
fi

# Also kill common alternate vite port if present (vite falls back when 3000 taken)
if lsof -Pi :3001 -sTCP:LISTEN -t >/dev/null 2>&1; then
    echo "  Stopping frontend on port 3001..."
    kill -9 $(lsof -t -i:3001) 2>/dev/null || true
    sleep 1
fi

# Kill any node processes (vite dev server)
pkill -f "vite" 2>/dev/null || true
pkill -f "npm run dev" 2>/dev/null || true

echo ""

# ============================================================================
# SETUP: Verify environment
# ============================================================================
echo "🔍 Verifying environment..."

if [ ! -d ".venv" ]; then
    echo "❌ Virtual environment not found at .venv/"
    echo "Run: python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt"
    exit 1
fi
echo "  ✓ Python venv found"

if [ ! -f "sandhi.db" ]; then
    echo "⚠️  Database not found (sandhi.db)"
    echo "  Continuing anyway - API may create it..."
else
    echo "  ✓ Database found (sandhi.db)"
fi

if [ ! -d "Sandhi UI/node_modules" ]; then
    echo "📦 Installing frontend dependencies..."
    cd "Sandhi UI"
    npm install > /dev/null 2>&1
    cd ..
    echo "  ✓ Frontend dependencies installed"
else
    echo "  ✓ Frontend dependencies found"
fi

echo ""

# ============================================================================
# STARTUP: Activate venv and start services
# ============================================================================
echo "🚀 Starting services..."

source .venv/bin/activate

# Start backend API server
echo "  → Backend API on port 8001..."
mkdir -p .logs
python -u -m sandhi_cli.api_v2 > /tmp/backend.log 2>&1 &
BACKEND_PID=$!
echo $BACKEND_PID > /tmp/sandhi_backend.pid
sleep 2

# Verify backend is running
RETRIES=6
until curl -s http://localhost:8001/ > /dev/null 2>&1 || [ $RETRIES -le 0 ]; do
    echo "   Waiting for backend... ($RETRIES)"
    sleep 1
    RETRIES=$((RETRIES-1))
done
if [ $RETRIES -le 0 ]; then
    echo "❌ Backend failed to start"
    echo "   Check: tail -40 /tmp/backend.log"
    kill $BACKEND_PID 2>/dev/null || true
    exit 1
fi

# Start frontend dev server
echo "  → Frontend on port 3000..."
cd "Sandhi UI"
# Force Vite to use port 3000 so it doesn't pick random alternates
PORT=3000 npm run dev > /tmp/frontend_dev.log 2>&1 &
FRONTEND_PID=$!
echo $FRONTEND_PID > /tmp/frontend_dev.pid
cd ..
sleep 3

# Verify frontend is running
RETRIES=8
until curl -s http://localhost:3000/ > /dev/null 2>&1 || [ $RETRIES -le 0 ]; do
    echo "   Waiting for frontend... ($RETRIES)"
    sleep 1
    RETRIES=$((RETRIES-1))
done
if [ $RETRIES -le 0 ]; then
    echo "❌ Frontend failed to start"
    echo "   Check: tail -40 /tmp/frontend_dev.log"
    kill $BACKEND_PID $FRONTEND_PID 2>/dev/null || true
    exit 1
fi

echo ""

# ============================================================================
# SUCCESS: Show connection info
# ============================================================================
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✨ Sandhi Demo is READY!"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "🌐 Frontend:   http://localhost:3000"
echo "🔌 API:        http://localhost:8001"
echo "📊 API Clients: http://localhost:8001/api/clients"
echo ""
echo "📊 Processes:"
echo "   Backend  (PID $BACKEND_PID) -> /tmp/sandhi_backend.pid" 
echo "   Frontend (PID $FRONTEND_PID) -> /tmp/frontend_dev.pid"
echo ""
echo "📋 Logs:"
echo "   Backend:  /tmp/backend.log"
echo "   Frontend: /tmp/frontend_dev.log"
echo ""
echo "⏹️  To stop: press Ctrl+C"
echo ""

# ============================================================================
# MAINTENANCE: Cleanup on exit
# ============================================================================
cleanup() {
    echo ""
    echo "🛑 Shutting down Sandhi..."
    kill $BACKEND_PID $FRONTEND_PID 2>/dev/null || true
    rm -f /tmp/frontend_dev.pid /tmp/sandhi_backend.pid
    sleep 1
    echo "✓ Done!"
    exit 0
}
trap cleanup EXIT INT TERM

# Keep script running
wait
