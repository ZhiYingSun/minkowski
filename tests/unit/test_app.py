"""App-factory smoke tests.

None of these exercise the DB or storage — they check that
``create_app`` wires the routers, middleware, and error handler so a
misconfigured import doesn't ship a broken binary.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from minkowski.main import create_app


def test_healthz_returns_ok() -> None:
    app = create_app()
    with TestClient(app) as client:
        resp = client.get("/healthz")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_healthz_response_has_request_id_header() -> None:
    """RequestIdMiddleware must attach X-Request-ID to every response.

    Even for endpoints that don't touch any request-scoped state, the
    header is what lets us correlate frontend errors with backend logs.
    """
    app = create_app()
    with TestClient(app) as client:
        resp = client.get("/healthz")
    assert "x-request-id" in {k.lower() for k in resp.headers}


def test_openapi_generates() -> None:
    """FastAPI's OpenAPI generation walks every route's type annotations.

    Regression guard for the ``TYPE_CHECKING`` import trap: if any
    ``Annotated[..., Depends(...)]`` alias gets hidden from runtime,
    ``app.openapi()`` throws before we ever serve traffic.
    """
    app = create_app()
    schema = app.openapi()
    paths = schema["paths"]
    assert "/api/v1/batches" in paths
    assert "/api/v1/videos" in paths
    assert "/api/v1/uploads/{file_upload_id}/complete" in paths
    assert "/api/v1/uploads/{file_upload_id}/failed" in paths


def test_cors_headers_present_for_allowed_origin() -> None:
    app = create_app()
    with TestClient(app) as client:
        resp = client.options(
            "/healthz",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET",
            },
        )
    assert resp.status_code == 200
    assert resp.headers.get("access-control-allow-origin") == "http://localhost:3000"
