# syntax=docker/dockerfile:1.7

# ---------- builder: resolve dependências com uv a partir do uv.lock ----------
FROM python:3.12.14-slim-trixie AS builder

COPY --from=ghcr.io/astral-sh/uv:0.13.15 /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_NO_DEV=1 \
    UV_PYTHON_DOWNLOADS=0 \
    UV_PROJECT_ENVIRONMENT=/opt/venv

WORKDIR /app

RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-install-project

# ---------- runtime: só o venv e o código da aplicação ----------
FROM python:3.12.14-slim-trixie AS runtime

ARG VERSION=dev
ARG COMMIT_SHA=unknown
LABEL org.opencontainers.image.title="encontros-tech" \
      org.opencontainers.image.description="Divulgação de eventos de tecnologia" \
      org.opencontainers.image.version="${VERSION}" \
      org.opencontainers.image.revision="${COMMIT_SHA}"

RUN groupadd --system --gid 1001 app && \
    useradd --system --uid 1001 --gid app --no-create-home --shell /usr/sbin/nologin app

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8000 \
    LOG_FORMAT=simple

WORKDIR /app

COPY --from=builder /opt/venv /opt/venv
COPY src/ ./

USER app

EXPOSE 8000

# /metrics não toca no banco: o healthcheck mede o processo, não o Postgres
HEALTHCHECK --interval=30s --timeout=3s --start-period=15s --retries=3 \
  CMD ["python", "-c", "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/metrics', timeout=2).status == 200 else 1)"]

ENTRYPOINT ["gunicorn"]
CMD ["--bind", "0.0.0.0:8000", "--workers", "2", "--access-logfile", "-", "main:app"]
