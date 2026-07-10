"""Unit tests for storage key derivation.

The object key is a contract: it appears in presigned URLs, in HEAD
verification, and (eventually) in downstream processing pipelines.
Locking the layout here makes migrations explicit rather than accidental.
"""

from __future__ import annotations

from uuid import UUID

from minkowski.storage.client import build_object_key


def test_build_object_key_layout() -> None:
    workspace = UUID("11111111-1111-1111-1111-111111111111")
    file_upload = UUID("22222222-2222-2222-2222-222222222222")
    key = build_object_key(workspace, file_upload, "clip.mp4")
    assert key == (
        "videos/11111111-1111-1111-1111-111111111111/"
        "22222222-2222-2222-2222-222222222222/clip.mp4"
    )


def test_build_object_key_is_deterministic() -> None:
    workspace = UUID("11111111-1111-1111-1111-111111111111")
    file_upload = UUID("22222222-2222-2222-2222-222222222222")
    assert build_object_key(workspace, file_upload, "a.mp4") == build_object_key(
        workspace, file_upload, "a.mp4"
    )


def test_build_object_key_distinguishes_file_upload_ids() -> None:
    """Two files with the same name in the same workspace get distinct keys."""
    workspace = UUID("11111111-1111-1111-1111-111111111111")
    file_a = UUID("22222222-2222-2222-2222-222222222222")
    file_b = UUID("33333333-3333-3333-3333-333333333333")
    assert build_object_key(workspace, file_a, "same.mp4") != build_object_key(
        workspace, file_b, "same.mp4"
    )
