"""DTOs for the per-file upload completion / failure callbacks."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from minkowski.models.file_upload import FileUploadState


class UploadFailedPayload(BaseModel):
    error_message: str = Field(min_length=1, max_length=2000)


class FileUploadRead(BaseModel):
    """Video-list row + individual file-status response."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    batch_id: UUID
    file_name: str
    size_bytes: int
    content_type: str
    state: FileUploadState
    object_key: str
    error_message: str | None
    created_at: datetime
    updated_at: datetime
