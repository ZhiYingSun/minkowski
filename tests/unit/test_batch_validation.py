"""Unit tests for BatchService's server-side validation rules.

Focused on the pure `_validate` method — no session, no storage.
Client-side checks are advisory; these tests pin the server contract.
"""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from minkowski.core.config import Settings
from minkowski.schemas.batch import FileSpec, RejectedReason
from minkowski.services.batch import BatchService


@pytest.fixture
def service() -> BatchService:
    settings = Settings(
        max_file_size_bytes=1_000_000,
        allowed_mime_types=["video/mp4", "video/quicktime"],
    )
    storage = MagicMock()
    return BatchService(settings, storage)


def _spec(
    *,
    file_name: str = "clip.mp4",
    size_bytes: int = 1_000,
    content_type: str = "video/mp4",
) -> FileSpec:
    return FileSpec(file_name=file_name, size_bytes=size_bytes, content_type=content_type)


class TestBatchValidate:
    def test_valid_file_returns_none(self, service: BatchService) -> None:
        assert service._validate(_spec()) is None

    def test_rejects_unsupported_mime(self, service: BatchService) -> None:
        result: RejectedReason | None = service._validate(_spec(content_type="image/png"))
        assert result == "unsupported_mime_type"

    def test_rejects_oversized_file(self, service: BatchService) -> None:
        result = service._validate(_spec(size_bytes=1_000_001))
        assert result == "file_too_large"

    def test_accepts_file_at_size_boundary(self, service: BatchService) -> None:
        # Boundary: max_file_size_bytes is inclusive.
        assert service._validate(_spec(size_bytes=1_000_000)) is None

    def test_mime_check_is_exact_match(self, service: BatchService) -> None:
        """No substring / prefix magic — the setting is a strict allowlist."""
        assert service._validate(_spec(content_type="video/mp4; codecs=avc1")) == (
            "unsupported_mime_type"
        )

    def test_accepts_other_allowed_mime(self, service: BatchService) -> None:
        assert service._validate(_spec(content_type="video/quicktime")) is None
