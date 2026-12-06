from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from ontology.adapter.outbound.orm.hub_knowledge_orm import HubKnowledgeOrm
from ontology.app.dtos.hub_knowledge_dto import HubKnowledgeHitDto, HubKnowledgeUpsertCommand
from ontology.app.ports.output.hub_knowledge_port import HubKnowledgePort


class HubKnowledgeRepository(HubKnowledgePort):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def upsert(self, command: HubKnowledgeUpsertCommand, embedding: list[float]) -> int:
        """**flush만 하고 commit은 하지 않는다 — 호출자가 커밋해야 한다.**

        FastAPI 경로에선 `get_mova_db()` 의존성이 응답 종료 시 커밋해 주지만,
        일회성 스크립트가 `get_mova_session_factory()`로 세션을 직접 열면
        아무도 커밋하지 않아 **작업이 통째로 사라진다**(2026-08-02 발견).
        같은 저장소의 `MoviesPgRepository.update_*`는 메서드 안에서 커밋하므로
        레포지토리마다 정책이 다르다 — 스크립트를 새로 쓸 땐 쓰는 레포지토리가
        어느 쪽인지 확인할 것. 커밋하는 예: `scripts/ingest_hub_knowledge.py`.
        """
        stmt = (
            insert(HubKnowledgeOrm)
            .values(
                source=command.source,
                source_ref=command.source_ref,
                title=command.title,
                content=command.content,
                embedding=embedding,
            )
            .on_conflict_do_update(
                index_elements=[HubKnowledgeOrm.source_ref],
                set_={
                    "title": command.title,
                    "content": command.content,
                    "embedding": embedding,
                },
            )
            .returning(HubKnowledgeOrm.id)
        )
        result = await self._session.execute(stmt)
        await self._session.flush()
        return result.scalar_one()

    async def search(
        self,
        vector: list[float],
        *,
        k: int,
        source: str | None = None,
        ref_prefix: str | None = None,
    ) -> list[HubKnowledgeHitDto]:
        distance = HubKnowledgeOrm.embedding.cosine_distance(vector)
        stmt = select(HubKnowledgeOrm, distance.label("distance")).where(
            HubKnowledgeOrm.embedding.is_not(None)
        )
        if source:
            stmt = stmt.where(HubKnowledgeOrm.source == source)
        if ref_prefix:
            stmt = stmt.where(HubKnowledgeOrm.source_ref.startswith(ref_prefix, autoescape=True))
        # `+ 0`은 HNSW 색인을 안 타게 해 정확 정렬로 찾는다. 색인(ef_search 40)은 후보를 40개만 보고
        # 출처 필터를 거쳐 영화 검색의 정답을 놓쳤다(12-03 평가 MRR@8 0.567 → 정확 정렬 0.601, 지연은
        # 둘 다 약 16ms). `apps/mova/_docs/MOVA_RETRIEVAL_RUNLOG.md`
        # ponytail: 순차 스캔이라 문서 수에 비례해 느려진다. 수만 편이 되면 색인 + 탐색 폭 조정으로 돌아간다.
        stmt = stmt.order_by(distance + 0).limit(k)

        rows = (await self._session.execute(stmt)).all()
        return [
            HubKnowledgeHitDto(
                source_ref=row.HubKnowledgeOrm.source_ref,
                title=row.HubKnowledgeOrm.title,
                content=row.HubKnowledgeOrm.content,
                score=1.0 - float(row.distance),
            )
            for row in rows
        ]
