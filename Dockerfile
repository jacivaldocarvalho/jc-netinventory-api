FROM python:3.12-slim AS builder

ENV PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /build

RUN python -m venv /opt/venv

ENV PATH="/opt/venv/bin:${PATH}"

COPY requirements.txt .

RUN python -m pip install --no-cache-dir -r requirements.txt


FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1 \
    PATH="/opt/venv/bin:${PATH}"

LABEL org.opencontainers.image.title="JC NetInventory API" \
      org.opencontainers.image.description="REST API for network infrastructure inventory management" \
      org.opencontainers.image.version="0.2.0" \
      org.opencontainers.image.authors="Jacivaldo Carvalho" \
      org.opencontainers.image.source="https://github.com/jacivaldocarvalho/jc-netinventory-api" \
      org.opencontainers.image.licenses="MIT"

RUN groupadd --gid 10001 appuser \
    && useradd --uid 10001 \
        --gid appuser \
        --no-create-home \
        --shell /usr/sbin/nologin \
        appuser

WORKDIR /app

COPY --from=builder /opt/venv /opt/venv

COPY app/ ./app/
COPY migrations/ ./migrations/
COPY alembic.ini LICENSE ./

USER appuser

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
