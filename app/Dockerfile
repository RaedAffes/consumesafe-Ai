# syntax=docker/dockerfile:1.7

# ---------- Stage 1: build dependencies ----------
FROM python:3.11-slim-bookworm AS builder

ENV PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /build
COPY requirements.txt ./
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ---------- Stage 2: minimal, non-root runtime ----------
# The Debian 12 distroless Python image ships Python 3.11 and runs as UID 65532.
FROM gcr.io/distroless/python3-debian12:nonroot

LABEL org.opencontainers.image.title="ConsumeSafe" \
      org.opencontainers.image.description="Boycott-aware product checks with Tunisian alternatives" \
      org.opencontainers.image.licenses="MIT"

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/usr/local/lib/python3.11/site-packages \
    CONSUMESAFE_DATA_PATH=/app/data/products.json \
    PORT=8080

COPY --from=builder --chown=root:root /install /usr/local
COPY --chown=root:root app.py ./
COPY --chown=root:root data ./data
COPY --chown=root:root templates ./templates
COPY --chown=root:root static ./static

USER nonroot:nonroot
EXPOSE 8080

# Gunicorn writes its worker heartbeat file to /tmp, which Kubernetes mounts as a writable emptyDir.
ENTRYPOINT ["/usr/bin/python3.11", "-B", "-m", "gunicorn"]
CMD ["--bind", "0.0.0.0:8080", "--workers", "1", "--threads", "4", "--worker-tmp-dir", "/tmp", "--access-logfile", "-", "--error-logfile", "-", "--timeout", "30", "app:app"]
