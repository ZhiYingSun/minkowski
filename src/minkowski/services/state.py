"""Pure helpers for computing derived state."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable

from minkowski.models.batch import BatchState
from minkowski.models.file_upload import FileUpload, FileUploadState


def compute_batch_state(files: Iterable[FileUpload]) -> BatchState:
    """Derive a batch's aggregate state from its files.

    Rules:
      - no files                        -> pending (empty or all-rejected batch)
      - all files uploaded              -> completed
      - all files failed                -> failed
      - all files terminal, mixed       -> partially_failed
      - all files still pending         -> pending
      - anything else                   -> in_progress
    """
    states = [f.state for f in files]
    if not states:
        return BatchState.PENDING

    counts = Counter(states)
    n = len(states)
    n_uploaded = counts[FileUploadState.UPLOADED]
    n_failed = counts[FileUploadState.FAILED]
    n_pending = counts[FileUploadState.PENDING]

    if n_uploaded == n:
        return BatchState.COMPLETED
    if n_failed == n:
        return BatchState.FAILED
    if n_uploaded + n_failed == n:
        return BatchState.PARTIALLY_FAILED
    if n_pending == n:
        return BatchState.PENDING
    return BatchState.IN_PROGRESS
