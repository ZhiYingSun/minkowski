# Minkowski - Video Data Platform Design Doc

## Product Overview

- Platform for uploading phone video clips and vlogs in bulk
- Backend processes audio, video, and metadata to make clips queryable and clusterable
- Mirrors the shape of a real robotics-data platform (large media payloads, batch ingestion, downstream processing)

## Roadmap (Phases)

- Phase 0: Bulk upload backend + frontend. Files land in object storage (MinIO locally, S3 later)
- Phase 1: Queue + workers to process each uploaded video (extract audio, frames, metadata)
- Phase 2: Clustering pipeline over extracted features
- Phase 3: Query API + UX (search clips, browse clusters)

## Phase 0 Scope: Bulk Upload

### Upload Pattern

- Single-presigned-URL-per-file pattern
- Browser uploads directly to object storage; backend never sees the bytes
- Concurrency: 4 in-flight uploads at a time when a user drops N files
- Each file is an independent unit and moves through: pending -> uploading -> uploaded -> failed
- Batch is resilient: a single file failure does not abort the batch; failures are reported back at the end

### Batch Registration

- Frontend sends one batch-register request describing all N files (name, size, content-type)
- Backend returns N presigned PUT URLs in one round trip plus per-file upload IDs
- Backend persists batch + file records before returning URLs so we can track progress
- Open question (workshop later): how to surface per-file rejections within a batch register call vs. failing the whole batch

### Retry Logic (frontend)

- Workshop later, but the shape:
  - Automatic retry per file with a cap on attempts (e.g. 3)
  - Exponential backoff with jitter between attempts
  - Distinguish retryable (network, 5xx, timeout) from terminal (4xx validation) errors
  - Surface "permanently failed" state once cap is hit

### Idempotency / Dedupe

- Same batch or same video uploaded twice should dedupe, not double-create
- v0 dedupe key: (file_name, size_bytes) per user/workspace
- If a duplicate is detected at register-time, return the existing upload record instead of issuing a new presigned URL
- Open question (workshop later): move to content-hash dedupe (sha256 of bytes). Trade-off: stronger correctness vs. requires hashing on client before upload, which is expensive on phone-sized videos
- Batch-level idempotency: client generates a batch idempotency key (UUID) and sends with register; replays return the same batch

### Validation

- File type and size limits enforced server-side at batch-register time
- Decision: validation is server-side only, not client-side, because client-side checks are spoofable. Client may surface a UX hint but the source of truth is the server.
- Limits live in config (e.g. allowed mime types, max bytes per file, max files per batch)

### Progress Reporting

- Per-file progress: bytes uploaded / total bytes (driven by XHR/fetch upload progress events)
- Per-batch progress: aggregate of files (count complete / total, total bytes complete / total)
- UI shows per-file rows with state + progress bar and a batch-level summary bar, similar to common file-upload UIs (Dropbox, Drive)

### State Model

- Batch: pending -> in_progress -> completed | partially_failed | failed
- File: pending -> uploading -> uploaded -> failed (terminal after retry cap)
- States persisted in DB; frontend syncs via response from register + completion callbacks

### Completion Callback

- After a successful PUT to object storage, frontend calls backend to mark the file uploaded
- Backend may verify via HEAD on the object (size match) before flipping to uploaded
- This sets up Phase 1: completion is the trigger for enqueuing processing work

### Storage

- Phase 0: MinIO in docker-compose for local dev
- S3-compatible API so swap to AWS S3 is a config change
- Bucket layout: `videos/{workspace_id}/{upload_id}/{original_filename}` (to be confirmed)

## Out of Scope for Phase 0

- Auth (stub a single workspace/user for now)
- Multipart/chunked uploads (single PUT only; revisit when we hit MinIO/S3 single-PUT size limits)
- Resumable uploads
- Virus scanning
- Any processing of the video bytes (that is Phase 1)

## Open Questions to Revisit

- Content-hash dedupe vs. name+size
- Per-file rejection behavior inside batch register
- Retry policy specifics (cap, backoff curve, jitter)
- Multipart upload threshold
