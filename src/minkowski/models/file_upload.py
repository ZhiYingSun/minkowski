"""FileUpload model: one row per file inside a Batch."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import BigInteger, Enum, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from minkowski.db.base import Base
from minkowski.models._base import created_at, updated_at, uuid_pk

if TYPE_CHECKING:
    from minkowski.models.batch import Batch


class FileUploadState(StrEnum):
    PENDING = "pending"
    UPLOADING = "uploading"
    UPLOADED = "uploaded"
    FAILED = "failed"


class FileUpload(Base):
    __tablename__ = "file_uploads"

    id: Mapped[UUID] = uuid_pk()

    batch_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("batches.id", ondelete="CASCADE"),
        nullable=False,
    )

    # Denormalized from Batch so we can enforce dedupe with a DB unique constraint.
    workspace_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)

    file_name: Mapped[str] = mapped_column(String(512), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    content_type: Mapped[str] = mapped_column(String(128), nullable=False)

    # Set at register-time; we know enough to compute it then.
    object_key: Mapped[str] = mapped_column(String(1024), nullable=False)

    state: Mapped[FileUploadState] = mapped_column(
        Enum(FileUploadState, name="file_upload_state", native_enum=False, length=32),
        nullable=False,
        default=FileUploadState.PENDING,
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()

    batch: Mapped[Batch] = relationship("Batch", back_populates="files")

    __table_args__ = (
        # v0 dedupe key: (workspace, name, size). Content-hash is a Phase 1 upgrade.
        UniqueConstraint(
            "workspace_id",
            "file_name",
            "size_bytes",
            name="uq_file_uploads_workspace_name_size",
        ),
        Index("ix_file_uploads_batch_id", "batch_id"),
        Index("ix_file_uploads_workspace_created_at", "workspace_id", "created_at"),
    )
