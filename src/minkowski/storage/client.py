"""S3-compatible object storage wrapper.

Backed by ``boto3`` so the same code runs against MinIO in dev and AWS S3
in prod. All calls are sync; the one hot method (``head_object``) is
adapted to async via ``asyncio.to_thread`` so it composes with FastAPI.
"""

from __future__ import annotations

import asyncio
from functools import lru_cache
from typing import TYPE_CHECKING, TypedDict

import boto3
from botocore.client import Config
from botocore.exceptions import ClientError

from minkowski.core.config import Settings, get_settings

if TYPE_CHECKING:
    from uuid import UUID

    from mypy_boto3_s3 import S3Client


class HeadObjectInfo(TypedDict):
    """Subset of S3 HeadObject response we care about."""

    content_length: int
    content_type: str | None
    etag: str


class ObjectNotFoundError(Exception):
    """Raised when head_object 404s."""


def build_object_key(workspace_id: UUID, file_upload_id: UUID, file_name: str) -> str:
    """Deterministic object key for a file.

    Layout: ``videos/{workspace_id}/{file_upload_id}/{file_name}``.
    The file_upload_id segment guarantees uniqueness even if a workspace
    reuses filenames after a dedupe reset.
    """
    return f"videos/{workspace_id}/{file_upload_id}/{file_name}"


class StorageClient:
    """Thin wrapper around a boto3 S3 client."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client: S3Client = boto3.client(
            "s3",
            endpoint_url=settings.s3_endpoint_url,
            region_name=settings.s3_region,
            aws_access_key_id=settings.s3_access_key,
            aws_secret_access_key=settings.s3_secret_key,
            # SigV4 with path-style addressing works against MinIO out of the box.
            config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
        )

    @property
    def bucket(self) -> str:
        return self._settings.s3_bucket

    def generate_presigned_put_url(
        self,
        object_key: str,
        content_type: str,
        content_length: int,
    ) -> str:
        """Return a presigned PUT URL the browser can upload to directly.

        Both ``content_type`` and ``content_length`` are baked into the
        signature so the client cannot upload a different-sized or
        different-mime file than we validated at register-time.
        """
        return self._client.generate_presigned_url(
            "put_object",
            Params={
                "Bucket": self.bucket,
                "Key": object_key,
                "ContentType": content_type,
                "ContentLength": content_length,
            },
            ExpiresIn=self._settings.s3_presigned_url_expires_seconds,
            HttpMethod="PUT",
        )

    def _head_object_sync(self, object_key: str) -> HeadObjectInfo:
        try:
            response = self._client.head_object(Bucket=self.bucket, Key=object_key)
        except ClientError as exc:
            code = exc.response.get("Error", {}).get("Code", "")
            status = exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode")
            if code in {"404", "NoSuchKey", "NotFound"} or status == 404:
                raise ObjectNotFoundError(object_key) from exc
            raise
        return HeadObjectInfo(
            content_length=int(response["ContentLength"]),
            content_type=response.get("ContentType"),
            etag=str(response["ETag"]).strip('"'),
        )

    async def head_object(self, object_key: str) -> HeadObjectInfo:
        """Async wrapper: run the sync HEAD in a worker thread."""
        return await asyncio.to_thread(self._head_object_sync, object_key)


@lru_cache(maxsize=1)
def _default_client() -> StorageClient:
    return StorageClient(get_settings())


def get_storage_client() -> StorageClient:
    """FastAPI dependency: shared boto3 client per process."""
    return _default_client()
