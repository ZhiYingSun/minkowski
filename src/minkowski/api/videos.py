"""Video list-back endpoint. Closes the Phase 0 walking skeleton."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import func, select

from minkowski.api.deps import WorkspaceDep
from minkowski.db.session import SessionDep
from minkowski.models.file_upload import FileUpload
from minkowski.schemas.upload import FileUploadRead
from minkowski.schemas.video import VideoListResponse

router = APIRouter(prefix="/videos", tags=["videos"])


@router.get("", response_model=VideoListResponse)
async def list_videos(
    workspace_id: WorkspaceDep,
    session: SessionDep,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> VideoListResponse:
    """Return the workspace's uploaded videos, newest first."""
    base = select(FileUpload).where(FileUpload.workspace_id == workspace_id)
    total_stmt = select(func.count()).select_from(base.subquery())
    total = int((await session.execute(total_stmt)).scalar_one())

    items_stmt = base.order_by(FileUpload.created_at.desc()).limit(limit).offset(offset)
    rows = (await session.execute(items_stmt)).scalars().all()

    return VideoListResponse(
        items=[FileUploadRead.model_validate(row) for row in rows],
        limit=limit,
        offset=offset,
        total=total,
    )
