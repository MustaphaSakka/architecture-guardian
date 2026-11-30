# syntax=docker/dockerfile:1

FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH" \
    GUARDIAN_WORKSPACE_ROOT=/app/architecture \
    GUARDIAN_RULES_DIR=/app/rules \
    GUARDIAN_STRUCTURIZR_WAR_PATH=/opt/structurizr/structurizr-2026.09.19.war \
    GUARDIAN_STRUCTURIZR_TIMEOUT_SECONDS=120 \
    GUARDIAN_AI_ENABLED=false \
    GUARDIAN_AI_PROVIDER=opencode_go

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates openjdk-21-jre-headless \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir uv==0.13.10

WORKDIR /app

COPY pyproject.toml uv.lock README.md ./
COPY src ./src
COPY scripts ./scripts
RUN uv sync --frozen --no-dev

COPY architecture ./architecture
COPY rules ./rules
RUN python scripts/install_structurizr.py --dest "$GUARDIAN_STRUCTURIZR_WAR_PATH"

RUN useradd --create-home --uid 10001 guardian \
    && chown -R guardian:guardian /app

USER guardian

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"]

CMD ["uvicorn", "architecture_guardian.main:app", "--host", "0.0.0.0", "--port", "8000"]
