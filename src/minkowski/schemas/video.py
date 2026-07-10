"""Video list + batch view schemas."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from minkowski.models.batch import BatchState
from minkowski.schemas.upload import FileUploadRead


class VideoListResponse(BaseModel):
    items: list[FileUploadRead]
    limit: int
    offset: int
    total: int


class BatchRead(BaseModel):
    """Full batch view for GET /batches/{id}."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workspace_id: UUID
    idempotency_key: str
    state: BatchState
    created_at: datetime
    updated_at: datetime
    files: list[FileUploadRead]
