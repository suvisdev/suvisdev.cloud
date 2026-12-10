"""용어 사전 후보 라우터 — 어드민 전용. 승인한 말만 채팅 사전에 들어간다(ADR-0049)."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from shared.security.require_admin import AdminPrincipal, require_admin

from mova.app.dtos.glossary_candidates_dto import (
    MEANING_MAX_CHARS,
    STATUS_PENDING,
    GlossaryCandidateDto,
)
from mova.app.ports.input.glossary_candidates_use_case import GlossaryCandidatesUseCase
from mova.dependencies.glossary_provider import get_glossary_candidates_use_case

glossary_router = APIRouter(prefix="/glossary", tags=["mova-glossary"])


class GlossarySourceSchema(BaseModel):
    source: str
    meaning: str
    url: str | None


class GlossaryCandidateSchema(BaseModel):
    id: int
    term: str
    status: str
    meaning: str | None
    sources: list[GlossarySourceSchema]
    example: str | None
    created_at: datetime


class ApproveRequest(BaseModel):
    meaning: str = Field(min_length=1, max_length=MEANING_MAX_CHARS)


def _schema(dto: GlossaryCandidateDto) -> GlossaryCandidateSchema:
    return GlossaryCandidateSchema.model_validate(dto, from_attributes=True)


def _found(dto: GlossaryCandidateDto | None) -> GlossaryCandidateSchema:
    if dto is None:
        raise HTTPException(status_code=404, detail="후보를 찾을 수 없습니다")
    return _schema(dto)


@glossary_router.get("/candidates", response_model=list[GlossaryCandidateSchema])
async def list_candidates(
    status: str = Query(STATUS_PENDING, description="pending | approved | rejected | no_source"),
    limit: int = Query(100, ge=1, le=500),
    _: AdminPrincipal = Depends(require_admin),
    use_case: GlossaryCandidatesUseCase = Depends(get_glossary_candidates_use_case),
) -> list[GlossaryCandidateSchema]:
    try:
        return [_schema(d) for d in await use_case.list_candidates(status, limit=limit)]
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e


@glossary_router.post("/candidates/{candidate_id}/approve", response_model=GlossaryCandidateSchema)
async def approve_candidate(
    candidate_id: int,
    body: ApproveRequest,
    _: AdminPrincipal = Depends(require_admin),
    use_case: GlossaryCandidatesUseCase = Depends(get_glossary_candidates_use_case),
) -> GlossaryCandidateSchema:
    try:
        return _found(await use_case.approve(candidate_id, body.meaning))
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e


@glossary_router.post("/candidates/{candidate_id}/reject", response_model=GlossaryCandidateSchema)
async def reject_candidate(
    candidate_id: int,
    _: AdminPrincipal = Depends(require_admin),
    use_case: GlossaryCandidatesUseCase = Depends(get_glossary_candidates_use_case),
) -> GlossaryCandidateSchema:
    return _found(await use_case.reject(candidate_id))
