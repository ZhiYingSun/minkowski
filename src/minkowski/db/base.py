"""Declarative base for SQLAlchemy models.

Importing models from this module ensures they are registered on the
metadata when Alembic auto-generates migrations.
"""

from __future__ import annotations

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
