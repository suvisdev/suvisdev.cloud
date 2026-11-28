"""API 응답 보안 머리글과 CORS 허용 출처(2026-11-28, 충식님 보안 체크리스트 09 '보안 헤더'·'CORS에서 localhost 제거').

API는 JSON과 /api-login 화면만 내보내고 다른 사이트에 액자로 들어갈 일이 없다 — 액자·형식 추측·리퍼러를 막는다.
CSP는 /docs(Swagger)가 CDN 스크립트를 쓰므로 여기서 걸지 않는다.
"""

from __future__ import annotations

from collections.abc import Mapping

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

SITE_ORIGINS = ["https://suvisdev.cloud", "https://www.suvisdev.cloud"]
LOCAL_ORIGIN = "http://localhost:3000"


def allowed_origins(environ: Mapping[str, str]) -> list[str]:
    """운영(k3s 파드 — 쿠버네티스가 KUBERNETES_SERVICE_HOST를 넣는다)에선 사이트 출처만, 로컬 개발에선 localhost:3000도."""
    return SITE_ORIGINS if environ.get("KUBERNETES_SERVICE_HOST") else [*SITE_ORIGINS, LOCAL_ORIGIN]


HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Strict-Transport-Security": "max-age=31536000",
}


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        response = await call_next(request)
        for name, value in HEADERS.items():
            response.headers.setdefault(name, value)
        return response
