#!/bin/sh
set -eu

# The entrypoint is copied to /app, which is also the uv project root and the
# process working directory. Keeping these paths identical avoids import and
# virtual-environment ambiguity.
project_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd) || exit 1

# Point the RAG databases at the Railway volume. Infisical can override these
# values with absolute paths if a different layout is desired.
: "${RAG__SEMANTIC_CACHE_DATABASE_PATH:=/app/data/semantic_cache.db}"
: "${RAG__CORPUS_DATABASE_PATH:=/app/data/wiki.db}"
export RAG__SEMANTIC_CACHE_DATABASE_PATH RAG__CORPUS_DATABASE_PATH

# These identifiers select the Infisical project/environment/path. They are
# routing metadata; the Universal Auth credentials below are the secrets.
: "${INFISICAL_PROJECT_ID:?INFISICAL_PROJECT_ID must be set}"
: "${INFISICAL_ENVIRONMENT:=production}"
: "${INFISICAL_PATH:=/}"

# Authenticate non-interactively with the machine identity configured in
# Railway. The short-lived session token is kept only for the Infisical launch
# chain; the wrapper below removes it before starting the Python application.
: "${INFISICAL_CLIENT_ID:?INFISICAL_CLIENT_ID must be set}"
: "${INFISICAL_CLIENT_SECRET:?INFISICAL_CLIENT_SECRET must be set}"
INFISICAL_TOKEN=$(infisical login \
	--method=universal-auth \
	--client-id="$INFISICAL_CLIENT_ID" \
	--client-secret="$INFISICAL_CLIENT_SECRET" \
	--silent \
	--plain)
export INFISICAL_TOKEN
unset INFISICAL_CLIENT_ID INFISICAL_CLIENT_SECRET

# Fetch the selected Infisical secrets and launch a short-lived shell wrapper.
# The wrapper unsets Infisical authentication variables before exec'ing uvicorn,
# so the application receives API/Gemini settings but not vault credentials.
exec infisical run \
	--projectId="$INFISICAL_PROJECT_ID" \
	--env="$INFISICAL_ENVIRONMENT" \
	--path="$INFISICAL_PATH" \
	-- sh -c '
		unset INFISICAL_TOKEN INFISICAL_CLIENT_ID INFISICAL_CLIENT_SECRET
		exec uv run --no-sync --project "$1" uvicorn src.api:createApp --factory \
			--host 0.0.0.0 --port "$2"
	' sh "$project_dir" "${RAILWAY_API_PORT:-${PORT:-3000}}"
