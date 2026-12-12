@echo off
setlocal
cd /d %~dp0
if not exist backend\.venv python -m venv backend\.venv
call backend\.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r backend\requirements.txt
if not exist backend\.env copy backend\.env.example backend\.env
if not exist backend\uploads mkdir backend\uploads
start "Repurpose AI Backend" cmd /k "cd /d %~dp0backend && call .venv\Scripts\activate && uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"
cd frontend
if not exist node_modules npm install
if not exist .env.local copy .env.example .env.local
npm run dev
