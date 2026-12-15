#!/bin/sh
# Start the wheat app (React screens + FastAPI) on http://localhost:8000. Set PORT to change the port.
cd "$(dirname "$0")"
exec .venv/bin/uvicorn api.main:app --host 127.0.0.1 --port "${PORT:-8000}"
