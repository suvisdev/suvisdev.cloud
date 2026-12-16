"""Sentry 오류 보고 — `SENTRY_DSN`이 있을 때만 켜고, 오류만 보내며 개인정보는 빼고 보낸다(12-16).

- DSN이 없으면 SDK를 불러오지도 않는다(아무것도 안 보냄).
- 성능 추적(traces)·프로파일·세션은 끈다 — 무료 한도는 오류에만 쓴다.
- sentry-sdk 3.x는 기본으로 사용자 정보·요청 본문·LLM 입출력·프레임 변수를 모으므로 `data_collection`으로 전부 끈다.
- `before_send`가 한 번 더 지운다: 로그인 토큰·쿠키 헤더, 요청 본문·쿠키, 이메일 모양 문자열.
- Zabbix가 1분마다 부르는 /health·/healthz 요청에서 난 이벤트는 보내지 않는다.
- 오류마다 `service` 태그(mova·news·home-ai·backend) — 요청 경로 앞부분만 본다(본문·사용자 정보는 안 씀).
"""

from __future__ import annotations

import logging
import os
import re
from typing import Any
from urllib.parse import urlsplit

logger = logging.getLogger(__name__)

_FILTERED = "[Filtered]"
_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
# 값이 통째로 빠지는 요청 헤더(소문자). 아이피 헤더도 개인정보로 본다.
_DROP_HEADERS = frozenset(
    {
        "authorization",
        "cookie",
        "set-cookie",
        "x-api-key",
        "x-bff-secret",
        "cf-connecting-ip",
        "x-forwarded-for",
        "x-real-ip",
    }
)
_HEALTH_LAST_SEGMENTS = frozenset({"health", "healthz"})
# 한 백엔드에 mova·news·홈 AI가 함께 돌아 한 Sentry 프로젝트에 섞인다 — 요청 경로 앞부분만 보고 service 태그를 단다
_SERVICE_PREFIXES = (
    ("/mova", "mova"),
    ("/api/v1/news", "news"),
    ("/news", "news"),
    ("/portfolio", "home-ai"),
)

_DATA_COLLECTION: dict[str, Any] = {
    "user_info": False,
    "cookies": {"mode": "off"},
    # SDK 기본 금지어(auth·token·session·key …)에 쿠키·아이피 헤더를 더한다
    "http_headers": {
        "request": {"mode": "denylist", "terms": ["cookie", "forwarded", "ip", "bff"]}
    },
    "http_bodies": [],
    "url_query_params": {"mode": "denylist", "terms": ["email"]},
    "gen_ai": {"inputs": False, "outputs": False},
    "database_query_data": False,
    "stack_frame_variables": False,
}


def sentry_options(dsn: str) -> dict[str, Any]:
    return {
        "dsn": dsn,
        "environment": os.getenv("SENTRY_ENVIRONMENT", "").strip() or "production",
        # 배포가 넘기는 버전 값이 아직 없다 — SENTRY_RELEASE가 있으면 쓰고 없으면 비운다(컨테이너엔 .git이 없다)
        "release": os.getenv("SENTRY_RELEASE", "").strip() or None,
        "data_collection": _DATA_COLLECTION,
        "traces_sample_rate": None,
        "auto_session_tracking": False,
        "before_send": before_send,
    }


def init_sentry() -> bool:
    """`SENTRY_DSN`이 있으면 Sentry를 켜고 True. 없으면 아무것도 하지 않고 False."""
    dsn = os.getenv("SENTRY_DSN", "").strip()
    if not dsn:
        return False
    import sentry_sdk

    sentry_sdk.init(**sentry_options(dsn))
    logger.info("[sentry] 오류 보고 켜짐(성능 추적 끔)")
    return True


def _is_health(event: dict[str, Any]) -> bool:
    url = (event.get("request") or {}).get("url") or ""
    path = urlsplit(url).path.rstrip("/")
    return path.rsplit("/", 1)[-1] in _HEALTH_LAST_SEGMENTS if path else False


def _service(event: dict[str, Any]) -> str:
    path = urlsplit((event.get("request") or {}).get("url") or "").path
    for prefix, service in _SERVICE_PREFIXES:
        if path == prefix or path.startswith(prefix + "/"):
            return service
    return "backend"


def _scrub_emails(value: Any) -> Any:
    if isinstance(value, str):
        return _EMAIL.sub(_FILTERED, value)
    if isinstance(value, dict):
        return {
            k: _FILTERED if isinstance(k, str) and "email" in k.lower() else _scrub_emails(v)
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [_scrub_emails(v) for v in value]
    return value


def before_send(event: dict[str, Any], hint: dict[str, Any]) -> dict[str, Any] | None:
    if _is_health(event):
        return None
    tags = event.get("tags")
    event["tags"] = {**(tags if isinstance(tags, dict) else {}), "service": _service(event)}
    event.pop("user", None)
    request = event.get("request")
    if isinstance(request, dict):
        request.pop("data", None)
        request.pop("cookies", None)
        headers = request.get("headers")
        if isinstance(headers, dict):
            request["headers"] = {
                k: v for k, v in headers.items() if k.lower() not in _DROP_HEADERS
            }
    scrubbed: dict[str, Any] = _scrub_emails(event)
    return scrubbed
