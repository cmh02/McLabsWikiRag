FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1
ENV UV_NO_SYNC=1
WORKDIR /app

COPY --from=ghcr.io/astral-sh/uv:0.9.18 /uv /usr/local/bin/uv

COPY src/pyproject.toml src/uv.lock src/__init__.py src/api.py src/start.sh src/
COPY src/rag/ src/rag/
RUN uv sync --project src --locked --no-dev
COPY data/embeddings/ data/embeddings/

EXPOSE 3000
CMD ["sh", "src/start.sh"]
