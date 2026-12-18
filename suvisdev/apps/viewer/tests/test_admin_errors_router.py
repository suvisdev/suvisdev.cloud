"""어드민 홈 앱별 오류 수 — 관리자만, 토큰 없으면 꺼짐, DSN에서 조직·지역·프로젝트, 토큰은 Sentry로만."""

from __future__ import annotations

import sys
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[3]
APPS = ROOT / "apps"
if str(APPS) not in sys.path:
    sys.path.insert(0, str(APPS))

from shared.security.require_admin import AdminPrincipal, require_admin  # noqa: E402

from viewer.adapter.inbound.api.v1 import admin_errors_router as mod  # noqa: E402

DSN = "https://key@o111.ingest.de.sentry.io/222"


def _client(*, admin: bool = True) -> TestClient:
    app = FastAPI()
    app.include_router(mod.admin_errors_router)
    if admin:
        app.dependency_overrides[require_admin] = lambda: AdminPrincipal(user_id=1, username="a")
    return TestClient(app)


def _fake_sentry(monkeypatch: pytest.MonkeyPatch, handler) -> None:
    real = httpx.AsyncClient
    monkeypatch.setattr(
        mod.httpx,
        "AsyncClient",
        lambda **kw: real(transport=httpx.MockTransport(handler), **kw),
    )


def test_sentry_target_from_dsn():
    assert mod.sentry_target(DSN) == ("https://de.sentry.io", "111", "222")
    assert mod.sentry_target("https://k@o1.ingest.sentry.io/2") == ("https://sentry.io", "1", "2")
    assert mod.sentry_target("") is None


def test_requires_admin_and_is_off_without_token(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("SENTRY_DSN", DSN)
    monkeypatch.delenv("SENTRY_AUTH_TOKEN", raising=False)
    assert _client(admin=False).get("/admin/errors").status_code == 401
    assert _client().get("/admin/errors").json()["enabled"] is False


def test_counts_errors_per_service(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("SENTRY_DSN", DSN)
    monkeypatch.setenv("SENTRY_AUTH_TOKEN", "tok")
    seen: list[httpx.Request] = []

    def handler(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        if req.url.params["project"] == mod._KUMONIJI_PROJECT:
            return httpx.Response(200, json={"data": [{"count()": 2}]})
        rows = [
            {"tags[service]": "mova", "count()": 3},
            {"service": None, "count()": 1},  # 태그 없는 오류
            {"service": "news", "count()": 0},
        ]
        return httpx.Response(200, json={"data": rows})

    _fake_sentry(monkeypatch, handler)
    body = _client().get("/admin/errors").json()
    assert body["enabled"] is True
    assert body["services"] == [
        {"service": "mova", "count": 3},
        {"service": "backend", "count": 1},
        {"service": "kumoniji", "count": 2},  # 쿠모니지 프로젝트는 태그 없이 한 줄
    ]
    req = seen[0]
    assert req.url.host == "de.sentry.io" and req.url.path == "/api/0/organizations/111/events/"
    assert req.url.params["project"] == "222" and req.url.params["statsPeriod"] == "24h"
    assert req.url.params["query"] == "is:unresolved"  # Resolve 한 오류는 세지 않는다
    assert req.url.params.get_list("field") == ["tags[service]", "count()"]
    assert req.headers["authorization"] == "Bearer tok"
    kq = seen[1]
    assert (
        kq.url.params["project"] == mod._KUMONIJI_PROJECT
        and kq.url.params["query"] == "is:unresolved"
    )
    assert kq.url.params.get_list("field") == ["count()"]


def test_kumoniji_without_errors_adds_no_row(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("SENTRY_DSN", DSN)
    monkeypatch.setenv("SENTRY_AUTH_TOKEN", "tok")
    _fake_sentry(monkeypatch, lambda req: httpx.Response(200, json={"data": [{"count()": 0}]}))
    assert _client().get("/admin/errors").json()["services"] == []


def test_sentry_failure_is_502(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("SENTRY_DSN", DSN)
    monkeypatch.setenv("SENTRY_AUTH_TOKEN", "tok")
    _fake_sentry(monkeypatch, lambda req: httpx.Response(401, json={"detail": "bad"}))
    assert _client().get("/admin/errors").status_code == 502
