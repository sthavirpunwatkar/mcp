FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential pkg-config libcairo2-dev libpango1.0-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src ./src

CMD ["sh", "-c", "fastmcp run src/manim_server.py:mcp --transport http --host 0.0.0.0 --port ${PORT:-8000}"]