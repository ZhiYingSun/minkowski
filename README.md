# Minkowski

Video data platform: bulk upload, processing, clustering, query.

See `docs/design.md` for the design and roadmap. Phase 0 backend steps are in `docs/phase0-prompt.md` and the frontend in `docs/phase0-frontend-prompt.md`.

## Prerequisites

- Python 3.13
- `uv` (https://docs.astral.sh/uv/)
- Docker + Docker Compose

## Quickstart

```sh
cp .env.example .env       # tweak if needed
make up                    # start postgres + minio + bucket init
make install               # sync deps into .venv
make migrate               # apply alembic migrations (none yet)
make dev                   # run FastAPI on :8000
```

- Health check: http://localhost:8000/healthz
- OpenAPI docs: http://localhost:8000/docs
- MinIO console: http://localhost:9001 (minioadmin / minioadmin)

## Common tasks

| Command          | What it does                                    |
| ---------------- | ----------------------------------------------- |
| `make dev`       | uvicorn reload server                           |
| `make test`      | pytest                                          |
| `make lint`      | ruff check + format check                       |
| `make format`    | ruff format + auto-fix                          |
| `make typecheck` | mypy strict on `src/` and `tests/`              |
| `make migrate`   | apply alembic migrations to head                |
| `make up`        | start docker compose (postgres + minio)         |
| `make down`      | stop docker compose                             |
| `make reset`     | stop docker compose and drop volumes (destructive) |

## Layout

```
src/minkowski/
  api/          FastAPI routers, one per resource
  core/         config, logging, middleware
  db/           Base, async session
  models/       SQLAlchemy ORM models
  schemas/      Pydantic request/response models
  services/     business logic
  storage/      S3-compatible client wrapper
  main.py       app factory + healthz
tests/
migrations/     alembic
docs/
docker-compose.yml
Makefile
```
