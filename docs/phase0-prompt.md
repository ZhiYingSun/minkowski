# Phase 0 Repo Generation Prompt

Use this prompt to bootstrap the Phase 0 repo. It is a checklist of steps, not code. The implementing agent should follow it top to bottom and stop at any decision that requires the user.

---

You are setting up Phase 0 of the Minkowski video platform. The product spec is in `docs/design.md` and the Python conventions are in `docs/python-conventions.md`. Read both before starting. Do not deviate from them without asking.

Phase 0 goal: a user can drop N videos in the browser, the frontend registers a batch with the backend, gets N presigned URLs, uploads 4 files at a time directly to MinIO, and reports completion. No video processing yet.

## Step 1: Project scaffolding

- Initialize a `uv` project (`pyproject.toml`, `uv.lock`)
- Add dependencies: `fastapi`, `uvicorn[standard]`, `pydantic`, `pydantic-settings`, `sqlalchemy[asyncio]`, `asyncpg`, `alembic`, `boto3` (or `aioboto3`) for S3-compatible API, `python-multipart`
- Add dev dependencies: `ruff`, `mypy` (or `pyright`), `pytest`, `pytest-asyncio`, `httpx`, `testcontainers` (optional)
- Create the directory layout from the conventions doc (`app/api`, `app/core`, `app/models`, `app/schemas`, `app/services`, `app/storage`, `app/db`, `tests/`)
- Add `ruff` config, type-checker config, and a `pre-commit` config in `pyproject.toml`
- Add a `Makefile` or `justfile` with: `dev`, `test`, `lint`, `typecheck`, `migrate`

## Step 2: Local infra

- Add `docker-compose.yml` with two services: Postgres 16 and MinIO (with default bucket auto-created via a `mc` init container)
- Document `make up` / `make down` in the README
- Export MinIO credentials and bucket name via env vars consumed by `Settings`

## Step 3: Config + app skeleton

- Build `Settings` (pydantic-settings) with: database URL, MinIO endpoint/key/secret/bucket, allowed mime types, max file size, max files per batch
- Wire `app/main.py` with FastAPI, CORS for the frontend dev origin, versioned router prefix `/api/v1`, request-id middleware, structured JSON logging, global exception handler, healthcheck endpoint
- Set up SQLAlchemy async engine + session dependency
- Set up Alembic with async support

## Step 4: Data model

- `Batch` table: id (UUID), workspace_id, idempotency_key (unique per workspace), state, created_at, updated_at
- `FileUpload` table: id (UUID), batch_id (FK), file_name, size_bytes, content_type, state, object_key, error_message (nullable), created_at, updated_at
- Unique constraint on `(workspace_id, file_name, size_bytes)` for v0 dedupe (workshop content-hash later)
- Generate the first Alembic migration

## Step 5: Storage layer

- `app/storage/client.py`: thin wrapper around the S3-compatible client, constructed from `Settings`
- Functions: `generate_presigned_put_url(object_key, content_type, expires_in)` and `head_object(object_key)`
- Bucket layout: `videos/{workspace_id}/{upload_id}/{original_filename}`

## Step 6: Services

- `BatchService.register_batch(workspace_id, idempotency_key, files: list[FileSpec]) -> BatchRegisterResult`
  - Validates per-file mime type and size against `Settings`
  - Handles batch-level idempotency: if the idempotency key has been seen for this workspace, return the existing batch unchanged
  - Handles file-level dedupe by (name, size): existing files reuse their record + a fresh presigned URL only if not already uploaded
  - Creates rows in `pending` state and returns presigned URLs
- `UploadService.mark_uploaded(file_upload_id)`
  - Verifies the object exists in MinIO via `head_object` and that size matches
  - Transitions the file to `uploaded`; recomputes batch state (in_progress / completed / partially_failed)
- `UploadService.mark_failed(file_upload_id, error_message)`

## Step 7: API

- `POST /api/v1/batches` - register a batch
  - Request: `BatchCreate { idempotency_key, files: [{ file_name, size_bytes, content_type }] }`
  - Response: `BatchRegisterResult { batch_id, state, files: [{ id, file_name, state, presigned_url | null, dedupe_of | null, rejected_reason | null }] }`
- `POST /api/v1/uploads/{file_upload_id}/complete` - mark uploaded
- `POST /api/v1/uploads/{file_upload_id}/failed` - mark failed (frontend reports terminal failures after retry cap)
- `GET /api/v1/batches/{batch_id}` - batch + file status (for progress polling fallback)
- `GET /api/v1/videos` - list-back endpoint for the walking skeleton: returns uploaded videos with state and basic fields (id, file_name, size_bytes, content_type, state, created_at). Paginated with limit/offset.
- Workspace is stubbed (single hardcoded workspace ID) until auth lands

## Step 8: Tests

- Unit tests for `BatchService` covering: happy path, idempotent replay, dedupe hit, mime/size rejection
- Integration tests using a real Postgres + real MinIO (docker-compose or testcontainers) covering: full register -> PUT -> complete flow
- One end-to-end test that registers a batch of 3 files, simulates 2 successful PUTs and 1 failure, and asserts batch ends in `partially_failed`

## Step 9: README

- How to run locally (`make up`, `make migrate`, `make dev`)
- API overview with a sample register/complete sequence
- Pointer to `docs/design.md` and `docs/python-conventions.md`

## Step 10: Frontend

- Frontend is its own prompt: `docs/phase0-frontend-prompt.md`. Stub `curl` examples in the README so the backend is exercisable without the UI.

## Explicitly out of scope for Phase 0

- Auth / multi-tenant
- Multipart / chunked / resumable upload (Phase 1)
- Checksum integrity beyond size match (Phase 1)
- Rich ingest metadata: GPS, device, duration, resolution (Phase 1)
- Content-hash dedupe (workshop later)
- Worker queue and ffmpeg/CLIP embeddings (Phase 2)
- Clustering (Phase 3)
- Query layer (Phase 4)
- Observability + chaos (Phase 5)
- Frontend retry policy specifics (workshop later; backend should be retry-friendly: idempotent completion, idempotent register)

## Stop and ask the user before

- Choosing between `boto3` vs `aioboto3` if either has a sharp edge
- Changing the dedupe key shape
- Adding any dependency not listed above
