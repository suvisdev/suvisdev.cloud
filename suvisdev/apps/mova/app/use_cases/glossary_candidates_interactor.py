"""용어 사전 후보 — 어드민이 승인한 말만 사전에 들어간다(ADR-0049)."""

from __future__ import annotations

from mova.app.dtos.glossary_candidates_dto import (
    MEANING_MAX_CHARS,
    STATUS_APPROVED,
    STATUS_REJECTED,
    STATUSES,
    GlossaryCandidateDto,
)
from mova.app.ports.input.glossary_candidates_use_case import GlossaryCandidatesUseCase
from mova.app.ports.output.glossary_candidates_repository import GlossaryCandidateRepositoryPort


class GlossaryCandidatesInteractor(GlossaryCandidatesUseCase):
    def __init__(self, repository: GlossaryCandidateRepositoryPort) -> None:
        self._repo = repository

    async def list_candidates(self, status: str, *, limit: int) -> list[GlossaryCandidateDto]:
        if status not in STATUSES:
            raise ValueError(f"status 는 {' | '.join(STATUSES)} 중 하나")
        return await self._repo.list_by_status(status, limit=limit)

    async def approve(self, candidate_id: int, meaning: str) -> GlossaryCandidateDto | None:
        meaning = " ".join(meaning.split())
        if not meaning or len(meaning) > MEANING_MAX_CHARS:
            raise ValueError(f"뜻은 1~{MEANING_MAX_CHARS}자")
        candidate = await self._repo.get(candidate_id)
        if candidate is None:
            return None
        if not candidate.sources:
            # 뜻은 공개 자료에서만 가져온다 — 근거 없는 말을 넣으면 누구든 채팅으로 뜻을 심을 수 있다
            raise ValueError("공개 자료 근거가 없는 말은 승인할 수 없습니다")
        return await self._repo.decide(candidate_id, STATUS_APPROVED, meaning)

    async def reject(self, candidate_id: int) -> GlossaryCandidateDto | None:
        return await self._repo.decide(candidate_id, STATUS_REJECTED, None)
