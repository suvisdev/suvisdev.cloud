"""Sentry 연결 훈련(2026-12-16, 일회성 — 확인 뒤 이 파일과 main.py 두 줄을 지운다).

`SENTRY_DRILL_TOKEN`이 설정돼 있고 요청 머리글 `X-Sentry-Drill`이 그 값과 같을 때만, 아래 세 경로에서
실제 예외를 던진다. 앱이 평소처럼 500을 내고 SDK가 스스로 Sentry에 보내는지(서비스 태그·가리기 포함)를 본다.
토큰이 없으면 미들웨어 자체가 붙지 않고, 일반 요청(머리글 없음·다른 값)은 그대로 지나간다.
"""

from __future__ import annotations

import hmac

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp

DRILL_TARGETS = frozenset(
    {
        ("POST", "/portfolio/chat"),  # 홈 AI
        ("POST", "/mova/chat"),
        ("GET", "/mova/rankings/hot"),
    }
)


_HEADER = b"x-sentry-drill"


class UpstreamPayloadError(RuntimeError):
    """훈련용으로 일부러 낸 오류. 자동 수리 시험에 쓰려고 이름·메시지는 실제 버그처럼 둔다(12-16 사용자)."""


class SentryDrillMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp, token: str) -> None:
        super().__init__(app)
        self._token = token.encode()

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if (request.method, request.url.path) in DRILL_TARGETS and self._is_drill(request):
            raise UpstreamPayloadError(
                f"unexpected upstream payload for {request.method} {request.url.path}: missing key 'items'"
            )
        return await call_next(request)

    def _is_drill(self, request: Request) -> bool:
        # 바이트끼리 비교한다(비ASCII 머리글도 예외 없이 거짓). 맞으면 머리글을 요청에서 빼 토큰이 Sentry로 가지 않게 한다
        raw = request.scope["headers"]
        if not any(k == _HEADER and hmac.compare_digest(v, self._token) for k, v in raw):
            return False
        request.scope["headers"] = [(k, v) for k, v in raw if k != _HEADER]
        return True
