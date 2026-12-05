# MCLabs Wiki RAG

The backend exposes one HTTP endpoint, `GET /`, which returns `{"status":"ok"}`.
The Google Gemini and FAISS RAG pipeline is available to backend Python code.
The standalone Discord bot responds to `/ping`.

## Run the backend

```sh
python -m pip install -r requirements.txt
sh src/start.sh
```

The server listens on port 3000 by default. Set `PORT` or `RAILWAY_API_PORT`
to override it.

RAG loads at startup when `GOOGLE_GEMINI_API_KEY` is set and `CONFIG_AI` is
enabled. See the [RAG documentation](src/rag/RAG.md) for configuration, index
preparation, and retrieval behavior.

Build the backend container from the repository root with
`docker build -f src/backend.DockerFile -t mclabs-backend .`.

See the [Discord bot README](discordbot/README.md) for bot startup instructions.
