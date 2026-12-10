FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1
ENV UV_NO_SYNC=1
WORKDIR /app

COPY --from=ghcr.io/astral-sh/uv:0.9.18 /uv /usr/local/bin/uv

COPY backend/pyproject.toml backend/uv.lock backend/__init__.py backend/api.py backend/start.sh src/
COPY backend/config.py backend/log_setup.py src/
COPY backend/rag/ src/rag/
COPY backend/routes/ src/routes/
RUN uv sync --project src --locked --no-dev
COPY data/embeddings/ data/embeddings/

EXPOSE 3000
CMD ["sh", "src/start.sh"]
