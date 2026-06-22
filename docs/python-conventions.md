# Python / FastAPI / Pydantic Conventions

## Tooling

- Python 3.12+
- Package + env manager: `uv` (fast, lockfile-based; replaces pip + venv + pip-tools)
- Formatter + linter: `ruff` (replaces black, isort, flake8)
- Type checker: `mypy` or `pyright` in strict mode on `app/`
- Test runner: `pytest` with `pytest-asyncio` and `httpx.AsyncClient` for API tests
- Pre-commit hook running `ruff check --fix`, `ruff format`, and the type checker

## Project Layout

```
app/
  api/           # FastAPI routers, one module per resource (batches.py, uploads.py)
  core/          # config, logging, settings, lifespan
  models/        # SQLAlchemy ORM models (DB-facing)
  schemas/       # Pydantic models (API-facing, request/response)
  services/      # business logic; routers stay thin and call services
  storage/       # MinIO/S3 client wrapper; presigned URL generation
  db/            # session, migrations entrypoint
tests/
  unit/
  integration/
docs/
docker-compose.yml
pyproject.toml
```

- Strict separation between ORM models and Pydantic schemas. Never return ORM objects directly from endpoints.
- Routers are thin: parse input, call a service, return a schema. No business logic in routers.

## FastAPI Patterns

- Use `APIRouter` per resource, mounted in `app/main.py` with a versioned prefix (`/api/v1`)
- Dependency-inject everything testable: DB session, storage client, settings, current user
- Use `response_model=` on every endpoint so responses are validated and OpenAPI is accurate
- Use `status_code=` explicitly (e.g. `201` for creates)
- Async endpoints + async DB driver (`asyncpg` via SQLAlchemy 2.x async)
- Errors via `HTTPException` for expected cases; let unexpected errors bubble to a global exception handler that logs and returns a generic 500
- Structured logging (JSON) with a request_id middleware

## Pydantic Patterns

- Pydantic v2
- Request schemas in `schemas/<resource>.py`, suffixed by intent: `BatchCreate`, `BatchRead`, `FileUploadCreate`, `FileUploadRead`
- Use `Field(...)` with constraints (max_length, ge/le) so validation lives in the schema
- Use `model_config = ConfigDict(from_attributes=True)` on Read schemas to map from ORM
- Use `Literal[...]` and `StrEnum` for state fields, not free strings
- Settings via `pydantic-settings` (`BaseSettings`), loaded from env / `.env`. One `Settings` class, dependency-injected, no module-level globals

## Database

- SQLAlchemy 2.x with `Mapped[]` typed annotations
- Alembic for migrations from day one; never `create_all` in non-test code
- One session per request via FastAPI dependency
- Timestamps (`created_at`, `updated_at`) on every table
- UUIDv7 (or ULID) for primary keys so IDs sort by time

## Idempotency

- Idempotency keys handled in a dedicated service helper, not scattered through routers
- DB-level uniqueness for dedupe keys (e.g. unique constraint on `(workspace_id, file_name, size_bytes)`)

## Testing

- `pytest` fixtures for app, async client, DB session (transactional rollback per test)
- Integration tests hit a real Postgres + real MinIO via docker-compose (or testcontainers), not mocks
- Unit-test services in isolation with fakes for the storage client
- One happy-path + one error-path test per endpoint at minimum

## Other

- No global mutable state. Configuration and clients flow through DI.
- No `print`; use the configured logger.
- Type-annotate all public functions; treat `Any` as a code smell.
- Keep functions small; prefer pure functions in `services/` where possible.
