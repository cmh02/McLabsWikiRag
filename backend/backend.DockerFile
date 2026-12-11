FROM python:3.11-slim

# Keep Python output visible in Railway logs and ask uv to precompile installed
# modules so cold starts do less work.
ENV PYTHONUNBUFFERED=1
ENV UV_NO_SYNC=1
ENV UV_COMPILE_BYTECODE=1

# Keep the project root separate from the source package. This places the uv
# virtual environment and metadata at /app instead of nesting them under /app/src.
WORKDIR /app

# Copy the pinned uv executable without installing a second Python toolchain.
COPY --from=ghcr.io/astral-sh/uv:0.9.18 /uv /usr/local/bin/uv

# Install Infisical only in the image layer that needs network/package tools.
# Bash is explicit because the official Debian repository installer invokes it.
RUN apt-get update \
	&& apt-get install -y --no-install-recommends bash ca-certificates curl \
	&& curl -1sLf 'https://artifacts-cli.infisical.com/setup.deb.sh' | bash \
	&& apt-get update \
	&& apt-get install -y --no-install-recommends infisical \
	&& apt-get purge -y --auto-remove curl \
	&& rm -rf /var/lib/apt/lists/*

# Copy dependency metadata first so source edits do not invalidate this layer.
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

# Copy application code only after dependency installation. The package remains
# importable as src.api from the /app working directory.
COPY backend/__init__.py backend/api.py backend/auth.py backend/config.py backend/log_setup.py ./src/
COPY backend/rag/ ./src/rag/
COPY backend/routes/ ./src/routes/
COPY backend/start.sh ./start.sh

# Install the local project into the already-populated environment and verify
# the lockfile still describes the complete application installation.
RUN uv sync --locked --no-dev

# Railway should mount its persistent volume at this path; database files are
# intentionally supplied by the volume rather than baked into the image.
VOLUME ["/app/data"]
EXPOSE 3000

# Use the shell entrypoint so Infisical can inject secrets before uvicorn starts.
CMD ["sh", "/app/start.sh"]
