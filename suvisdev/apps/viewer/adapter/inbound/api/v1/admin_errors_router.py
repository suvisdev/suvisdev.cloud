"""관리자 전용 — 어드민 홈 "확인할 것"의 앱별 오류 수(최근 24시간, 12-17).

  GET /admin/errors   아직 해결 안 된 Sentry 오류를 service 태그(mova·news·home-ai·backend)별로 센다
                      (고친 오류는 Sentry에서 Resolve 하면 바로 빠진다)

- 읽기 토큰(SENTRY_AUTH_TOKEN, 권한 org:read — 조직 events API의 최소 권한)이 없으면 enabled=false — 홈 카드에서 줄을 뺀다.
- 조직·프로젝트·지역은 SENTRY_DSN에서 읽는다(o<조직>.ingest.<지역>.sentry.io/<프로젝트>) — 값을 두 번 적지 않게.
- 토큰은 서버 안에만 있고, 브라우저에는 서비스별 건수만 간다.
"""

from __future__ import annotations

import os
import re
from typing import Any

import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from shared.security.require_admin import AdminPrincipal, require_admin

admin_errors_router = APIRouter(prefix="/admin/errors", tags=["admin"])

_TIMEOUT = 10.0
# 12-17 실측: errors 데이터셋은 문서의 tag[service, string]을 400으로 거절하고 tags[service]는 받는다(응답 열 이름도 같음).
# 열 이름이 바뀌어도 읽히게 count() 아닌 열을 서비스로 읽는다.
_SERVICE_FIELD = "tags[service]"
_DSN = re.compile(r"@o(\d+)\.ingest\.(?:([a-z]+)\.)?sentry\.io/(\d+)$")


class ServiceErrors(BaseModel):
    service: str
    count: int


class ErrorsResponse(BaseModel):
    enabled: bool
    services: list[ServiceErrors] = []
    url: str | None = None


def sentry_target(dsn: str) -> tuple[str, str, str] | None:
    """DSN → (API 주소, 조직 id, 프로젝트 id). 지역이 없으면 미국 기본(sentry.io)."""
    m = _DSN.search(dsn.strip())
    if not m:
        return None
    org, region, project = m.groups()
    return f"https://{region + '.' if region else ''}sentry.io", org, project


def parse_counts(payload: Any) -> list[ServiceErrors]:
    rows = payload.get("data", []) if isinstance(payload, dict) else []
    out = []
    for r in rows:
        if not isinstance(r, dict):
            continue
        name = next((v for k, v in r.items() if k != "count()"), None)
        out.append(ServiceErrors(service=str(name or "backend"), count=int(r.get("count()") or 0)))
    return [s for s in out if s.count > 0]


@admin_errors_router.get("", response_model=ErrorsResponse)
async def admin_errors(_admin: AdminPrincipal = Depends(require_admin)) -> ErrorsResponse:
    token = os.getenv("SENTRY_AUTH_TOKEN", "").strip()
    target = sentry_target(os.getenv("SENTRY_DSN", ""))
    if not token or target is None:
        return ErrorsResponse(enabled=False)
    base, org, project = target
    params = {
        "dataset": "errors",
        "field": [_SERVICE_FIELD, "count()"],
        "project": project,
        "query": "is:unresolved",
        "statsPeriod": "24h",
        "sort": "-count()",
        "per_page": "20",
    }
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            res = await client.get(
                f"{base}/api/0/organizations/{org}/events/",
                params=params,
                headers={"Authorization": f"Bearer {token}"},
            )
            res.raise_for_status()
            payload = res.json()
    except (httpx.HTTPError, ValueError) as e:
        raise HTTPException(status_code=502, detail="Sentry 오류 수를 읽지 못했습니다.") from e
    return ErrorsResponse(
        enabled=True,
        services=parse_counts(payload),
        # 화면 주소는 지역 API 주소가 아니라 sentry.io(조직 id로 찾아감, 12-17 실측: 지역 주소는 404)
        url=f"https://sentry.io/organizations/{org}/issues/?project={project}&statsPeriod=24h",
    )
