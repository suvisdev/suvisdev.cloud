from __future__ import annotations

from abc import ABC, abstractmethod

from ontology.app.dtos.hub_knowledge_dto import HubKnowledgeHitDto, HubKnowledgeUpsertCommand


class HubKnowledgePort(ABC):
    @abstractmethod
    async def upsert(self, command: HubKnowledgeUpsertCommand, embedding: list[float]) -> int:
        """source_ref 기준 insert 또는 update — id 반환."""

    @abstractmethod
    async def search(
        self,
        vector: list[float],
        *,
        k: int,
        source: str | None = None,
        ref_prefix: str | None = None,
    ) -> list[HubKnowledgeHitDto]:
        """코사인 유사도 상위 k건. ref_prefix를 주면 source_ref가 그것으로 시작하는 것만."""

    @abstractmethod
    async def hybrid_search(
        self, vector: list[float], query: str, *, k: int, source: str, min_score: float = 0.0
    ) -> list[HubKnowledgeHitDto]:
        """벡터 검색과 낱말(BM25) 검색 순위를 RRF로 합친 상위 k건. score는 둘 다 코사인 유사도.
        코사인이 min_score 미만인 조각은 k건을 자르기 전에 뺀다."""
