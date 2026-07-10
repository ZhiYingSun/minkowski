"""Shared pytest configuration for the minkowski test suite.

Notes
-----
- ``integration``-marked tests require a running Postgres + MinIO (via
  ``docker compose up``). They are auto-skipped when the DB is
  unreachable, so ``pytest`` on a fresh checkout runs the unit + smoke
  layer without extra setup.
"""

from __future__ import annotations

import pytest


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers",
        "integration: requires a live Postgres + MinIO (docker compose up).",
    )
