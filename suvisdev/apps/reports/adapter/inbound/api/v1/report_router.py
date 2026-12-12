"""다른 프로젝트가 보내는 보안 점검 결과·일별 지표를 받고, 어드민이 프로젝트별로 본다(2026-12-12).

보내는 쪽(쿠모니지·arda 등)은 기계용 고정 토큰 `PROJECT_REPORT_TOKEN`을 Bearer로 붙인다. 토큰이 비어 있으면
받기를 끈다(503). 보기는 로그인한 어드민만 — 허브 색인·홈 AI 채팅·공개 문서에는 넣지 않는다.
"""

from __future__ import annotations

import json
import os
import secrets

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response
from pydantic import BaseModel, ValidationError
from shared.security.require_admin import AdminPrincipal, require_admin

from reports.adapter.inbound.api.schemas import (
    DailyMetricsIn,
    DailyMetricsOut,
    ProjectReportOut,
    SecurityReportIn,
    SecurityReportOut,
)
from reports.app.ports.output.project_report_repository import DailyMetrics, SecurityReport
from reports.app.use_cases.project_report_interactor import ProjectReportInteractor
from reports.dependencies.project_report_provider import get_project_report_interactor

report_router = APIRouter(prefix="/reports", tags=["reports"])

_MAX_METRICS_BYTES = 8_000
# 본문 상한 — 문제 200개 × 500자 + 여유. 토큰을 확인한 뒤에만, 이만큼만 읽는다(공개 경로라 큰 본문으로 메모리를 못 채우게)
_MAX_BODY_BYTES = 128_000


def require_report_token(authorization: str | None = Header(default=None)) -> None:
    expected = os.getenv("PROJECT_REPORT_TOKEN", "").strip()
    if not expected:
        raise HTTPException(status_code=503, detail="보고 받기가 꺼져 있습니다.")
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="인증이 필요합니다.")
    given = authorization.removeprefix("Bearer ").strip()
    if not secrets.compare_digest(given.encode(), expected.encode()):
        raise HTTPException(status_code=401, detail="인증이 필요합니다.")


def _has_nul(v: object) -> bool:
    if isinstance(v, str):
        return "\x00" in v
    if isinstance(v, dict):
        return any(_has_nul(k) or _has_nul(x) for k, x in v.items())
    if isinstance(v, list):
        return any(_has_nul(x) for x in v)
    return False


async def _read_body[T: BaseModel](request: Request, model: type[T]) -> T:
    """토큰 확인(의존성) 뒤에 부른다. 본문을 상한까지만 읽고 모델로 검증한다."""
    declared = request.headers.get("content-length")
    if declared and declared.isdigit() and int(declared) > _MAX_BODY_BYTES:
        raise HTTPException(status_code=413, detail="본문이 너무 큽니다.")
    raw = bytearray()
    async for chunk in request.stream():
        raw += chunk
        if len(raw) > _MAX_BODY_BYTES:
            raise HTTPException(status_code=413, detail="본문이 너무 큽니다.")
    try:
        return model.model_validate_json(bytes(raw))
    except ValidationError as e:
        raise HTTPException(
            status_code=422,
            detail=e.errors(include_url=False, include_input=False, include_context=False),
        ) from e


# 본문을 함수 인자로 받지 않는다 — FastAPI는 본문 인자를 의존성(토큰 확인)보다 먼저 읽고 파싱한다
@report_router.post("/security", status_code=204, dependencies=[Depends(require_report_token)])
async def receive_security(
    request: Request,
    use_case: ProjectReportInteractor = Depends(get_project_report_interactor),
) -> Response:
    body = await _read_body(request, SecurityReportIn)
    # 같은 project·ran_at을 다시 보내도 한 번만 저장되고 응답은 같다(보내는 쪽 재시도가 안전하게)
    await use_case.receive_security_report(
        SecurityReport(body.project, body.ran_at, body.ok, body.problems)
    )
    return Response(status_code=204)


@report_router.post("/metrics", status_code=204, dependencies=[Depends(require_report_token)])
async def receive_metrics(
    request: Request,
    use_case: ProjectReportInteractor = Depends(get_project_report_interactor),
) -> Response:
    body = await _read_body(request, DailyMetricsIn)
    try:  # NaN·Infinity는 JSON 표준 밖이라 JSONB가 거부한다(저장 때 500) — 받을 때 422로
        encoded = json.dumps(body.metrics, ensure_ascii=False, allow_nan=False).encode()
    except ValueError as e:
        raise HTTPException(
            status_code=422, detail="지표에 NaN·Infinity는 넣을 수 없습니다."
        ) from e
    if _has_nul(body.metrics):  # 키·값의 널 문자도 JSONB가 거부한다
        raise HTTPException(status_code=422, detail="지표에 널 문자는 넣을 수 없습니다.")
    if len(encoded) > _MAX_METRICS_BYTES:
        raise HTTPException(status_code=413, detail="지표가 너무 큽니다.")
    await use_case.receive_daily_metrics(DailyMetrics(body.project, body.day, body.metrics))
    return Response(status_code=204)


@report_router.get("/projects", response_model=list[str])
async def list_projects(
    _: AdminPrincipal = Depends(require_admin),
    use_case: ProjectReportInteractor = Depends(get_project_report_interactor),
) -> list[str]:
    return await use_case.projects()


@report_router.get("/projects/{project}", response_model=ProjectReportOut)
async def project_report(
    project: str,
    days: int = Query(default=90, ge=1, le=400),
    _: AdminPrincipal = Depends(require_admin),
    use_case: ProjectReportInteractor = Depends(get_project_report_interactor),
) -> ProjectReportOut:
    v = await use_case.view(project, days=days)

    def out(r: SecurityReport) -> SecurityReportOut:
        return SecurityReportOut(ran_at=r.ran_at, ok=r.ok, problems=r.problems)

    return ProjectReportOut(
        project=v.project,
        last_report=out(v.last_report) if v.last_report else None,
        stale=v.stale,
        recent_reports=[out(r) for r in v.recent_reports],
        daily=[DailyMetricsOut(day=d.day, metrics=d.metrics) for d in v.daily],
    )
