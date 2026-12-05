#!/bin/sh
exec uvicorn src.api:app --host 0.0.0.0 --port "${RAILWAY_API_PORT:-${PORT:-3000}}"
