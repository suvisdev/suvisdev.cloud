"""용어 사전 후보 Output Port — PgRepository가 구현한다."""

from __future__ import annotations

from abc import ABC, abstractmethod

from mova.app.dtos.glossary_candidates_dto import GlossaryCandidateDto, NewGlossaryCandidate


class GlossaryCandidateRepositoryPort(ABC):
    @abstractmethod
    async def list_by_status(self, status: str, *, limit: int) -> list[GlossaryCandidateDto]:
        """상태별 후보, 새것부터."""

    @abstractmethod
    async def get(self, candidate_id: int) -> GlossaryCandidateDto | None: ...

    @abstractmethod
    async def decide(
        self, candidate_id: int, status: str, meaning: str | None
    ) -> GlossaryCandidateDto | None:
        """상태와 확정한 뜻을 저장한다. 없는 번호면 None."""

    @abstractmethod
    async def known_terms(self) -> set[str]:
        """이미 기록된 낱말(상태와 관계없이) — 다시 찾아보지 않게."""

    @abstractmethod
    async def add_many(self, candidates: list[NewGlossaryCandidate]) -> int:
        """새 후보를 넣고 넣은 수를 돌려준다. 이미 있는 낱말은 건드리지 않는다."""
