"""UploadService: handles per-file completion + failure callbacks."""

from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from minkowski.models.batch import Batch
from minkowski.models.file_upload import FileUpload, FileUploadState
from minkowski.services.state import compute_batch_state

if TYPE_CHECKING:
    from minkowski.storage.client import StorageClient


class UploadNotFoundError(Exception):
    pass


class UploadSizeMismatchError(Exception):
    """Server-side HEAD check disagreed with the registered size."""


class UploadService:
    def __init__(self, storage: StorageClient) -> None:
        self._storage = storage

    async def _get_with_batch(
        self,
        session: AsyncSession,
        file_upload_id: UUID,
        workspace_id: UUID | None = None,
    ) -> FileUpload:
        stmt = (
            select(FileUpload)
            .where(FileUpload.id == file_upload_id)
            .options(selectinload(FileUpload.batch).selectinload(Batch.files))
        )
        if workspace_id is not None:
            stmt = stmt.where(FileUpload.workspace_id == workspace_id)
        file_upload = (await session.execute(stmt)).scalar_one_or_none()
        if file_upload is None:
            raise UploadNotFoundError(str(file_upload_id))
        return file_upload

    async def mark_uploaded(
        self,
        session: AsyncSession,
        file_upload_id: UUID,
        *,
        workspace_id: UUID | None = None,
    ) -> FileUpload:
        """Verify the object exists in storage and flip file state to UPLOADED.

        The HEAD check catches two failure modes: (a) the client thinks
        the PUT succeeded but the object is not actually there, and
        (b) the object exists but has a different size than we
        registered (truncated upload, wrong file, tampering).

        Idempotent: if the file is already UPLOADED, this is a no-op
        that returns the current record.
        """
        file_upload = await self._get_with_batch(session, file_upload_id, workspace_id)
        if file_upload.state == FileUploadState.UPLOADED:
            return file_upload

        info = await self._storage.head_object(file_upload.object_key)
        if info["content_length"] != file_upload.size_bytes:
            file_upload.state = FileUploadState.FAILED
            file_upload.error_message = (
                f"size mismatch: registered {file_upload.size_bytes}, "
                f"stored {info['content_length']}"
            )
            self._recompute_batch_state(file_upload)
            await session.commit()
            raise UploadSizeMismatchError(file_upload.error_message)

        file_upload.state = FileUploadState.UPLOADED
        file_upload.error_message = None
        self._recompute_batch_state(file_upload)
        await session.commit()
        return file_upload

    async def mark_failed(
        self,
        session: AsyncSession,
        file_upload_id: UUID,
        error_message: str,
        *,
        workspace_id: UUID | None = None,
    ) -> FileUpload:
        """Flip a file to FAILED with the client-reported reason.

        Idempotent for already-FAILED files (updates the error message
        but does not change state).
        """
        file_upload = await self._get_with_batch(session, file_upload_id, workspace_id)
        file_upload.state = FileUploadState.FAILED
        file_upload.error_message = error_message
        self._recompute_batch_state(file_upload)
        await session.commit()
        return file_upload

    @staticmethod
    def _recompute_batch_state(file_upload: FileUpload) -> None:
        # ``file_upload`` is already the mutated in-memory copy, so
        # ``file_upload.batch.files`` reflects the pending state change.
        file_upload.batch.state = compute_batch_state(file_upload.batch.files)
