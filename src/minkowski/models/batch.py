"""Batch model: a registered set of file uploads."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Enum, Index, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from minkowski.db.base import Base
from minkowski.models._base import created_at, updated_at, uuid_pk

if TYPE_CHECKING:
    from minkowski.models.file_upload import FileUpload


class BatchState(StrEnum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    PARTIALLY_FAILED = "partially_failed"
    FAILED = "failed"


class Batch(Base):
    __tablename__ = "batches"

    id: Mapped[UUID] = uuid_pk()
    workspace_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    state: Mapped[BatchState] = mapped_column(
        Enum(BatchState, name="batch_state", native_enum=False, length=32),
        nullable=False,
        default=BatchState.PENDING,
    )
    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()

    files: Mapped[list[FileUpload]] = relationship(
        "FileUpload",
        back_populates="batch",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        # Same client retrying register with the same key returns the same batch.
        UniqueConstraint(
            "workspace_id",
            "idempotency_key",
            name="uq_batches_workspace_idempotency_key",
        ),
        Index("ix_batches_workspace_created_at", "workspace_id", "created_at"),
    )
