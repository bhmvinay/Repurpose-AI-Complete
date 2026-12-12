$ErrorActionPreference="Stop"; Set-Location $PSScriptRoot
if (!(Test-Path "backend/.venv")) { python -m venv backend/.venv }
& backend/.venv/Scripts/python.exe -m pip install --upgrade pip
& backend/.venv/Scripts/pip.exe install -r backend/requirements.txt
if (!(Test-Path "backend/.env")) { Copy-Item backend/.env.example backend/.env }
if (!(Test-Path "backend/uploads")) { New-Item -ItemType Directory backend/uploads | Out-Null }
Start-Process powershell -ArgumentList "-NoExit","-Command","Set-Location '$PSScriptRoot/backend'; & .venv/Scripts/Activate.ps1; uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"
Set-Location frontend
if (!(Test-Path "node_modules")) { npm install }
if (!(Test-Path ".env.local")) { Copy-Item .env.example .env.local }
npm run dev
