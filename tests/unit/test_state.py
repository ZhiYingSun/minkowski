"""Unit tests for compute_batch_state.

Pure function, no fixtures required. Uses a lightweight stand-in for
FileUpload since compute_batch_state only reads ``.state`` from each
element.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

import pytest

from minkowski.models.batch import BatchState
from minkowski.models.file_upload import FileUpload, FileUploadState
from minkowski.services.state import compute_batch_state


@dataclass
class _FileLike:
    """Minimal stand-in for FileUpload — compute_batch_state only reads ``.state``."""

    state: FileUploadState


def _files(*states: FileUploadState) -> list[FileUpload]:
    return cast("list[FileUpload]", [_FileLike(s) for s in states])


class TestComputeBatchState:
    def test_no_files_is_pending(self) -> None:
        assert compute_batch_state([]) == BatchState.PENDING

    def test_all_uploaded_is_completed(self) -> None:
        files = _files(FileUploadState.UPLOADED, FileUploadState.UPLOADED)
        assert compute_batch_state(files) == BatchState.COMPLETED

    def test_all_failed_is_failed(self) -> None:
        files = _files(FileUploadState.FAILED, FileUploadState.FAILED)
        assert compute_batch_state(files) == BatchState.FAILED

    def test_mixed_terminal_is_partially_failed(self) -> None:
        files = _files(
            FileUploadState.UPLOADED,
            FileUploadState.FAILED,
            FileUploadState.UPLOADED,
        )
        assert compute_batch_state(files) == BatchState.PARTIALLY_FAILED

    def test_all_pending_is_pending(self) -> None:
        files = _files(FileUploadState.PENDING, FileUploadState.PENDING)
        assert compute_batch_state(files) == BatchState.PENDING

    @pytest.mark.parametrize(
        "states",
        [
            (FileUploadState.PENDING, FileUploadState.UPLOADED),
            (FileUploadState.UPLOADING, FileUploadState.UPLOADED),
            (FileUploadState.PENDING, FileUploadState.FAILED),
            (FileUploadState.UPLOADING, FileUploadState.PENDING),
            (FileUploadState.UPLOADED, FileUploadState.UPLOADING, FileUploadState.PENDING),
        ],
    )
    def test_in_flight_mixtures_are_in_progress(
        self, states: tuple[FileUploadState, ...]
    ) -> None:
        assert compute_batch_state(_files(*states)) == BatchState.IN_PROGRESS

    def test_single_uploaded_is_completed(self) -> None:
        assert compute_batch_state(_files(FileUploadState.UPLOADED)) == BatchState.COMPLETED

    def test_single_failed_is_failed(self) -> None:
        assert compute_batch_state(_files(FileUploadState.FAILED)) == BatchState.FAILED
