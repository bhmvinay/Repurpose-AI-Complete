#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
python3 -m venv backend/.venv 2>/dev/null || true
backend/.venv/bin/pip install -r backend/requirements.txt
cp -n backend/.env.example backend/.env || true
mkdir -p backend/uploads
( cd backend && source .venv/bin/activate && uvicorn app.main:app --reload --host 127.0.0.1 --port 8000 ) &
cd frontend
[ -d node_modules ] || npm install
cp -n .env.example .env.local || true
npm run dev
