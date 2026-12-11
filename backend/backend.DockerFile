FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1
ENV UV_NO_SYNC=1
ENV UV_COMPILE_BYTECODE=1
WORKDIR /app

COPY --from=ghcr.io/astral-sh/uv:0.9.18 /uv /usr/local/bin/uv

RUN apt-get update \
	&& apt-get install -y --no-install-recommends bash ca-certificates curl \
	&& curl -1sLf 'https://artifacts-cli.infisical.com/setup.deb.sh' | bash \
	&& apt-get update \
	&& apt-get install -y --no-install-recommends infisical \
	&& apt-get purge -y --auto-remove curl \
	&& rm -rf /var/lib/apt/lists/*

COPY backend/pyproject.toml backend/uv.lock src/
RUN uv sync --project src --locked --no-dev --no-install-project

COPY backend/__init__.py backend/api.py backend/auth.py backend/start.sh src/
COPY backend/config.py backend/log_setup.py src/
COPY backend/rag/ src/rag/
COPY backend/routes/ src/routes/
RUN uv sync --project src --locked --no-dev

EXPOSE 3000
CMD ["sh", "src/start.sh"]
