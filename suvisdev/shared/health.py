"""바깥 감시(Zabbix)용 상태 확인 — 의존성마다 짧게 확인하고 하나라도 실패하면 503.

공개 주소라 응답에는 항목 이름과 ok/fail 만 넣는다. 오류 내용·주소는 서버 로그에만 남긴다.
확인은 동시에 돌고 각각 2초 제한이라 전체도 2초 남짓이다(요구 5초 안).
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable

import httpx
import redis.asyncio as aioredis
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)

CHECK_TIMEOUT = 2.0

Check = Callable[[], Awaitable[None]]


def redis_ping(url: str) -> Check:
    async def check() -> None:
        client = aioredis.from_url(
            url, socket_timeout=CHECK_TIMEOUT, socket_connect_timeout=CHECK_TIMEOUT
        )
        try:
            await client.ping()
        finally:
            await client.aclose()

    return check


def ollama_up(*base_urls: str) -> Check:
    """Ollama `/api/version` — 모델을 올리거나 생성하지 않는 가장 가벼운 확인. 주소가 여럿이면 모두 닿아야 ok."""

    async def check() -> None:
        async with httpx.AsyncClient(timeout=CHECK_TIMEOUT) as client:
            for url in dict.fromkeys(u.rstrip("/") for u in base_urls):
                (await client.get(f"{url}/api/version")).raise_for_status()

    return check


async def _run(name: str, check: Check) -> str:
    try:
        await asyncio.wait_for(check(), timeout=CHECK_TIMEOUT)
    except Exception as e:  # 어떤 실패든 fail — 이유는 로그에만
        logger.warning("[health] %s 실패: %s: %s", name, type(e).__name__, e)
        return "fail"
    return "ok"


async def health_response(checks: dict[str, Check]) -> JSONResponse:
    results = await asyncio.gather(*(_run(name, c) for name, c in checks.items()))
    statuses = dict(zip(checks, results, strict=True))
    ok = all(s == "ok" for s in statuses.values())
    return JSONResponse(
        {"status": "ok" if ok else "fail", "checks": statuses},
        status_code=200 if ok else 503,
        headers={"Cache-Control": "no-store"},
    )
