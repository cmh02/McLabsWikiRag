#!/bin/sh
project_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd) || exit 1
exec uv run --project "$project_dir" uvicorn src.api:createApp --factory --host 0.0.0.0 --port "${RAILWAY_API_PORT:-${PORT:-3000}}"
