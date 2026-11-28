from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from shared.security.rate_limit import RateLimit
from shared.security.require_admin import AdminPrincipal, require_admin

from dispatch.adapter.inbound.api.schemas.receive_schema import (
    ReceiveItemSchema,
    ReceiveRequestSchema,
)
from dispatch.app.dtos.receive_dto import ReceiveSaveCommand
from dispatch.app.ports.input.receive_use_case import ReceiveUseCase
from dispatch.app.ports.output.dispatch_errors import DispatchError
from dispatch.dependencies.receive_provider import get_receive_use_case

receive_router = APIRouter(prefix="/receive", tags=["dispatch-receive"])
# 서명 없는 공개 수신(외부 시스템용)이라 아무나 DB에 쌓을 수 있다 — IP당 분당 20건으로 묶는다. 발신자는 이 주소로
# 바로 보낸다(Cloudflare가 실제 IP를 붙인다). Vercel 공개 프록시는 없앴다 — 모두 한 IP로 세져 남이 한도를 다 쓴다.
# 보내는 쪽이 정해지면 서명(HMAC)을 붙인다.
receive_rate_limit = RateLimit("dispatch_receive")
# 본문은 요청 제한을 통과한 뒤 직접 읽고 이 크기에서 끊는다 — 본문 매개변수로 받으면 FastAPI가 제한보다 먼저
# 전부 읽어 파싱한다. 최대 글(필드 한도 합 102,500자)을 전부 이모지 \u 이스케이프(글자당 12바이트)로 보내도 들어가는 크기
MAX_BODY_BYTES = 1_300_000


@receive_router.post(
    "",
    response_model=ReceiveItemSchema,
    dependencies=[Depends(receive_rate_limit)],
    # 본문을 직접 읽으니 명세에 본문 형식을 따로 적는다(Swagger 입력·생성 클라이언트용)
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {"application/json": {"schema": ReceiveRequestSchema.model_json_schema()}},
        }
    },
)
async def receive_item(
    request: Request,
    use_case: ReceiveUseCase = Depends(get_receive_use_case),
) -> ReceiveItemSchema:
    # JSON만 받는다 — text/plain 등은 브라우저가 사전 요청 없이 다른 사이트에서도 보낼 수 있다
    media = request.headers.get("content-type", "").split(";")[0].strip().lower()
    if media != "application/json":
        raise HTTPException(status_code=415, detail="application/json으로 보내 주세요.")
    raw = bytearray()
    async for chunk in request.stream():
        raw += chunk
        if len(raw) > MAX_BODY_BYTES:
            raise HTTPException(status_code=413, detail="본문이 너무 큽니다.")
    try:
        req = ReceiveRequestSchema.model_validate_json(bytes(raw))  # 빈 본문은 422
    except ValidationError as e:
        # 원본 바이트(input)는 빼고 — 깨진 UTF-8을 오류 응답에 넣다 500이 난다
        raise RequestValidationError(e.errors(include_url=False, include_input=False)) from e
    try:
        item = await use_case.save(
            ReceiveSaveCommand(sender=req.sender, subject=req.subject, body=req.body)
        )
    except DispatchError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail) from e
    return ReceiveItemSchema(
        id=item.id,
        sender=item.sender,
        subject=item.subject,
        body=item.body,
        received_at=item.received_at,
    )

    # 여기에 들어오면 로그를 작성해줘.
    # 여기에 들어오면 텔레그램으로 전송해줘


@receive_router.get("", response_model=list[ReceiveItemSchema])
async def list_receive(
    limit: int = Query(default=50, le=200),
    use_case: ReceiveUseCase = Depends(get_receive_use_case),
    _: AdminPrincipal = Depends(require_admin),
) -> list[ReceiveItemSchema]:
    items = await use_case.list_all(limit)
    return [
        ReceiveItemSchema(
            id=i.id, sender=i.sender, subject=i.subject, body=i.body, received_at=i.received_at
        )
        for i in items
    ]


@receive_router.delete("/{item_id}", status_code=204)
async def delete_receive(
    item_id: int,
    use_case: ReceiveUseCase = Depends(get_receive_use_case),
    _: AdminPrincipal = Depends(require_admin),
) -> Response:
    await use_case.delete(item_id)
    return Response(status_code=204)
