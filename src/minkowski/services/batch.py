"""BatchService: register a batch with idempotency, dedupe, and validation."""

from __future__ import annotations

from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from minkowski.core.config import Settings
from minkowski.models.batch import Batch, BatchState
from minkowski.models.file_upload import FileUpload, FileUploadState
from minkowski.schemas.batch import (
    BatchRegisterResult,
    FileRegisterResult,
    FileSpec,
    RejectedReason,
)
from minkowski.services.state import compute_batch_state
from minkowski.storage.client import StorageClient, build_object_key


class BatchService:
    def __init__(self, settings: Settings, storage: StorageClient) -> None:
        self._settings = settings
        self._storage = storage

    # ---- validation -----------------------------------------------------

    def _validate(self, spec: FileSpec) -> RejectedReason | None:
        if spec.size_bytes <= 0:
            return "empty_file"
        if spec.size_bytes > self._settings.max_file_size_bytes:
            return "file_too_large"
        if spec.content_type not in self._settings.allowed_mime_types:
            return "unsupported_mime_type"
        return None

    # ---- lookups --------------------------------------------------------

    async def _find_batch_by_idempotency_key(
        self, session: AsyncSession, workspace_id: UUID, idempotency_key: str
    ) -> Batch | None:
        stmt = (
            select(Batch)
            .where(
                Batch.workspace_id == workspace_id,
                Batch.idempotency_key == idempotency_key,
            )
            .options(selectinload(Batch.files))
        )
        return (await session.execute(stmt)).scalar_one_or_none()

    async def _find_existing_file(
        self,
        session: AsyncSession,
        workspace_id: UUID,
        file_name: str,
        size_bytes: int,
    ) -> FileUpload | None:
        stmt = select(FileUpload).where(
            FileUpload.workspace_id == workspace_id,
            FileUpload.file_name == file_name,
            FileUpload.size_bytes == size_bytes,
        )
        return (await session.execute(stmt)).scalar_one_or_none()

    # ---- register -------------------------------------------------------

    async def register_batch(
        self,
        session: AsyncSession,
        workspace_id: UUID,
        idempotency_key: str,
        files: list[FileSpec],
    ) -> BatchRegisterResult:
        """Register a batch of files and return per-file registration results.

        Handles three concerns in order:
          1. Batch-level idempotency: replaying with the same key returns
             the existing batch, with fresh presigned URLs for any files
             still awaiting upload.
          2. Server-side validation of each file's mime type and size.
             Client-side checks are advisory; the server is authoritative.
          3. File-level dedupe on (workspace_id, file_name, size_bytes):
             existing files are returned via ``dedupe_of`` without
             creating new rows.
        """
        existing = await self._find_batch_by_idempotency_key(session, workspace_id, idempotency_key)
        if existing is not None:
            return self._replay_result(existing)

        batch = Batch(
            workspace_id=workspace_id,
            idempotency_key=idempotency_key,
            state=BatchState.PENDING,
        )
        session.add(batch)
        await session.flush()  # allocate batch.id

        results: list[FileRegisterResult] = []
        for spec in files:
            rejection = self._validate(spec)
            if rejection is not None:
                results.append(
                    FileRegisterResult(
                        id=None,
                        file_name=spec.file_name,
                        size_bytes=spec.size_bytes,
                        content_type=spec.content_type,
                        rejected_reason=rejection,
                    )
                )
                continue

            dedupe_target = await self._find_existing_file(
                session, workspace_id, spec.file_name, spec.size_bytes
            )
            if dedupe_target is not None:
                results.append(
                    FileRegisterResult(
                        id=dedupe_target.id,
                        file_name=spec.file_name,
                        size_bytes=spec.size_bytes,
                        content_type=spec.content_type,
                        state=dedupe_target.state,
                        dedupe_of=dedupe_target.id,
                    )
                )
                continue

            file_id = uuid4()
            object_key = build_object_key(workspace_id, file_id, spec.file_name)
            file_upload = FileUpload(
                id=file_id,
                batch_id=batch.id,
                workspace_id=workspace_id,
                file_name=spec.file_name,
                size_bytes=spec.size_bytes,
                content_type=spec.content_type,
                object_key=object_key,
                state=FileUploadState.PENDING,
            )
            session.add(file_upload)

            presigned = self._storage.generate_presigned_put_url(
                object_key, spec.content_type, spec.size_bytes
            )
            results.append(
                FileRegisterResult(
                    id=file_id,
                    file_name=spec.file_name,
                    size_bytes=spec.size_bytes,
                    content_type=spec.content_type,
                    state=FileUploadState.PENDING,
                    presigned_url=presigned,
                )
            )

        await session.commit()
        return BatchRegisterResult(batch_id=batch.id, state=batch.state, files=results)

    def _replay_result(self, batch: Batch) -> BatchRegisterResult:
        """Rebuild a register response for an already-existing batch.

        Presigned URLs from the original response may have expired, so
        we regenerate one for every file that is still awaiting upload.
        """
        files: list[FileRegisterResult] = []
        for f in batch.files:
            presigned = (
                self._storage.generate_presigned_put_url(f.object_key, f.content_type, f.size_bytes)
                if f.state in (FileUploadState.PENDING, FileUploadState.UPLOADING)
                else None
            )
            files.append(
                FileRegisterResult(
                    id=f.id,
                    file_name=f.file_name,
                    size_bytes=f.size_bytes,
                    content_type=f.content_type,
                    state=f.state,
                    presigned_url=presigned,
                )
            )
        return BatchRegisterResult(batch_id=batch.id, state=batch.state, files=files)

    # ---- lookup for API -------------------------------------------------

    async def get_batch(self, session: AsyncSession, batch_id: UUID) -> Batch | None:
        stmt = select(Batch).where(Batch.id == batch_id).options(selectinload(Batch.files))
        return (await session.execute(stmt)).scalar_one_or_none()

    async def refresh_state(self, session: AsyncSession, batch: Batch) -> BatchState:
        """Recompute and persist the batch's aggregate state."""
        new_state = compute_batch_state(batch.files)
        if new_state != batch.state:
            batch.state = new_state
            await session.commit()
        return batch.state
