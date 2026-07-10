"""Shared FastAPI dependencies for the API layer."""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import Depends

from minkowski.core.config import Settings, get_settings
from minkowski.services.batch import BatchService
from minkowski.services.upload import UploadService
from minkowski.storage.client import StorageClient, get_storage_client


def get_current_workspace_id(
    settings: Annotated[Settings, Depends(get_settings)],
) -> UUID:
    """Phase 0 stub: single hardcoded workspace via Settings.

    Real auth (JWT / session cookie) lands with the auth PR.
    """
    return settings.default_workspace_id


def get_batch_service(
    settings: Annotated[Settings, Depends(get_settings)],
    storage: Annotated[StorageClient, Depends(get_storage_client)],
) -> BatchService:
    return BatchService(settings, storage)


def get_upload_service(
    storage: Annotated[StorageClient, Depends(get_storage_client)],
) -> UploadService:
    return UploadService(storage)


WorkspaceDep = Annotated[UUID, Depends(get_current_workspace_id)]
BatchServiceDep = Annotated[BatchService, Depends(get_batch_service)]
UploadServiceDep = Annotated[UploadService, Depends(get_upload_service)]
