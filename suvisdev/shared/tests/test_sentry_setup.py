"""Sentry 설정 — 실제 FastAPI 요청을 SDK에 통과시켜 "보내려던 봉투"를 잡아 본다(12-16)."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
import sentry_sdk
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sentry_sdk.envelope import Envelope
from sentry_sdk.transport import Transport
from shared.sentry_setup import init_sentry, sentry_options

_DSN = "https://public@o0.ingest.sentry.io/1"
_SECRETS = ("tok-123", "sess-456", "body-789", "user@example.com", "boss@example.com")


class _Capture(Transport):
    def __init__(self) -> None:
        super().__init__()
        self.envelopes: list[Envelope] = []

    def capture_envelope(self, envelope: Envelope) -> None:
        self.envelopes.append(envelope)


@pytest.fixture()
def sent() -> Iterator[_Capture]:
    transport = _Capture()
    sentry_sdk.init(**sentry_options(_DSN), transport=transport)
    yield transport
    sentry_sdk.get_client().close()
    sentry_sdk.init()


def _client() -> TestClient:
    app = FastAPI()  # SDK를 켠 뒤에 만들어야 FastAPI 연동이 붙는다(main.py와 같은 순서)

    @app.post("/mova/boom")
    async def boom() -> None:
        raise RuntimeError("실패 — 문의 boss@example.com")

    @app.get("/news/health")
    async def health() -> None:
        raise RuntimeError("health down")

    @app.get("/{path:path}")
    async def anywhere(path: str) -> None:
        raise RuntimeError(f"fail at {path}")

    return TestClient(app, raise_server_exceptions=False)


def _items(transport: _Capture) -> list[tuple[str, bytes]]:
    sentry_sdk.flush()
    return [(i.type or "", i.get_bytes()) for e in transport.envelopes for i in e.items]


def test_error_is_sent_without_tokens_cookies_body_or_emails(sent: _Capture) -> None:
    res = _client().post(
        "/mova/boom?email=user@example.com",
        headers={"Authorization": "Bearer tok-123", "Cookie": "session=sess-456"},
        json={"message": "body-789", "email": "user@example.com"},
    )
    assert res.status_code == 500

    items = _items(sent)
    assert [t for t, _ in items] == ["event"]  # 오류 하나만 — 성능 추적·세션 없음
    payload = items[0][1].decode()
    assert "RuntimeError" in payload and "/mova/boom" in payload
    for secret in _SECRETS:
        assert secret not in payload, secret


def test_health_errors_are_not_sent(sent: _Capture) -> None:
    assert _client().get("/news/health").status_code == 500
    assert _items(sent) == []


def test_without_dsn_nothing_is_initialised(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SENTRY_DSN", raising=False)
    assert init_sentry() is False
    assert sentry_sdk.get_client().transport is None  # 보낼 통로가 없음


def test_environment_and_release_come_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SENTRY_ENVIRONMENT", raising=False)
    monkeypatch.delenv("SENTRY_RELEASE", raising=False)
    assert sentry_options(_DSN)["environment"] == "production"
    assert sentry_options(_DSN)["release"] is None

    monkeypatch.setenv("SENTRY_ENVIRONMENT", "staging")
    monkeypatch.setenv("SENTRY_RELEASE", "56c76aa")
    transport = _Capture()
    sentry_sdk.init(**sentry_options(_DSN), transport=transport)
    try:
        sentry_sdk.capture_message("hi")
        payload = _items(transport)[0][1].decode()
    finally:
        sentry_sdk.get_client().close()
        sentry_sdk.init()
    assert '"environment":"staging"' in payload.replace(" ", "")
    assert '"release":"56c76aa"' in payload.replace(" ", "")


@pytest.mark.parametrize(
    ("path", "service"),
    [
        ("/mova/chat", "mova"),
        ("/api/v1/news/articles", "news"),
        ("/portfolio/chat", "home-ai"),
        ("/api/v1/reports/metrics", "backend"),
        ("/movable", "backend"),  # 앞부분이 같아도 경로 조각이 다르면 mova가 아니다
    ],
)
def test_service_tag_follows_path_prefix(sent: _Capture, path: str, service: str) -> None:
    assert _client().get(path).status_code == 500
    items = _items(sent)
    assert [t for t, _ in items] == ["event"]
    assert f'"service":"{service}"' in items[0][1].decode().replace(" ", "")
