"""Unit tests for request/response Pydantic schemas.

These tests pin the shape of the client contract — if these break,
frontend clients will too. Treat schema changes as breaking API
changes and update these first.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from minkowski.schemas.batch import BatchCreate, FileSpec
from minkowski.schemas.upload import UploadFailedPayload


class TestFileSpec:
    def test_valid(self) -> None:
        spec = FileSpec(file_name="a.mp4", size_bytes=1, content_type="video/mp4")
        assert spec.file_name == "a.mp4"

    def test_rejects_empty_file_name(self) -> None:
        with pytest.raises(ValidationError):
            FileSpec(file_name="", size_bytes=1, content_type="video/mp4")

    def test_rejects_non_positive_size(self) -> None:
        # size_bytes must be > 0. The service does a *second* check on
        # size upper-bound; this one is the schema-level lower bound.
        with pytest.raises(ValidationError):
            FileSpec(file_name="a.mp4", size_bytes=0, content_type="video/mp4")

    def test_rejects_empty_content_type(self) -> None:
        with pytest.raises(ValidationError):
            FileSpec(file_name="a.mp4", size_bytes=1, content_type="")


class TestBatchCreate:
    def test_valid(self) -> None:
        body = BatchCreate(
            idempotency_key="req-1",
            files=[FileSpec(file_name="a.mp4", size_bytes=1, content_type="video/mp4")],
        )
        assert body.idempotency_key == "req-1"
        assert len(body.files) == 1

    def test_rejects_empty_files_list(self) -> None:
        with pytest.raises(ValidationError):
            BatchCreate(idempotency_key="req-1", files=[])

    def test_rejects_empty_idempotency_key(self) -> None:
        with pytest.raises(ValidationError):
            BatchCreate(
                idempotency_key="",
                files=[FileSpec(file_name="a.mp4", size_bytes=1, content_type="video/mp4")],
            )


class TestUploadFailedPayload:
    def test_valid(self) -> None:
        p = UploadFailedPayload(error_message="network timeout after 3 retries")
        assert p.error_message == "network timeout after 3 retries"
