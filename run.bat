@echo off
setlocal
cd /d %~dp0

echo [PBN] Starting...

if not exist .venv (
  echo [PBN] Creating venv...
  python -m venv .venv || goto :error
)

call .venv\Scripts\activate || goto :error
python -m pip install -U pip || goto :error
pip install -r requirements.txt || goto :error

echo [PBN] Opening browser...
start "PBN" http://127.0.0.1:8000

echo [PBN] Starting server (no reload)...
python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000

goto :eof

:error
echo.
echo [PBN] ERROR occurred. See messages above.
pause
exit /b 1
