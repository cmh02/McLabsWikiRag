# MCLabs Wiki RAG

The backend exposes one HTTP endpoint, `GET /api/health_check`, which returns `{"status":"ok"}`.
The Google Gemini and FAISS RAG pipeline is available to backend Python code.
The standalone Discord bot responds to `/ping`.

## Run with uv

Each component is an independent uv project with its own lockfile and virtual
environment. Run each command from its component directory:

| Component | Command | Configuration |
|---|---|---|
| [Backend](backend/) | `sh start.sh` | No credentials needed for the health endpoint. |
| [Discord bot](discordbot/README.md) | `uv run bot.py` | Set `DISCORD_BOT_TOKEN`. |
| [Offline index builder](offline/README.md) | `uv run mclabs-index --help` | Set Gemini credentials and choose what to index. |

## Backend

The server listens on port 3000 by default. Set `PORT` or `RAILWAY_API_PORT`
to override it.

When running from `backend/`, set `RAILWAY_DATA_DIRECTORY=../data` to use the
repository's existing embeddings. Alternatively, run `sh backend/start.sh` from
the repository root to keep the original default data location.

RAG is not initialized by the API. See the [RAG documentation](backend/rag/RAG.md)
for pipeline configuration, index preparation, and retrieval behavior.

Routes are grouped under `/api`. The public `/api/health_check` route is rate
limited but requires no credentials. The `/api/rag` and
`/api/rag/server_status` routers are scaffolds with no endpoints yet. New RAG
routes inherit authentication: set `API_TOKEN` on the server and send its
raw value in the `Authorization` header (no `Bearer` prefix). Declare leaf
routes before their router is included by its parent.

The default limit is 60 requests per minute per endpoint and client IP, with
HTTP 429 and `Retry-After` when exceeded. To override it, place
`@limiter.limit("10/minute")` below the route decorator and accept `request: Request`
and `response: Response` in the handler (or return a `Response` directly).
Counters are in memory and are not shared across workers or replicas. Behind a
proxy, configure Uvicorn to trust forwarded addresses only from known proxies.

Build the backend container from the repository root with
`docker build -f backend/backend.DockerFile -t mclabs-backend .`.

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
