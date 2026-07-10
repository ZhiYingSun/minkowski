"""Batch registration + status routes."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, HTTPException, status

from minkowski.api.deps import BatchServiceDep, WorkspaceDep
from minkowski.core.config import Settings, get_settings
from minkowski.db.session import SessionDep
from minkowski.schemas.batch import BatchCreate, BatchRegisterResult
from minkowski.schemas.video import BatchRead

router = APIRouter(prefix="/batches", tags=["batches"])


@router.post(
    "",
    response_model=BatchRegisterResult,
    status_code=status.HTTP_201_CREATED,
)
async def register_batch(
    payload: BatchCreate,
    workspace_id: WorkspaceDep,
    service: BatchServiceDep,
    session: SessionDep,
) -> BatchRegisterResult:
    """Register a batch of files and return presigned upload URLs.

    Idempotent on ``payload.idempotency_key`` per workspace. See
    ``BatchService.register_batch`` for the full behavior contract.
    """
    settings: Settings = get_settings()
    if len(payload.files) > settings.max_files_per_batch:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"too many files in batch: got {len(payload.files)}, "
                f"limit is {settings.max_files_per_batch}"
            ),
        )
    return await service.register_batch(
        session=session,
        workspace_id=workspace_id,
        idempotency_key=payload.idempotency_key,
        files=payload.files,
    )


@router.get("/{batch_id}", response_model=BatchRead)
async def get_batch(
    batch_id: UUID,
    workspace_id: WorkspaceDep,
    service: BatchServiceDep,
    session: SessionDep,
) -> BatchRead:
    """Read a batch and its file rows."""
    batch = await service.get_batch(session, batch_id)
    if batch is None or batch.workspace_id != workspace_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    # Refresh derived state in case files were mutated out-of-band.
    await service.refresh_state(session, batch)
    return BatchRead.model_validate(batch)
