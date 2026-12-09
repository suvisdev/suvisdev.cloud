from __future__ import annotations

import asyncio
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy import func, literal, select
from sqlalchemy.dialects.postgresql import aggregate_order_by, insert
from sqlalchemy.ext.asyncio import AsyncSession

from ontology.adapter.outbound.orm.hub_knowledge_orm import HubKnowledgeOrm
from ontology.adapter.outbound.repositories.keyword_index import Bm25Index, tokenize
from ontology.app.dtos.hub_knowledge_dto import HubKnowledgeHitDto, HubKnowledgeUpsertCommand
from ontology.app.ports.output.hub_knowledge_port import HubKnowledgePort

# 하이브리드(12-08 홈 AI 평가 43문항, 운영 색인 사본): 벡터만 Hit@6 0.84·MRR@6 0.75 → RRF 0.91·0.80.
# 각 방식 상위 _POOL개 순위만 합친다. k=60은 RRF 논문 기본값.
_RRF_K = 60
_POOL = 50


@dataclass(frozen=True)
class _KeywordCorpus:
    signature: tuple[int, str | None]
    hits: list[HubKnowledgeHitDto]  # score는 비워 둠(0) — 질문마다 DB에서 코사인으로 채운다
    index: Bm25Index


# 출처별 낱말 색인. 질문마다 조각 내용의 해시를 DB에 물어 바뀌었으면 다시 만든다(색인은 밤마다 다시 넣는다).
# ponytail: 파드 메모리에 출처의 조각 전부를 둔다 — 홈 AI 324조각. 수만 건이 되면 DB 전문 검색으로 옮긴다.
_corpora: dict[str, _KeywordCorpus] = {}


def fuse_rrf(*rankings: Sequence[str], k: int = _RRF_K) -> list[str]:
    """여러 순위(source_ref 목록)를 Reciprocal Rank Fusion으로 합친다 — 등수만 쓰므로 점수 척도가 달라도 된다."""
    score: dict[str, float] = defaultdict(float)
    for ranking in rankings:
        for rank, ref in enumerate(ranking, 1):
            score[ref] += 1 / (k + rank)
    return sorted(score, key=lambda ref: -score[ref])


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

    async def hybrid_search(
        self, vector: list[float], query: str, *, k: int, source: str, min_score: float = 0.0
    ) -> list[HubKnowledgeHitDto]:
        dense = await self.search(vector, k=_POOL, source=source)
        corpus = await self._keyword_corpus(source)
        scores = corpus.index.scores(tokenize(query))
        keyword = sorted((i for i, s in enumerate(scores) if s > 0), key=lambda i: -scores[i])[
            :_POOL
        ]
        by_ref = {h.source_ref: h for h in dense}
        # 낱말로만 찾은 후보의 유사도는 DB의 지금 임베딩으로 잰다 — 캐시에 벡터를 두면 재임베딩 뒤 옛 값이 남는다
        extra = [corpus.hits[i] for i in keyword if corpus.hits[i].source_ref not in by_ref]
        if extra:
            sim = await self._similarities(vector, source, [h.source_ref for h in extra])
            for h in extra:
                if h.source_ref in sim:  # 그사이 지워진 조각은 뺀다
                    by_ref[h.source_ref] = sim[h.source_ref]
        fused = fuse_rrf(
            [h.source_ref for h in dense],
            [corpus.hits[i].source_ref for i in keyword if corpus.hits[i].source_ref in by_ref],
        )
        # 하한은 자르기 전에 — 낱말만 겹치는 낮은 유사도 조각이 상위 k를 차지해 걸러진 뒤 빈손이 되지 않게
        return [by_ref[ref] for ref in fused if by_ref[ref].score >= min_score][:k]

    async def _similarities(
        self, vector: list[float], source: str, refs: list[str]
    ) -> dict[str, HubKnowledgeHitDto]:
        """낱말로만 찾은 조각을 DB의 지금 행으로 다시 읽는다 — 점수와 제목·본문을 같은 행에서(캐시는 순위용일 뿐)."""
        distance = HubKnowledgeOrm.embedding.cosine_distance(vector)
        rows = await self._session.execute(
            select(
                HubKnowledgeOrm.source_ref, HubKnowledgeOrm.title, HubKnowledgeOrm.content, distance
            ).where(
                HubKnowledgeOrm.source == source,
                HubKnowledgeOrm.source_ref.in_(refs),
                HubKnowledgeOrm.embedding.is_not(None),
            )
        )
        return {
            ref: HubKnowledgeHitDto(
                source_ref=ref, title=title, content=content, score=1.0 - float(d)
            )
            for ref, title, content, d in rows.all()
        }

    async def _keyword_corpus(self, source: str) -> _KeywordCorpus:
        row_hash = func.md5(
            HubKnowledgeOrm.source_ref + HubKnowledgeOrm.title + HubKnowledgeOrm.content
        )
        where = (HubKnowledgeOrm.source == source, HubKnowledgeOrm.embedding.is_not(None))
        count, digest = (
            await self._session.execute(
                select(
                    func.count(),
                    func.md5(
                        func.string_agg(
                            row_hash, aggregate_order_by(literal(","), HubKnowledgeOrm.source_ref)
                        )
                    ),
                ).where(*where)
            )
        ).one()
        signature = (int(count), digest)
        cached = _corpora.get(source)
        if cached and cached.signature == signature:
            return cached
        rows = (
            await self._session.execute(
                select(HubKnowledgeOrm.source_ref, HubKnowledgeOrm.title, HubKnowledgeOrm.content)
                .where(*where)
                .order_by(HubKnowledgeOrm.source_ref)
            )
        ).all()
        hits = [
            HubKnowledgeHitDto(source_ref=r.source_ref, title=r.title, content=r.content, score=0.0)
            for r in rows
        ]
        texts = [f"{h.title} {h.content}" for h in hits]
        # 색인 만들기(324조각 약 40ms)는 조각이 늘어도 이벤트 루프를 막지 않게 스레드에서.
        index = await asyncio.to_thread(lambda: Bm25Index([tokenize(t) for t in texts]))
        corpus = _KeywordCorpus(signature, hits, index)
        _corpora[source] = corpus
        return corpus
