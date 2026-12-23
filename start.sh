#!/bin/bash
ROOT="$(cd "$(dirname "$0")" && pwd)"

echo "Starting AI Enterprise Operations Agent..."
echo "============================================"

fuser -k 8000/tcp 2>/dev/null
fuser -k 3000/tcp 2>/dev/null

echo "⚙️  Starting Backend on http://localhost:8000"
cd "$ROOT/backend"
source "$ROOT/venv/bin/activate"
PYTHONPATH="$ROOT/backend" uvicorn main:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

echo "Waiting for backend to start..."
sleep 4

echo " Starting Frontend on http://localhost:3000"
cd "$ROOT/frontend"
npm run dev &
FRONTEND_PID=$!

echo ""
echo " Backend  → http://localhost:8000"
echo " Frontend → http://localhost:3000"
echo " API Docs → http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop both servers."

trap "echo ' Stopping...'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" SIGINT SIGTERM
wait
