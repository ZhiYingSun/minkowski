"""initial: batches and file_uploads

Revision ID: 0001
Revises:
Create Date: 2026-06-20

"""

from __future__ import annotations

from typing import TYPE_CHECKING

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

if TYPE_CHECKING:
    from collections.abc import Sequence

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


BATCH_STATES = ("pending", "in_progress", "completed", "partially_failed", "failed")
FILE_UPLOAD_STATES = ("pending", "uploading", "uploaded", "failed")


def _in_clause(values: tuple[str, ...]) -> str:
    return "(" + ", ".join(f"'{v}'" for v in values) + ")"


def upgrade() -> None:
    op.create_table(
        "batches",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("workspace_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("idempotency_key", sa.String(length=128), nullable=False),
        sa.Column(
            "state",
            sa.String(length=32),
            sa.CheckConstraint(
                f"state IN {_in_clause(BATCH_STATES)}",
                name="ck_batches_state",
            ),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.UniqueConstraint(
            "workspace_id",
            "idempotency_key",
            name="uq_batches_workspace_idempotency_key",
        ),
    )
    op.create_index(
        "ix_batches_workspace_created_at",
        "batches",
        ["workspace_id", "created_at"],
    )

    op.create_table(
        "file_uploads",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "batch_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("batches.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("workspace_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("file_name", sa.String(length=512), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("content_type", sa.String(length=128), nullable=False),
        sa.Column("object_key", sa.String(length=1024), nullable=False),
        sa.Column(
            "state",
            sa.String(length=32),
            sa.CheckConstraint(
                f"state IN {_in_clause(FILE_UPLOAD_STATES)}",
                name="ck_file_uploads_state",
            ),
            nullable=False,
        ),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.UniqueConstraint(
            "workspace_id",
            "file_name",
            "size_bytes",
            name="uq_file_uploads_workspace_name_size",
        ),
    )
    op.create_index("ix_file_uploads_batch_id", "file_uploads", ["batch_id"])
    op.create_index(
        "ix_file_uploads_workspace_created_at",
        "file_uploads",
        ["workspace_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_file_uploads_workspace_created_at", table_name="file_uploads")
    op.drop_index("ix_file_uploads_batch_id", table_name="file_uploads")
    op.drop_table("file_uploads")

    op.drop_index("ix_batches_workspace_created_at", table_name="batches")
    op.drop_table("batches")
