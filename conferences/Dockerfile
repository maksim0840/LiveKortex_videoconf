FROM python:3.12-slim-bookworm AS dependencies

WORKDIR /build
COPY conferences/requirements.txt ./requirements.txt
RUN python -m pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.12-slim-bookworm AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/conferences/src:/app/common/generated:/app/common/src

RUN useradd --create-home --uid 10001 app
COPY --from=dependencies /install /usr/local
WORKDIR /app/conferences
COPY --chown=app:app conferences/src ./src
COPY --chown=app:app conferences/migrations ./migrations
COPY --chown=app:app conferences/alembic.ini ./alembic.ini
COPY --chown=app:app common/generated /app/common/generated
COPY --chown=app:app common/src /app/common/src
USER app

EXPOSE 50052
CMD ["python", "-m", "app.main"]
