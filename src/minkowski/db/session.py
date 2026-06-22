"""Async SQLAlchemy engine + session dependency."""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from minkowski.core.config import Settings, get_settings

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator


def _make_engine(settings: Settings) -> AsyncEngine:
    return create_async_engine(
        settings.database_url,
        echo=False,
        pool_pre_ping=True,
    )


_engine: AsyncEngine | None = None
_sessionmaker: async_sessionmaker[AsyncSession] | None = None


def _get_sessionmaker() -> async_sessionmaker[AsyncSession]:
    global _engine, _sessionmaker
    if _sessionmaker is None:
        _engine = _make_engine(get_settings())
        _sessionmaker = async_sessionmaker(_engine, expire_on_commit=False, class_=AsyncSession)
    return _sessionmaker


async def get_session() -> AsyncGenerator[AsyncSession]:
    """FastAPI dependency: yields an async session per request."""
    maker = _get_sessionmaker()
    async with maker() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]
