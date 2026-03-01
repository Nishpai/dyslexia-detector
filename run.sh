#!/usr/bin/env sh
# Run frontend and backend together (use from Git Bash or WSL)
# Backend: Python 3 (FastAPI). Frontend: Node (Vite).

ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

echo "Installing dependencies if needed..."
(cd backend && pip3 install -r requirements.txt -q)
(cd frontend && npm install)

echo "Starting backend (Python 3) on http://localhost:3001 ..."
(cd backend && python3 -m uvicorn main:app --reload --port 3001) &
BACKEND_PID=$!

echo "Starting frontend on http://localhost:5173 ..."
(cd frontend && npm run dev) &
FRONTEND_PID=$!

cleanup() {
  kill $BACKEND_PID 2>/dev/null
  kill $FRONTEND_PID 2>/dev/null
  exit 0
}
trap cleanup INT TERM

echo "Backend PID: $BACKEND_PID | Frontend PID: $FRONTEND_PID"
echo "Press Ctrl+C to stop both."
wait
