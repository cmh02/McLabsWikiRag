#!/bin/sh
set -eu

project_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd) || exit 1

# The Railway volume is mounted here. Infisical may override these values when
# they are defined as project secrets, while these defaults keep the mount
# useful without copying data into the image.
: "${RAG__SEMANTIC_CACHE_DATABASE_PATH:=/app/data/semantic_cache.db}"
: "${RAG__CORPUS_DATABASE_PATH:=/app/data/wiki.db}"
export RAG__SEMANTIC_CACHE_DATABASE_PATH RAG__CORPUS_DATABASE_PATH

: "${INFISICAL_PROJECT_ID:?INFISICAL_PROJECT_ID must be set}"
: "${INFISICAL_ENVIRONMENT:=production}"
: "${INFISICAL_PATH:=/}"

if [ -z "${INFISICAL_TOKEN:-}" ]; then
	if [ -z "${INFISICAL_CLIENT_ID:-}" ] || [ -z "${INFISICAL_CLIENT_SECRET:-}" ]; then
		echo "Set INFISICAL_TOKEN or both INFISICAL_CLIENT_ID and INFISICAL_CLIENT_SECRET" >&2
		exit 1
	fi
	INFISICAL_TOKEN=$(infisical login \
		--method=universal-auth \
		--client-id="$INFISICAL_CLIENT_ID" \
		--client-secret="$INFISICAL_CLIENT_SECRET" \
		--silent \
		--plain)
	export INFISICAL_TOKEN
	unset INFISICAL_CLIENT_ID INFISICAL_CLIENT_SECRET
fi

exec infisical run \
	--projectId="$INFISICAL_PROJECT_ID" \
	--env="$INFISICAL_ENVIRONMENT" \
	--path="$INFISICAL_PATH" \
	-- sh -c '
		unset INFISICAL_TOKEN INFISICAL_CLIENT_ID INFISICAL_CLIENT_SECRET
		exec uv run --no-sync --project "$1" uvicorn src.api:createApp --factory \
			--host 0.0.0.0 --port "$2"
	' sh "$project_dir" "${RAILWAY_API_PORT:-${PORT:-3000}}"
