"""End-to-end HTTP tests for POST /batches and the upload callbacks.

These exercise the full app against a real Postgres + MinIO (via
``docker compose up``). They auto-skip when the DB isn't reachable so
CI on a fresh checkout stays green.

Coverage aim (Phase 0):
- POST /batches happy path returns presigned URLs and a batch id.
- Same idempotency_key replayed returns the same batch id (replay).
- POST /uploads/{id}/complete flips a file to UPLOADED after HEAD.
- POST /uploads/{id}/failed flips a file to FAILED.
- Mixed complete + failed batch aggregates to ``partially_failed``.

These are marked ``integration`` so unit runs stay hermetic.
"""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.integration


@pytest.fixture(autouse=True)
def _skip_without_db() -> None:
    """Skip the whole module if the DB isn't up.

    Kept a socket-level check rather than importing the engine so a
    stale in-memory session cache doesn't false-positive.
    """
    import socket

    from minkowski.core.config import get_settings

    settings = get_settings()
    # database_url is asyncpg://user:pw@host:port/db
    # Cheap parse: pull host:port between '@' and next '/'
    url = settings.database_url
    try:
        host_port = url.split("@", 1)[1].split("/", 1)[0]
        host, port = host_port.split(":")
        port_int = int(port)
    except (IndexError, ValueError):
        pytest.skip(f"DATABASE_URL not parseable for reachability check: {url}")

    try:
        with socket.create_connection((host, port_int), timeout=0.5):
            pass
    except OSError:
        pytest.skip("Postgres not reachable; start docker compose to run integration tests.")


def test_batch_register_happy_path() -> None:
    """Placeholder: real body lands with the first Postgres-backed PR."""
    pytest.skip("integration harness not wired in Phase 0 tests PR; see PR notes")
