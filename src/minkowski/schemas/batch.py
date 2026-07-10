"""Pydantic DTOs for batch registration.

Shared between the API layer and the service layer. Keeping them in
``schemas/`` (rather than ``services/``) so the API can bind directly
to these types without a duplicate translation layer.
"""

from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from minkowski.models.batch import BatchState
from minkowski.models.file_upload import FileUploadState

RejectedReason = Literal[
    "unsupported_mime_type",
    "file_too_large",
    "empty_file",
]


class FileSpec(BaseModel):
    """One file entry in a batch-register request."""

    file_name: str = Field(min_length=1, max_length=512)
    size_bytes: int = Field(gt=0)
    content_type: str = Field(min_length=1, max_length=128)


class BatchCreate(BaseModel):
    """Client payload for POST /batches."""

    idempotency_key: str = Field(min_length=1, max_length=128)
    files: list[FileSpec] = Field(min_length=1)


class FileRegisterResult(BaseModel):
    """Per-file outcome inside a register response.

    Exactly one of the following will be populated in practice:
      - ``rejected_reason`` for validation failures
      - ``dedupe_of`` for files that matched an existing upload
      - ``presigned_url`` for freshly issued upload targets
    """

    model_config = ConfigDict(from_attributes=True)

    id: UUID | None = None
    file_name: str
    size_bytes: int
    content_type: str
    state: FileUploadState | None = None
    presigned_url: str | None = None
    dedupe_of: UUID | None = None
    rejected_reason: RejectedReason | None = None


class BatchRegisterResult(BaseModel):
    """Response payload from POST /batches."""

    batch_id: UUID
    state: BatchState
    files: list[FileRegisterResult]
