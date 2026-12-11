FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1
WORKDIR /app

COPY --from=ghcr.io/astral-sh/uv:0.9.18 /uv /usr/local/bin/uv
COPY discordbot/pyproject.toml discordbot/uv.lock ./
RUN uv sync --locked --no-dev

COPY discordbot/bot.py .
CMD [".venv/bin/python", "bot.py"]
