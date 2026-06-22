# Minkowski - Video Data Platform Design Doc

## Product Overview

- Platform for uploading phone video clips and vlogs in bulk
- Backend processes audio, video, and metadata to make clips queryable and clusterable
- Mirrors the shape of a real robotics-data platform (large media payloads, batch ingestion, downstream processing)

## Roadmap (Phases)

Build it in phases. Phase 0 ships no matter what. Each phase stands on its own and makes the next chunk concrete. Resist building anything fancy in a given phase until the previous one actually round-trips.

- Phase 0 - Walking skeleton. Record on phone -> presigned upload to MinIO -> metadata row in Postgres -> list it back through an API. The "it actually works from my phone" moment. Built dumb and end-to-end. Backend covers the bulk-upload mechanics described below; frontend is a single upload page (separate prompt doc).
- Phase 1 - Real ingest. Chunked / resumable uploads (multipart), idempotency keys that survive a mid-upload client death, checksum verification for integrity. Capture rich metadata at ingest: timestamp, GPS, device, duration, resolution. This is where the "data movement reliable and fast" senior signal lives.
- Phase 2 - Embeddings. On upload completion, enqueue a job. Worker pool picks it up, ffmpeg extracts frames, frames go through CLIP, mean-pooled to one vector per video, stored in pgvector. Jobs are idempotent and retryable. Kill a worker mid-embed and prove the system recovers without dropping or double-processing. Add backpressure so a flood of uploads does not melt the workers.
- Phase 3 - Clustering. k-means first, HDBSCAN later, over the vectors. Store cluster labels. Endpoint to recompute and to browse clusters. The "model clusters the videos" payoff.
- Phase 4 - Query layer. Three modes: structured (SQL over metadata), semantic (text or sample video -> nearest vectors), cluster (browse a group). The senior design point is the hybrid: filter on metadata and rank by similarity in one query. That is the "usable dataset" primitive.
- Phase 5 - Observability + chaos. Prometheus metrics, structured logs, OpenTelemetry traces, one or two SLOs, a dashboard. Then deliberately break things: drop a chunk, slow storage to a crawl, kill a worker mid-embed. Show graceful degradation and recovery. This is the difference between "can build it" and "operates it in production."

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
- This sets up Phase 2: completion is the trigger for enqueuing processing work

### List-back Endpoint (closes the walking skeleton)

- `GET /api/v1/videos` returns the user's uploaded videos with state and basic metadata
- This is what proves end-to-end round-trip: upload from phone -> visible in the list view
- Pagination is fine to stub for v0 (limit/offset, fixed page size)

### Storage

- Phase 0: MinIO in docker-compose for local dev
- S3-compatible API so swap to AWS S3 is a config change
- Bucket layout: `videos/{workspace_id}/{upload_id}/{original_filename}` (to be confirmed)

## Out of Scope for Phase 0

- Auth (stub a single workspace/user for now)
- Multipart/chunked uploads (Phase 1)
- Resumable uploads (Phase 1)
- Checksum-based integrity verification beyond size match (Phase 1)
- Rich metadata capture: GPS, device, duration, resolution (Phase 1, at ingest)
- Virus scanning
- Any processing of the video bytes: ffmpeg, frames, CLIP embeddings (Phase 2)
- Clustering (Phase 3)
- Query layer (Phase 4)
- Metrics, traces, SLOs, chaos (Phase 5)

## Open Questions to Revisit

- Content-hash dedupe vs. name+size
- Per-file rejection behavior inside batch register
- Retry policy specifics (cap, backoff curve, jitter)
- Multipart upload threshold
