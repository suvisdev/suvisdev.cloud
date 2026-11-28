"""API 보안 머리글과 운영 CORS 허용 출처."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.testclient import TestClient
from shared.security.web_headers import (
    HEADERS,
    LOCAL_ORIGIN,
    SecurityHeadersMiddleware,
    allowed_origins,
)


def _client(environ: dict[str, str]) -> TestClient:
    app = FastAPI()

    @app.get("/x")
    def x() -> dict[str, bool]:
        return {"ok": True}

    app.add_middleware(
        CORSMiddleware, allow_origins=allowed_origins(environ), allow_credentials=True
    )
    app.add_middleware(SecurityHeadersMiddleware)
    return TestClient(app)


def test_production_rejects_localhost_origin() -> None:
    r = _client({"KUBERNETES_SERVICE_HOST": "10.43.0.1"}).get(
        "/x", headers={"Origin": LOCAL_ORIGIN}
    )
    assert "access-control-allow-origin" not in r.headers
    ok = _client({"KUBERNETES_SERVICE_HOST": "10.43.0.1"}).get(
        "/x", headers={"Origin": "https://suvisdev.cloud"}
    )
    assert ok.headers["access-control-allow-origin"] == "https://suvisdev.cloud"


def test_local_dev_allows_localhost_origin() -> None:
    r = _client({}).get("/x", headers={"Origin": LOCAL_ORIGIN})
    assert r.headers["access-control-allow-origin"] == LOCAL_ORIGIN


def test_security_headers_on_every_response() -> None:
    c = _client({})
    for path in ("/x", "/missing"):
        r = c.get(path)
        for name, value in HEADERS.items():
            assert r.headers[name] == value, (path, name)
