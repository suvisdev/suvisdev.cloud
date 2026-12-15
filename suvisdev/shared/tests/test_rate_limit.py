"""요청 제한 — 실제 Redis에서 Lua 스크립트까지 돈다. CI는 Redis 서비스를 띄워 RATE_LIMIT_TEST_REDIS_URL을 준다.

운영 Redis를 건드리지 않게 기본 REDIS_URL은 쓰지 않는다. 변수가 없으면 Redis가 필요한 시험은 건너뛴다.
"""

from __future__ import annotations

import os
import time
import uuid

import pytest
from fastapi import Depends, FastAPI, HTTPException
from fastapi.testclient import TestClient
from shared.security.rate_limit import RateLimit

REDIS_URL = os.getenv("RATE_LIMIT_TEST_REDIS_URL")
needs_redis = pytest.mark.skipif(not REDIS_URL, reason="RATE_LIMIT_TEST_REDIS_URL 없음")


def _client(limit: RateLimit) -> TestClient:
    app = FastAPI()

    @app.post("/chat")
    def chat(_r: None = Depends(limit)) -> dict[str, bool]:
        return {"ok": True}

    return TestClient(app)


def _post(client: TestClient, ip: str) -> int:
    return client.post("/chat", headers={"cf-connecting-ip": ip}).status_code


def _scope() -> str:  # 시험마다 새 키 — 이전 실행이 남긴 카운트와 섞이지 않게
    return f"test-{uuid.uuid4().hex}"


@needs_redis
def test_twenty_per_ip_then_429_with_retry_after():
    client = _client(RateLimit(_scope(), redis_url=REDIS_URL))
    assert [_post(client, "1.1.1.1") for _ in range(20)] == [200] * 20
    res = client.post("/chat", headers={"cf-connecting-ip": "1.1.1.1"})
    assert res.status_code == 429 and 1 <= int(res.headers["Retry-After"]) <= 60
    assert _post(client, "2.2.2.2") == 200  # 다른 IP는 따로 센다


@needs_redis
def test_count_survives_restart_and_scopes_are_separate():
    scope = _scope()
    first = _client(RateLimit(scope, redis_url=REDIS_URL))
    for _ in range(15):
        first.post("/chat", headers={"cf-connecting-ip": "3.3.3.3"})
    restarted = _client(RateLimit(scope, redis_url=REDIS_URL))  # backend 재배포와 같다
    assert [_post(restarted, "3.3.3.3") for _ in range(6)] == [200] * 5 + [429]
    other = _client(RateLimit(_scope(), redis_url=REDIS_URL))  # 홈 채팅과 mova 채팅은 각자 센다
    assert _post(other, "3.3.3.3") == 200


@needs_redis
def test_window_slides_instead_of_resetting_at_boundary():
    # 최근 N초 창이라 가장 오래된 요청이 창 밖으로 나간 만큼만 다시 열린다(고정 창이면 한 번에 다 열린다).
    client = _client(RateLimit(_scope(), max_requests=2, window_seconds=2, redis_url=REDIS_URL))
    assert _post(client, "4.4.4.4") == 200
    time.sleep(1.2)
    assert _post(client, "4.4.4.4") == 200
    assert _post(client, "4.4.4.4") == 429
    time.sleep(1.0)  # 첫 요청만 창 밖 → 한 자리
    assert _post(client, "4.4.4.4") == 200
    assert _post(client, "4.4.4.4") == 429


def test_redis_down_blocks_with_503():
    client = _client(RateLimit(_scope(), redis_url="redis://127.0.0.1:1/0"))
    assert _post(client, "5.5.5.5") == 503


@needs_redis
def test_check_counts_by_given_subject_not_ip():
    limit = RateLimit(_scope(), max_requests=2, redis_url=REDIS_URL)
    limit.check("visitor-a")
    limit.check("visitor-a")
    with pytest.raises(HTTPException) as exc:
        limit.check("visitor-a")
    assert exc.value.status_code == 429
    limit.check("visitor-b")  # 다른 대상은 따로 센다


@needs_redis
def test_check_with_counts_both_or_neither():
    visitor = RateLimit(_scope(), max_requests=1, redis_url=REDIS_URL)
    site = RateLimit(_scope(), max_requests=2, redis_url=REDIS_URL)
    visitor.check_with("a", site, "all")  # a 1/1, 전체 1/2
    for _ in range(3):  # a는 꽉 참 — 거절된 요청은 전체 한도를 쓰지 않는다
        with pytest.raises(HTTPException):
            visitor.check_with("a", site, "all")
    visitor.check_with("b", site, "all")  # 전체 2/2 — 위 거절이 전체를 썼다면 여기서 막혔다
    with pytest.raises(HTTPException):
        visitor.check_with("c", site, "all")  # 전체가 차서 거절


def test_client_ip_trusts_relayed_ip_only_with_shared_secret(monkeypatch):
    from shared.security.rate_limit import client_ip
    from starlette.requests import Request

    def req(headers: dict[str, str]) -> Request:
        raw = [(k.encode(), v.encode()) for k, v in headers.items()]
        return Request({"type": "http", "headers": raw, "client": ("10.0.0.1", 1)})

    relayed = {"cf-connecting-ip": "76.76.21.1", "x-client-ip": "1.2.3.4"}
    monkeypatch.delenv("BFF_SHARED_SECRET", raising=False)
    assert client_ip(req({**relayed, "x-bff-secret": ""})) == "76.76.21.1"  # 비밀값 미설정: 무시
    monkeypatch.setenv("BFF_SHARED_SECRET", "s3cret")
    assert client_ip(req({**relayed, "x-bff-secret": "s3cret"})) == "1.2.3.4"
    assert client_ip(req({**relayed, "x-bff-secret": "wrong"})) == "76.76.21.1"
    assert client_ip(req(relayed)) == "76.76.21.1"
    # 비ASCII 비밀값 헤더(latin-1로 풀림)도 500 없이 기존 IP 판정으로 넘어간다
    raw = [
        (b"cf-connecting-ip", b"76.76.21.1"),
        (b"x-client-ip", b"1.2.3.4"),
        (b"x-bff-secret", b"\xe9"),
    ]
    assert (
        client_ip(Request({"type": "http", "headers": raw, "client": ("10.0.0.1", 1)}))
        == "76.76.21.1"
    )
