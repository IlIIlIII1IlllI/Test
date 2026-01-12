#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -d ".venv" ]; then
  python -m venv .venv
fi

source .venv/Scripts/activate 2>/dev/null || source .venv/bin/activate
python -m pip install -U pip
pip install -r requirements.txt

python -c "import webbrowser; webbrowser.open('http://127.0.0.1:8000')"
python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
