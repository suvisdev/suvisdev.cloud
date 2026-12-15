"""방문자 사건 API — 기록은 익명도 받고(잘못된 토큰은 401이 아니라 익명), 조회는 관리자만."""

from __future__ import annotations

import uuid
from unittest.mock import AsyncMock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from analytics.adapter.inbound.api.v1.visitor_router import (
    _user_id_or_anonymous,
    visitor_events_rate_limit,
    visitor_router,
)
from analytics.dependencies.visitor_provider import (
    get_list_visitor_events_use_case,
    get_record_visit_use_case,
    get_record_visitor_events_use_case,
)


def _client(record: AsyncMock, listing: AsyncMock | None = None) -> TestClient:
    app = FastAPI()
    app.include_router(visitor_router)
    app.dependency_overrides[get_record_visitor_events_use_case] = lambda: record
    app.dependency_overrides[get_list_visitor_events_use_case] = lambda: listing or AsyncMock()
    app.dependency_overrides[visitor_events_rate_limit] = lambda: None
    return TestClient(app)


def _browser_request():
    from starlette.requests import Request

    ua = b"Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/128.0 Safari/537.36"
    return Request({"type": "http", "headers": [(b"user-agent", ua)]})


def _body() -> dict:
    return {"visitor_id": str(uuid.uuid4()), "events": [{"action": "page_view", "path": "/"}]}


def test_anonymous_event_is_recorded_without_account():
    record = AsyncMock()
    res = _client(record).post("/visitors/events", json=_body())
    assert res.status_code == 204
    assert record.record.await_args.args[1] is None


def test_invalid_token_falls_back_to_anonymous_instead_of_401():
    record = AsyncMock()
    res = _client(record).post(
        "/visitors/events", json=_body(), headers={"authorization": "Bearer not-a-jwt"}
    )
    assert res.status_code == 204
    assert record.record.await_args.args[1] is None


def test_more_than_one_event_per_request_is_rejected():
    body = _body()
    body["events"] = [{"action": "page_view", "path": "/"}] * 2
    assert _client(AsyncMock()).post("/visitors/events", json=body).status_code == 422


def test_listing_requires_admin():
    client = _client(AsyncMock())
    assert client.get("/visitors/events").status_code == 401
    assert client.get("/visitors/accounts").status_code == 401


def test_rate_limited_visitor_gets_429_and_nothing_is_recorded():
    from fastapi import HTTPException

    def limited() -> None:
        raise HTTPException(status_code=429)

    record = AsyncMock()
    client = _client(record)
    client.app.dependency_overrides[visitor_events_rate_limit] = limited  # type: ignore[attr-defined]
    assert client.post("/visitors/events", json=_body()).status_code == 429
    record.record.assert_not_awaited()


def test_logged_in_requests_are_limited_per_account_not_by_anonymous_cap(monkeypatch):
    from analytics.adapter.inbound.api.v1 import visitor_router as module

    checked: list[tuple[str, str]] = []
    for name in ("_per_account", "_per_visitor", "_per_ip"):
        limiter = getattr(module, name)
        monkeypatch.setattr(limiter, "check", lambda s, n=name: checked.append((n, s)))
        monkeypatch.setattr(limiter, "check_with", lambda s, o, os_, n=name: checked.append((n, s)))
    req = module.VisitorEventsRequestSchema(**_body())
    module.visitor_events_rate_limit(req, _browser_request(), user_id=7)
    assert checked == [("_per_account", "7")]
    checked.clear()
    module.visitor_events_rate_limit(req, _browser_request(), user_id=None)
    assert [n for n, _ in checked] == ["_per_visitor"]  # check_with가 익명 전체 한도까지 함께 센다


def test_visitor_limit_key_ignores_uuid_spelling(monkeypatch):
    from analytics.adapter.inbound.api.v1 import visitor_router as module

    keys: list[str] = []
    monkeypatch.setattr(module._per_visitor, "check_with", lambda s, o, os_: keys.append(s))
    vid = uuid.uuid4()
    for spelled in (str(vid), "{" + str(vid).upper() + "}", vid.hex):
        req = module.VisitorEventsRequestSchema(
            visitor_id=spelled, events=[{"action": "page_view", "path": "/"}]
        )
        module.visitor_events_rate_limit(req, _browser_request(), user_id=None)
    assert keys == [str(vid)] * 3


def test_requests_that_would_be_dropped_do_not_count(monkeypatch):
    from starlette.requests import Request

    from analytics.adapter.inbound.api.v1 import visitor_router as module

    touched: list[str] = []
    for name in ("_per_account", "_per_visitor", "_per_ip"):
        limiter = getattr(module, name)
        monkeypatch.setattr(limiter, "check", touched.append)
        monkeypatch.setattr(limiter, "check_with", lambda s, o, os_: touched.append(s))
    bot = Request({"type": "http", "headers": [(b"user-agent", b"Googlebot/2.1")]})
    module.visitor_events_rate_limit(
        module.VisitorEventsRequestSchema(**_body()), bot, user_id=None
    )
    bad = _body()
    bad["events"] = [{"action": "keypress", "path": "/"}]
    module.visitor_events_rate_limit(
        module.VisitorEventsRequestSchema(**bad), _browser_request(), user_id=None
    )
    module.visitor_events_rate_limit(
        module.VisitorEventsRequestSchema(**_body()), _browser_request(), user_id=-1
    )
    assert touched == []


def test_ping_keeps_logged_in_account_online():
    # 페이지를 읽기만 해도 heartbeat가 계정의 '접속 중'을 갱신한다 — 토큰의 사용자로만
    record = AsyncMock()
    app = FastAPI()
    app.include_router(visitor_router)
    app.dependency_overrides[get_record_visitor_events_use_case] = lambda: record
    app.dependency_overrides[get_record_visit_use_case] = lambda: AsyncMock()
    app.dependency_overrides[_user_id_or_anonymous] = lambda: 7
    res = TestClient(app).post("/visitors/ping", json={"visitor_id": str(uuid.uuid4())})
    assert res.status_code == 204
    assert record.heartbeat.await_args.args[0] == 7


def test_account_relayed_by_bff_is_trusted_only_with_shared_secret(monkeypatch):
    # access가 만료된 회원 — BFF가 refresh를 회전 없이 확인한 계정을 X-Visitor-User로 넘긴다
    monkeypatch.setenv("BFF_SHARED_SECRET", "s3cret")
    relayed = {"x-visitor-user": "42", "x-bff-secret": "s3cret"}
    for headers, expected in [
        (relayed, 42),
        ({**relayed, "x-bff-secret": "wrong"}, None),  # 브라우저가 직접 붙인 값
        ({"x-visitor-user": "42"}, None),
    ]:
        record = AsyncMock()
        assert (
            _client(record).post("/visitors/events", json=_body(), headers=headers).status_code
            == 204
        )
        assert record.record.await_args.args[1] == expected
    monkeypatch.delenv("BFF_SHARED_SECRET")
    record = AsyncMock()
    _client(record).post("/visitors/events", json=_body(), headers=relayed)
    assert record.record.await_args.args[1] is None  # 비밀값 미설정이면 믿지 않는다


def test_event_is_recorded_with_source_of_relayed_ip_not_raw_ip(monkeypatch):
    # 출처는 BFF가 비밀값과 함께 넘긴 원 IP의 지문 — 원 IP는 넘기지 않고, 같은 IP면 같은 지문
    monkeypatch.setenv("BFF_SHARED_SECRET", "s3cret")
    monkeypatch.setenv("JWT_SECRET", "k")
    sources = []
    for ip in ("203.0.113.7", "203.0.113.7", "198.51.100.1"):
        record = AsyncMock()
        headers = {"x-client-ip": ip, "x-bff-secret": "s3cret"}
        _client(record).post("/visitors/events", json=_body(), headers=headers)
        source = record.record.await_args.args[4]
        assert ip not in str(record.record.await_args)
        sources.append(source)
    assert sources[0] == sources[1] != sources[2]
    assert len(sources[0]) == 32


def test_ip_limit_counts_ipv6_per_64_like_source_hash(monkeypatch):
    # 같은 /64 안에서 주소를 바꿔도 IP 한도는 한 출처로 센다 — 출처 지문과 같은 단위
    from starlette.requests import Request

    from analytics.adapter.inbound.api.v1 import visitor_router as module

    monkeypatch.setenv("JWT_SECRET", "test-secret")
    keys: list[str] = []
    monkeypatch.setattr(module._per_visitor, "check_with", lambda s, o, ip: keys.append(ip))
    req = module.VisitorEventsRequestSchema(**_body())
    for ip in (b"2001:db8:1:2::1", b"2001:db8:1:2:ffff::9", b"2001:db8:1:3::1"):
        headers = [(b"user-agent", b"Mozilla/5.0 Chrome/120"), (b"cf-connecting-ip", ip)]
        module.visitor_events_rate_limit(
            req, Request({"type": "http", "headers": headers}), user_id=None
        )
    assert keys[0] == keys[1] != keys[2]
