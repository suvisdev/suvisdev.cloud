"""바깥 감시용 상태 확인 — 하나라도 실패하면 503, 응답엔 ok/fail 만(오류 내용·주소 없음), 확인마다 시간 제한."""

from __future__ import annotations

import asyncio
import json
import os
import time

import pytest
from shared import health
from shared.health import health_response, ollama_up, redis_ping


async def _ok() -> None:
    return None


async def _boom() -> None:
    raise RuntimeError("password=s3cret host=10.0.0.5")


async def _hang() -> None:
    await asyncio.sleep(30)


def _body(resp) -> dict:
    return json.loads(resp.body)


def test_all_ok_is_200():
    resp = asyncio.run(health_response({"db": _ok, "redis": _ok, "llm": _ok}))
    assert resp.status_code == 200
    assert _body(resp) == {"status": "ok", "checks": {"db": "ok", "redis": "ok", "llm": "ok"}}


def test_one_fail_is_503_and_hides_error(caplog):
    resp = asyncio.run(health_response({"db": _ok, "redis": _boom, "llm": _ok}))
    assert resp.status_code == 503
    assert _body(resp) == {"status": "fail", "checks": {"db": "ok", "redis": "fail", "llm": "ok"}}
    assert b"s3cret" not in resp.body and b"10.0.0.5" not in resp.body
    assert "s3cret" in caplog.text  # 이유는 서버 로그에만


def test_hang_times_out_and_checks_run_concurrently(monkeypatch):
    monkeypatch.setattr(health, "CHECK_TIMEOUT", 0.2)
    start = time.monotonic()
    resp = asyncio.run(health_response({"db": _hang, "redis": _hang, "llm": _ok}))
    assert time.monotonic() - start < 1.0  # 차례로 돌거나 제한이 안 걸리면 넘는다
    assert _body(resp)["checks"] == {"db": "fail", "redis": "fail", "llm": "ok"}


def test_unreachable_servers_fail():
    resp = asyncio.run(
        health_response(
            {"redis": redis_ping("redis://127.0.0.1:1/0"), "llm": ollama_up("http://127.0.0.1:1")}
        )
    )
    assert resp.status_code == 503
    assert _body(resp)["checks"] == {"redis": "fail", "llm": "fail"}


REDIS_URL = os.getenv("RATE_LIMIT_TEST_REDIS_URL")


@pytest.mark.skipif(not REDIS_URL, reason="RATE_LIMIT_TEST_REDIS_URL 없음")
def test_real_redis_ping_ok():
    resp = asyncio.run(health_response({"redis": redis_ping(REDIS_URL or "")}))
    assert resp.status_code == 200


def test_ollama_version_ok_and_missing_path_fails():
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            self.send_response(200 if self.path == "/api/version" else 404)
            self.end_headers()

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}"
    try:
        ok = asyncio.run(health_response({"llm": ollama_up(url, url + "/")}))
        bad = asyncio.run(health_response({"llm": ollama_up(url, url + "/nope")}))
    finally:
        server.shutdown()
    assert ok.status_code == 200
    assert _body(bad)["checks"]["llm"] == "fail"
