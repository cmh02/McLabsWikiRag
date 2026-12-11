# MCLabs Wiki RAG

The backend's authenticated health endpoint, `GET /api/health/check`, returns `{"status":"ok"}`.
The Google Gemini and FAISS RAG pipeline is available to backend Python code.
The standalone Discord bot responds to `/ping`.

## Run with uv

Each component is an independent uv project with its own lockfile and virtual
environment. Run each command from its component directory:

| Component | Command | Configuration |
|---|---|---|
| [Backend](backend/) | Docker/`start.sh` | Inject secrets with Infisical. |
| [Discord bot](discordbot/README.md) | `uv run bot.py` | Set `DISCORD_BOT_TOKEN`. |
| [Offline index builder](offline/README.md) | `uv run mclabs-index --help` | Set Gemini credentials and choose what to index. |

## Backend

The server listens on port 3000 by default. Set `PORT` or `RAILWAY_API_PORT`
to override it.

The production image mounts a Railway volume at `/app/data`; upload the
`semantic_cache.db` and `wiki.db` files there. The image does not contain
repository data files.

Ordinary backend settings live in [backend/config.yml](backend/config.yml) and
are copied to `/app/config.yml` in the image. Pydantic loads and validates that
file automatically at startup. Infisical supplies only secrets such as
`MONGO__CONNECTION_STRING`, `RAG__API_KEY`, and `API_TOKEN`; startup fails if a
required config value or secret is missing.

RAG is not initialized by the API. See the [RAG documentation](backend/rag/RAG.md)
for pipeline configuration, index preparation, and retrieval behavior.

Every request, including the health probe, must send the raw `API_TOKEN` value
in a single `Authorization` header (no `Bearer` prefix). Inject a high-entropy
token into the process environment, not YAML. The server will not start
without a valid token. HTTP requests without valid credentials receive
`401 Unauthorized` before routing or application rate limiting.

Configure health probes to send the same header. A platform HTTP health check
that cannot send custom headers cannot use this endpoint; use an authenticated
monitor instead. Send credentials only over HTTPS outside local development.

The default limit is 60 requests per minute per endpoint and client IP, with
HTTP 429 and `Retry-After` when exceeded. To override it, place
`@limiter.limit("10/minute")` below the route decorator and accept `request: Request`
and `response: Response` in the handler (or return a `Response` directly).
Counters are in memory and are not shared across workers or replicas. Behind a
proxy, configure Uvicorn to trust forwarded addresses only from known proxies.

Build the backend container from the repository root with
`docker build -f backend/backend.DockerFile -t mclabs-backend .`.

The container starts through the Infisical CLI. Set `INFISICAL_PROJECT_ID` and
`INFISICAL_ENVIRONMENT` (and optionally `INFISICAL_PATH`) in Railway. Authenticate
with the Universal Auth credentials `INFISICAL_CLIENT_ID` and
`INFISICAL_CLIENT_SECRET`. Store `API_TOKEN`, `RAG__API_KEY`, and the MongoDB
connection string in the selected Infisical project/environment. Infisical
injects those secrets into the application process at startup; ordinary
application settings remain in `config.yml`.

Set the Railway service variable `LOGGING__DISCORD__URL` (replacing
`DISCORD_LOG_WEBHOOK_URL`) to mirror backend application logs to one Discord channel.
Set `LOGGING__CONSOLE_LEVEL` and `LOGGING__DISCORD__LEVEL` independently (both
default to `INFO`). Set `LOGGING__DISCORD__EVENTS` to a JSON array such as
`["backend.online","backend.offline","rag.answer"]` to forward only records with
those exact event tags. An unset or empty list forwards all records at the
configured Discord level, including untagged records and RAG questions and answers.
Use a channel restricted to the people who should see those messages. If unset,
backend logs stay in Railway. Delivery is best-effort; online and graceful
shutdown messages use the same queue, and abrupt stops cannot send an offline notice.

See the [Discord bot README](discordbot/README.md) for bot startup instructions.
