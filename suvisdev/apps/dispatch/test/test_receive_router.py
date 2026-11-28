"""공개 수신 POST — 크기 제한과 요청 제한이 걸려 있다."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from types import SimpleNamespace

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from dispatch.adapter.inbound.api.v1.receive_router import receive_rate_limit, receive_router
from dispatch.dependencies.receive_provider import get_receive_use_case

JSON = {"content-type": "application/json"}


class _UseCase:
    def __init__(self) -> None:
        self.saved: list[object] = []

    async def save(self, cmd: object) -> SimpleNamespace:
        self.saved.append(cmd)
        return SimpleNamespace(
            id=1, sender="a", subject="b", body="c", received_at=datetime.now(UTC)
        )


def _client(limit: object) -> tuple[TestClient, _UseCase]:
    app = FastAPI()
    app.include_router(receive_router)
    uc = _UseCase()
    app.dependency_overrides[get_receive_use_case] = lambda: uc
    app.dependency_overrides[receive_rate_limit] = limit
    return TestClient(app), uc


def test_oversized_body_is_rejected_before_saving() -> None:
    c, uc = _client(lambda: None)
    assert c.post("/receive", json={"body": "x" * 100_001}).status_code == 422
    assert c.post("/receive", json={"sender": "s" * 501}).status_code == 422
    assert (
        c.post("/receive", json={"body": "c", "junk": "x" * 1000}).status_code == 422
    )  # 모르는 필드
    assert (
        c.post("/receive", content=b"{" + b" " * 1_400_000 + b"}", headers=JSON).status_code == 413
    )  # 크면 끝까지 안 읽음
    assert c.post("/receive", content=b"not json", headers=JSON).status_code == 422
    # 다른 사이트가 사전 요청 없이 보낼 수 있는 형식은 거부
    for ctype in ("text/plain", "application/x-www-form-urlencoded", ""):
        assert (
            c.post(
                "/receive", content=b'{"body": "c"}', headers={"content-type": ctype}
            ).status_code
            == 415
        )
    assert c.post("/receive", content=b"", headers=JSON).status_code == 422  # 빈 본문
    assert (
        c.post("/receive", content=b'{"body": "\xff\xfe"}', headers=JSON).status_code == 422
    )  # 깨진 UTF-8도 500이 아니라 422
    assert uc.saved == []
    assert c.post("/receive", json={"sender": "a", "subject": "b", "body": "c"}).status_code == 200
    assert (
        c.post("/receive", json={"subject": "제" * 1500, "body": "가" * 100_000}).status_code == 200
    )  # 최대 글은 들어간다
    # 전부 이모지를 \u 이스케이프로(글자당 12바이트) 보내도 최대 글은 들어간다
    emoji = json.dumps({"sender": "😀" * 500, "subject": "😀" * 2000, "body": "😀" * 100_000})
    assert c.post("/receive", content=emoji, headers=JSON).status_code == 200


def test_rate_limited_post_is_not_saved() -> None:
    def over() -> None:
        raise HTTPException(status_code=429, detail="too many", headers={"Retry-After": "60"})

    c, uc = _client(over)
    assert c.post("/receive", json={"body": "c"}).status_code == 429
    assert (
        c.post("/receive", content=b"x" * 1_400_000, headers=JSON).status_code == 429
    )  # 제한이 본문 읽기보다 먼저
    assert uc.saved == []


def test_openapi_still_documents_the_request_body() -> None:
    c, _ = _client(lambda: None)
    body = c.get("/openapi.json").json()["paths"]["/receive"]["post"]["requestBody"]
    assert set(body["content"]["application/json"]["schema"]["properties"]) == {
        "sender",
        "subject",
        "body",
    }
