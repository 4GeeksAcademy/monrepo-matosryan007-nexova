# FastAPI service (services/api). Build context is the REPO ROOT (see docker-compose.yml):
# shared_path.py reaches packages/shared two folders above services/api, so the layout is kept.
# Production image: multi-stage, runtime dependencies only, non-root, listens on 0.0.0.0.

# 1) install dependencies with uv into a virtualenv
FROM python:3.12-slim AS builder
RUN pip install --no-cache-dir uv
ENV VIRTUAL_ENV=/opt/venv
RUN uv venv $VIRTUAL_ENV
ENV PATH="$VIRTUAL_ENV/bin:$PATH"
COPY services/api/requirements.txt /tmp/requirements.txt
RUN uv pip install --no-cache -r /tmp/requirements.txt

# 2) final image: the virtualenv and the code, without uv, pip caches or build files
FROM python:3.12-slim AS runner
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1
RUN useradd --create-home --uid 10001 app \
    && mkdir -p /var/data && chown app:app /var/data
COPY --from=builder /opt/venv /opt/venv
COPY --chown=app:app packages/shared /app/packages/shared
COPY --chown=app:app services/api /app/services/api
WORKDIR /app/services/api
USER app
EXPOSE 8000
# 0.0.0.0: reachable from outside the container. No --reload here (the dev compose file adds it).
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
