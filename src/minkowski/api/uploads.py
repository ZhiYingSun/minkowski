"""Per-file upload completion + failure callbacks."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, HTTPException, status

from minkowski.api.deps import UploadServiceDep, WorkspaceDep
from minkowski.db.session import SessionDep
from minkowski.schemas.upload import FileUploadRead, UploadFailedPayload
from minkowski.services.upload import (
    UploadNotFoundError,
    UploadSizeMismatchError,
)

router = APIRouter(prefix="/uploads", tags=["uploads"])


@router.post(
    "/{file_upload_id}/complete",
    response_model=FileUploadRead,
)
async def complete_upload(
    file_upload_id: UUID,
    workspace_id: WorkspaceDep,
    service: UploadServiceDep,
    session: SessionDep,
) -> FileUploadRead:
    """Mark a file as uploaded (with a HEAD verification against storage)."""
    try:
        file_upload = await service.mark_uploaded(
            session, file_upload_id, workspace_id=workspace_id
        )
    except UploadNotFoundError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND) from err
    except UploadSizeMismatchError as err:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(err)) from err
    return FileUploadRead.model_validate(file_upload)


@router.post(
    "/{file_upload_id}/failed",
    response_model=FileUploadRead,
)
async def report_failed(
    file_upload_id: UUID,
    payload: UploadFailedPayload,
    workspace_id: WorkspaceDep,
    service: UploadServiceDep,
    session: SessionDep,
) -> FileUploadRead:
    """Mark a file as terminally failed (frontend reports after retry cap)."""
    try:
        file_upload = await service.mark_failed(
            session, file_upload_id, payload.error_message, workspace_id=workspace_id
        )
    except UploadNotFoundError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND) from err
    return FileUploadRead.model_validate(file_upload)
