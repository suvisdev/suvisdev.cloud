from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response
from shared.security.rate_limit import RateLimit, client_ip, from_bff
from shared.security.require_admin import AdminPrincipal, require_admin
from shared.security.require_user import optional_user
from shared.security.source_hash import source_hash
from shared.user_agent import is_bot_user_agent

from analytics.adapter.inbound.api.schemas.visitor_schema import (
    AccountPresenceSchema,
    DailyVisitorCountSchema,
    VisitorEventRowSchema,
    VisitorEventsRequestSchema,
    VisitorSummarySchema,
    VisitPingRequestSchema,
)
from analytics.app.dtos.visitor_event_dto import VisitorEventInputDto
from analytics.app.ports.input.get_visitor_summary_use_case import GetVisitorSummaryUseCase
from analytics.app.ports.input.list_visitor_events_use_case import ListVisitorEventsUseCase
from analytics.app.ports.input.record_visit_use_case import RecordVisitUseCase
from analytics.app.ports.input.record_visitor_events_use_case import RecordVisitorEventsUseCase
from analytics.app.use_cases.record_visitor_events_interactor import is_recordable
from analytics.dependencies.visitor_provider import (
    get_list_visitor_events_use_case,
    get_record_visit_use_case,
    get_record_visitor_events_use_case,
    get_visitor_summary_use_case,
)

visitor_router = APIRouter(prefix="/visitors", tags=["analytics-visitors"])


def _user_id_or_anonymous(
    request: Request, authorization: str | None = Header(default=None)
) -> int | None:
    """기록용 신원 — 토큰이 없거나 잘못됐으면 익명(None). optional_user는 잘못된 토큰에 401을 내는데,
    방문 기록이 실패한다고 사용자 화면에 영향이 가면 안 되고 만료 직전 토큰도 흔하다.

    access가 만료된 회원은 BFF가 auth 게이트웨이에 refresh를 회전 없이 확인해(`/auth/session/subject`, 로그아웃한
    세션은 거절) 계정을 `X-Visitor-User`로 넘긴다. 공유 비밀값이 맞을 때만 믿는다 — 브라우저가 직접 붙인 값은 무시."""
    try:
        principal = optional_user(authorization)
    except HTTPException:
        principal = None
    if principal:
        return principal.user_id
    relayed = request.headers.get("x-visitor-user", "")
    if relayed.lstrip("-").isdigit() and from_bff(request):
        return int(relayed)
    return None


@visitor_router.post("/ping", status_code=204)
async def ping(
    req: VisitPingRequestSchema,
    request: Request,
    use_case: RecordVisitUseCase = Depends(get_record_visit_use_case),
    user_id: int | None = Depends(_user_id_or_anonymous),
    events: RecordVisitorEventsUseCase = Depends(get_record_visitor_events_use_case),
) -> Response:
    # 무인증: 로그인하지 않은 익명 방문자도 집계 대상이라 인증을 요구할 수 없다.
    # 받는 값은 클라이언트가 만든 UUID 문자열 1개뿐(PII 없음), (visitor_id, visit_date)
    # upsert 1건만 발생해 남용 시 영향 범위가 제한적이다.
    # User-Agent는 봇 판정용(사람·봇 구분, 2026-09-29) — 브라우저 fetch가 자동으로 붙인다.
    await use_case.record(req.visitor_id, request.headers.get("user-agent"))
    # 로그인했으면(토큰은 BFF가 붙임) 계정의 '접속 중'도 갱신 — 페이지를 읽기만 하면 사건이 없어서다.
    await events.heartbeat(user_id, request.headers.get("user-agent"))
    return Response(status_code=204)


@visitor_router.get("/summary", response_model=VisitorSummarySchema)
async def summary(
    _: AdminPrincipal = Depends(require_admin),
    use_case: GetVisitorSummaryUseCase = Depends(get_visitor_summary_use_case),
) -> VisitorSummarySchema:
    dto = await use_case.summary()
    return VisitorSummarySchema(
        now_active=dto.now_active,
        today=dto.today,
        today_bots=dto.today_bots,
        today_one_shot=dto.today_one_shot,
        last_7_days_total=dto.last_7_days_total,
        cumulative_total=dto.cumulative_total,
        last_7_days_series=[
            DailyVisitorCountSchema(date=d.date, count=d.count, bots=d.bots, one_shot=d.one_shot)
            for d in dto.last_7_days_series
        ],
    )


# 무인증 쓰기라 빈도를 막는다. 로그인 요청은 토큰으로 신원이 확인돼 계정별로만 센다. 익명은 방문자 ID별 +
# IP별(ID를 바꿔 가며 보내는 경우). IP는 BFF가 공유 비밀값과 함께 넘긴 원 IP다(client_ip) — 비밀값이 아직 없으면
# 모든 브라우저 요청이 Vercel IP로 보여 IP 한도가 익명 전체 상한처럼 동작한다(사람은 초당 1번도 안 누른다).
# 어느 쪽이든 로그인 기록은 막히지 않는다.
_per_account = RateLimit("visitor_events_user", max_requests=60, window_seconds=60)
_per_visitor = RateLimit("visitor_events", max_requests=60, window_seconds=60)
_per_ip = RateLimit("visitor_events_ip", max_requests=300, window_seconds=60)


def visitor_events_rate_limit(
    req: VisitorEventsRequestSchema,
    request: Request,
    user_id: int | None = Depends(_user_id_or_anonymous),
) -> None:
    # 어차피 저장하지 않을 요청(봇·관리자·모르는 행동·/admin 경로)은 세지 않는다 — 한도를 갉아먹어 정상 기록을 막지 않게.
    # 저장 규칙은 interactor와 같다. 잘못된 방문자 ID는 아래에서 그대로 세니(형식만 틀린 반복) 여기선 안 거른다.
    if (
        is_bot_user_agent(request.headers.get("user-agent"))
        or (user_id is not None and user_id < 0)
        or not any(is_recordable(e.action, e.path) for e in req.events)
    ):
        return
    if user_id is not None:
        _per_account.check(str(user_id))
        return
    try:  # 표기만 다른 같은 UUID(대문자·중괄호)가 따로 세지지 않게 저장 형식과 같은 표준형으로 센다
        visitor_key = str(uuid.UUID(req.visitor_id))
    except ValueError:
        visitor_key = req.visitor_id  # 형식이 틀리면 interactor가 버린다 — 그래도 횟수는 센다
    # 방문자 한도와 IP 한도를 한 번에(원자) — 한쪽에서 거절된 요청은 다른 쪽을 쓰지 않는다.
    # IP 한도는 출처 지문과 같은 단위로 센다 — IPv6 는 /64 하나가 한 출처라 주소를 바꿔 가며 한도를 늘리지 못하게
    ip = client_ip(request)
    _per_visitor.check_with(visitor_key, _per_ip, source_hash(ip) or ip)


@visitor_router.post("/events", status_code=204)
async def record_events(
    req: VisitorEventsRequestSchema,
    request: Request,
    _limit: None = Depends(visitor_events_rate_limit),
    user_id: int | None = Depends(_user_id_or_anonymous),
    use_case: RecordVisitorEventsUseCase = Depends(get_record_visitor_events_use_case),
) -> Response:
    # 무인증: ping과 같은 이유(익명 방문자도 기록 대상). 한 요청에 사건 20개·문자열 길이 상한(스키마),
    # 행동은 page_view·click만 받는다(interactor). 로그인했으면 토큰의 사용자로만 기록한다 — 본문으로는
    # 신원을 받지 않아 남의 계정으로 기록을 꾸밀 수 없다.
    await use_case.record(
        req.visitor_id,
        user_id,
        [
            VisitorEventInputDto(action=e.action, path=e.path, label=e.label, at_ms=e.at)
            for e in req.events
        ],
        request.headers.get("user-agent"),
        # 출처 지문 — 원 IP는 BFF가 공유 비밀값과 함께 넘긴 값(client_ip). 비밀값이 아직 없으면 모든 브라우저
        # 요청이 Vercel IP라 지문이 하나로 모인다(구분이 안 될 뿐 틀린 값은 아님).
        source_hash(client_ip(request)),
    )
    return Response(status_code=204)


@visitor_router.get("/events", response_model=list[VisitorEventRowSchema])
async def list_events(
    limit: int = Query(default=200, ge=1, le=500),
    visitor_id: str | None = Query(default=None, max_length=64),
    user_id: int | None = Query(default=None),
    members_only: bool = Query(default=False),
    source: str | None = Query(default=None, max_length=32),
    exclude_source: str | None = Query(default=None, max_length=32),
    _: AdminPrincipal = Depends(require_admin),
    use_case: ListVisitorEventsUseCase = Depends(get_list_visitor_events_use_case),
) -> list[VisitorEventRowSchema]:
    rows = await use_case.events(
        limit=limit,
        visitor_id=visitor_id,
        user_id=user_id,
        members_only=members_only,
        source=source,
        exclude_source=exclude_source,
    )
    return [
        VisitorEventRowSchema(
            occurred_at=r.occurred_at,
            visitor_id=r.visitor_id,
            user_id=r.user_id,
            account=r.account,
            action=r.action,
            path=r.path,
            label=r.label,
            source=r.source,
        )
        for r in rows
    ]


@visitor_router.get("/accounts", response_model=list[AccountPresenceSchema])
async def list_accounts(
    _: AdminPrincipal = Depends(require_admin),
    use_case: ListVisitorEventsUseCase = Depends(get_list_visitor_events_use_case),
) -> list[AccountPresenceSchema]:
    return [
        AccountPresenceSchema(
            user_id=a.user_id,
            username=a.username,
            nickname=a.nickname,
            last_seen_at=a.last_seen_at,
            online=a.online,
        )
        for a in await use_case.accounts()
    ]
