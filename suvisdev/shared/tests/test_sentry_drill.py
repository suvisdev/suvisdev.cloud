"""Sentry 훈련 미들웨어 — 토큰이 맞는 요청만 세 경로에서 실제 500을 내고, 그 오류가 서비스 태그를 달고 Sentry로 간다."""

from __future__ import annotations

import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from shared.sentry_drill import SentryDrillMiddleware
from shared.tests.test_sentry_setup import _Capture, _items, sent  # noqa: F401 — sent는 픽스처

_TOKEN = "drill-token-1"


def _client() -> TestClient:
    app = FastAPI()

    @app.post("/portfolio/chat")
    @app.post("/mova/chat")
    async def chat() -> dict[str, str]:
        return {"ok": "chat"}

    @app.get("/mova/rankings/hot")
    async def hot() -> dict[str, str]:
        return {"ok": "hot"}

    app.add_middleware(SentryDrillMiddleware, token=_TOKEN)
    return TestClient(app, raise_server_exceptions=False)


@pytest.mark.parametrize(
    ("method", "path", "service"),
    [
        ("POST", "/portfolio/chat", "home-ai"),
        ("POST", "/mova/chat", "mova"),
        ("GET", "/mova/rankings/hot", "mova"),
    ],
)
def test_drill_raises_real_500_that_reaches_sentry(
    sent: _Capture,  # noqa: F811
    method: str,
    path: str,
    service: str,
) -> None:
    res = _client().request(method, path, headers={"X-Sentry-Drill": _TOKEN})
    assert res.status_code == 500

    items = _items(sent)
    assert [t for t, _ in items] == ["event"]
    event = json.loads(items[0][1])
    assert event["tags"]["service"] == service
    assert "UpstreamPayloadError" in json.dumps(event["exception"])
    assert _TOKEN not in items[0][1].decode()  # 훈련 토큰은 Sentry로 가지 않는다


@pytest.mark.parametrize(
    "headers",
    [{}, {"X-Sentry-Drill": "wrong"}, {"X-Sentry-Drill": "토큰".encode()}],
)
def test_requests_without_the_token_pass_through(
    sent: _Capture,  # noqa: F811
    headers: dict[str, str | bytes],
) -> None:
    client = _client()
    assert client.post("/mova/chat", headers=headers).json() == {"ok": "chat"}
    assert client.get("/mova/rankings/hot", headers=headers).json() == {"ok": "hot"}
    assert _items(sent) == []
