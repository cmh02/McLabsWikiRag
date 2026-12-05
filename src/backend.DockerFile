FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ src/
COPY data/embeddings/ data/embeddings/

EXPOSE 3000
CMD ["sh", "src/start.sh"]
