# Phase 0 Frontend Prompt

Use this prompt to bootstrap the Phase 0 frontend. It is a checklist of steps, not code. Stop at any decision that requires the user.

---

You are building the Phase 0 frontend for the Minkowski video platform. The product spec is in `docs/design.md` and the backend contract is in `docs/phase0-prompt.md`. Read both before starting.

Phase 0 frontend goal: a single page where the user can drop or pick video files, see them queued for upload, watch per-file and overall progress, remove files from the upload set before or during upload, and end up with a confirmation that they round-tripped (i.e. they appear in a list of uploaded videos fetched from the backend).

## Step 1: Stack + scaffolding

- Next.js (App Router) + TypeScript
- Tailwind CSS for styling, shadcn/ui for primitives (Button, Card, Progress, Table)
- State: React state + a small Zustand store for the upload queue (avoid prop-drilling progress through the tree)
- Data fetching: native `fetch` for backend calls; `XMLHttpRequest` for the PUT-to-MinIO step (XHR is what exposes upload progress events; `fetch` upload progress is not widely supported yet)
- Single page at `/` is enough for Phase 0; no router beyond that
- Env var for the backend base URL (`NEXT_PUBLIC_API_BASE_URL`)

## Step 2: Page layout

- Header with product name
- Drop zone (also click to pick files), accepts multiple files, accepts video mime types in the file input filter (advisory only - server is the source of truth)
- File list below the drop zone showing each file: name, size (human-readable), state, per-file progress bar, remove button
- Overall progress bar at the top of the list (aggregate bytes complete / total bytes)
- A "Uploaded videos" section below that lists what the backend returns from `GET /api/v1/videos`, refreshed after each batch completes

## Step 3: Upload queue model

- Each file in the queue has: client-side id (uuid), File handle, name, size, mime, state, bytes_uploaded, error, server_file_id (filled in after register), presigned_url (filled in after register), xhr handle (so we can abort on remove)
- States mirror the backend: `pending`, `uploading`, `uploaded`, `failed`, plus a frontend-only `removed` for files the user dropped from the queue before they started uploading
- Single Zustand store owns the queue; selectors keep components from re-rendering on every progress tick

## Step 4: Concurrency

- At most 4 files uploading at once
- Implement as a simple worker loop: when a slot frees up, pick the next `pending` file and start it
- A removed or failed file frees its slot
- Adding more files mid-upload appends to the queue and they start as slots free

## Step 5: Register -> PUT -> complete flow per batch

1. User drops files. They land in the queue as `pending`. The "Upload" button becomes enabled.
2. On click, call `POST /api/v1/batches` with a freshly generated `idempotency_key` (uuid stored on the batch in the store; resending it on retry is what makes the call idempotent) and the file specs (name, size, content-type).
3. Map the response back into the queue: attach `server_file_id`, `presigned_url`, and surface any per-file rejections (validation failures, dedupe hits) inline on the row.
4. The worker loop starts PUTs to the presigned URLs via `XMLHttpRequest`, wiring `xhr.upload.onprogress` to update `bytes_uploaded` in the store.
5. On 2xx, call `POST /api/v1/uploads/{file_upload_id}/complete`. Flip the row to `uploaded`.
6. On terminal failure (after retries), call `POST /api/v1/uploads/{file_upload_id}/failed` with the error. Flip the row to `failed`.
7. When all files are terminal, refetch `GET /api/v1/videos` and update the "Uploaded videos" section.

## Step 6: Retry (frontend)

- Per-file retry with a cap (start with 3) and exponential backoff with jitter (e.g. 500ms, 1500ms, 4500ms +/- 30%)
- Only retry on transient errors: network failure, request timeout, 5xx
- Do not retry on 4xx from MinIO or from the complete callback (those are terminal)
- On terminal failure, expose a manual "Retry" button on the row that resets attempts to 0 and re-runs the flow for that file (it will redo register if the presigned URL has expired)

## Step 7: Remove behavior

- Remove button is always visible on a row
- If `pending`: drop from queue, do nothing on the server
- If `uploading`: call `xhr.abort()`, drop from queue. Optionally fire-and-forget the `failed` callback with reason `user_cancelled` so the backend reflects reality. (Note this in the README; a real product would want explicit cancel semantics.)
- If `uploaded`: removing from the UI list does not delete server-side; surface a toast that explains this for Phase 0 (deletion is a later feature)
- If `failed`: remove from queue only

## Step 8: Progress UI

- Per-file: progress bar from 0 to 100 based on bytes_uploaded / size; state badge to the right (`Pending`, `Uploading 42%`, `Uploaded`, `Failed - <reason>`)
- Overall: progress bar at the top showing aggregate bytes complete / total bytes across the active batch; counter `X of N complete` next to it
- Throttle progress updates to roughly 10/sec per file to keep React from melting on large batches

## Step 9: Error surfacing

- Inline per-row error text for terminal failures (truncated, with a tooltip for the full message)
- Toast for batch-level errors (register call failed entirely, network down, etc.)
- No modal dialogs - they break flow during long uploads

## Step 10: Testing

- Component tests with Vitest + Testing Library for the queue store and the row component
- One Playwright end-to-end test (optional for Phase 0): drop 3 small fixture files, assert all three reach `uploaded` and show up in the list-back section
- Mock the backend with MSW for component tests; hit the real backend for the Playwright test

## Step 11: README additions

- How to run: `pnpm install`, set `NEXT_PUBLIC_API_BASE_URL`, `pnpm dev`
- Note that CORS must be enabled on the backend for the dev origin and on the MinIO bucket for PUT from the browser
- Pointer to `docs/design.md` and the backend prompt

## Explicitly out of scope for Phase 0 frontend

- Auth / login UI
- Multipart / resumable upload UI (Phase 1)
- Resume-after-refresh: closing the tab cancels in-flight uploads
- Drag-to-reorder, batch editing, folder uploads
- Mobile-specific capture flow (record-then-upload). The page should work on mobile Safari/Chrome via the standard file picker, but a dedicated capture UI is later.
- Any view of processing/embeddings/clusters/search (Phases 2-4)

## Stop and ask the user before

- Swapping the framework choice (Next.js / Tailwind / shadcn / Zustand)
- Adding a state machine library (XState) instead of the hand-rolled state field
- Adding service workers or anything that persists upload state across refresh
