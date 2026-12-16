"""용어 사전 후보 Input Port — 어드민 라우터가 의존하는 계약."""

from __future__ import annotations

from abc import ABC, abstractmethod

from mova.app.dtos.glossary_candidates_dto import GlossaryCandidateDto


class GlossaryCandidatesUseCase(ABC):
    @abstractmethod
    async def list_candidates(self, status: str, *, limit: int) -> list[GlossaryCandidateDto]: ...

    @abstractmethod
    async def approve(self, candidate_id: int, meaning: str) -> GlossaryCandidateDto | None:
        """뜻을 확정해 사전에 넣는다. 없는 번호면 None, 근거가 없거나 뜻이 비면 ValueError."""

    @abstractmethod
    async def reject(self, candidate_id: int) -> GlossaryCandidateDto | None:
        """사전에 넣지 않는다(이미 승인한 것을 내릴 때도). 없는 번호면 None."""
