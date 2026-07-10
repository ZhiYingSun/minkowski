"""Reusable column primitives shared across models."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column


def uuid_pk() -> Mapped[UUID]:
    """Primary-key column: UUID with app-side default.

    Phase 0 uses uuid4. Switching to UUIDv7 (time-sortable) is a one-line
    change here when we want it.
    """
    return mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)


def created_at() -> Mapped[datetime]:
    return mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )


def updated_at() -> Mapped[datetime]:
    return mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
