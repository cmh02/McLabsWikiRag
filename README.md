# MCLabs Wiki RAG

The backend exposes one HTTP endpoint, `GET /`, which returns `{"status":"ok"}`.
The Google Gemini and FAISS RAG pipeline is available to backend Python code.
The standalone Discord bot responds to `/ping`.

## Run with uv

Each component is an independent uv project with its own lockfile and virtual
environment. Run each command from its component directory:

| Component | Command | Configuration |
|---|---|---|
| [Backend](src/) | `sh start.sh` | No credentials needed for the health endpoint. |
| [Discord bot](discordbot/README.md) | `uv run bot.py` | Set `DISCORD_BOT_TOKEN`. |
| [Offline index builder](offline/README.md) | `uv run mclabs-index --help` | Set Gemini credentials and choose what to index. |

## Backend

The server listens on port 3000 by default. Set `PORT` or `RAILWAY_API_PORT`
to override it.

When running from `src/`, set `RAILWAY_DATA_DIRECTORY=../data` to use the
repository's existing embeddings. Alternatively, run `sh src/start.sh` from
the repository root to keep the original default data location.

RAG loads at startup when `GOOGLE_GEMINI_API_KEY` is set and `CONFIG_AI` is
enabled. See the [RAG documentation](src/rag/RAG.md) for configuration, index
preparation, and retrieval behavior.

Build the backend container from the repository root with
`docker build -f src/backend.DockerFile -t mclabs-backend .`.

See the [Discord bot README](discordbot/README.md) for bot startup instructions.
