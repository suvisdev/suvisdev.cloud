"""용어 사전 후보 PgRepository — GlossaryCandidateRepositoryPort 구현체."""

from __future__ import annotations

from dataclasses import asdict

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from mova.adapter.outbound.orm.market_conversations_orm import MovaConversationMessage
from mova.adapter.outbound.orm.market_glossary_candidates_orm import MovaGlossaryCandidate
from mova.app.dtos.glossary_candidates_dto import (
    STATUS_NO_SOURCE,
    STATUS_PENDING,
    GlossaryCandidateDto,
    GlossarySourceDto,
    NewGlossaryCandidate,
)
from mova.app.ports.output.glossary_candidates_repository import GlossaryCandidateRepositoryPort

EXAMPLE_CHARS = 120
# 어드민에 보이는 발화는 원문 메시지에서 그때 읽는다 — 지워진 메시지면 None
_WITH_EXAMPLE = select(
    MovaGlossaryCandidate, func.left(MovaConversationMessage.content, EXAMPLE_CHARS)
).outerjoin(
    MovaConversationMessage,
    MovaConversationMessage.id == MovaGlossaryCandidate.example_message_id,
)


def _to_dto(row: MovaGlossaryCandidate, example: str | None) -> GlossaryCandidateDto:
    return GlossaryCandidateDto(
        id=row.id,
        term=row.term,
        status=row.status,
        meaning=row.meaning,
        sources=tuple(
            GlossarySourceDto(source=s["source"], meaning=s["meaning"], url=s.get("url"))
            for s in row.sources
        ),
        example=example,
        created_at=row.created_at,
    )


class GlossaryCandidatesPgRepository(GlossaryCandidateRepositoryPort):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_by_status(self, status: str, *, limit: int) -> list[GlossaryCandidateDto]:
        rows = await self._session.execute(
            _WITH_EXAMPLE.where(MovaGlossaryCandidate.status == status)
            .order_by(MovaGlossaryCandidate.id.desc())
            .limit(limit)
        )
        return [_to_dto(r, example) for r, example in rows.tuples()]

    async def get(self, candidate_id: int) -> GlossaryCandidateDto | None:
        found = (
            await self._session.execute(
                _WITH_EXAMPLE.where(MovaGlossaryCandidate.id == candidate_id)
            )
        ).first()
        return _to_dto(*found) if found else None

    async def decide(
        self, candidate_id: int, status: str, meaning: str | None
    ) -> GlossaryCandidateDto | None:
        row = await self._session.get(MovaGlossaryCandidate, candidate_id)
        if row is None:
            return None
        row.status = status
        row.meaning = meaning
        row.decided_at = func.now()
        await self._session.commit()
        return await self.get(candidate_id)

    async def known_terms(self) -> set[str]:
        return set(await self._session.scalars(select(MovaGlossaryCandidate.term)))

    async def add_many(self, candidates: list[NewGlossaryCandidate]) -> int:
        if not candidates:
            return 0
        # 수집이 외부 자료를 찾는 동안 대화가 지워졌을 수 있다 — 남은 메시지만 FOR KEY SHARE로 잡아(커밋까지 못 지움)
        # 쓰고 나머지는 NULL로(ON DELETE SET NULL은 이미 저장된 행에만 걸려, 없으면 외래 키 위반으로 전부 실패)
        alive = set(
            await self._session.scalars(
                select(MovaConversationMessage.id)
                .where(MovaConversationMessage.id.in_({c.example_message_id for c in candidates}))
                .with_for_update(key_share=True)
            )
        )
        result = await self._session.execute(
            pg_insert(MovaGlossaryCandidate)
            .values(
                [
                    {
                        "term": c.term,
                        "example_message_id": c.example_message_id
                        if c.example_message_id in alive
                        else None,
                        "sources": [asdict(s) for s in c.sources],
                        "status": STATUS_PENDING if c.sources else STATUS_NO_SOURCE,
                    }
                    for c in candidates
                ]
            )
            .on_conflict_do_nothing(index_elements=["term"])
            .returning(MovaGlossaryCandidate.id)
        )
        await self._session.commit()
        return len(result.all())
