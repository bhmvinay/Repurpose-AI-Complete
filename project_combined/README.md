# Repurpose AI — Complete Local Project

Complete project assembled from the uploaded frontend, backend + AI engine, database design, and admin dashboard. It is prepared to run **without Docker**.

## Structure
- `frontend/` — Next.js 15 + React 19 + TypeScript
- `backend/` — FastAPI + AI engine
- `database/` — PostgreSQL, MongoDB and Redis design files
- `admin-dashboard.html` — admin dashboard UI
- `run.bat` / `run.ps1` / `run.sh` — local launchers

## Run in Antigravity
Open this folder as the project root. On Windows run `run.bat` or `run.ps1`. On macOS/Linux run `./run.sh`.

The default local mode uses SQLite, MockAI and eager Celery, so Docker, PostgreSQL and Redis are not required.

Frontend: http://localhost:3000
Backend Swagger: http://localhost:8000/api/docs
Backend health: http://localhost:8000/health

For real OpenAI generation, set `AI_PROVIDER_MODE=live` and `OPENAI_API_KEY` in `backend/.env`.
