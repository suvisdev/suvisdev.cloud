"""mova_movie_dataset.jsonl → ontology Hub(hub_knowledge) RAG 색인 1회 백필.

`source_ref`(= `movie.id`) 기준 upsert라 여러 번 실행해도 안전하다(멱등). 이후
신규/갱신 영화는 mova/app/use_cases/import_interactor.py의 TMDB/KOFIC 임포트 훅이
자동으로 반영한다.

JSONL은 slug만 갖고 있으므로 DB에서 slug→movie.id를 조회해 색인한다 —
`source_ref`에 slug를 넣으면 채팅이 이 값을 movie_id로 int() 파싱하는 단계
(chat_reply.enrich_from_db)에서 조용히 실패해 추천이 전부 드롭된다.
카탈로그에 없는 slug는 건너뛴다(그 영화를 색인해도 추천에 못 실린다).

Usage (suvisdev 폴더에서):
  python scripts/backfill_hub_movies_rag.py
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

_BACKEND = Path(__file__).resolve().parents[1]
_APPS = _BACKEND / "apps"
for p in (_BACKEND, _APPS):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

_DATASET = _APPS / "mova" / "_docs" / "mova_movie_dataset.jsonl"


def _content(row: dict) -> str:
    from mova.domain.services.movie_rag_document import movie_rag_content

    return movie_rag_content(
        synopsis=row.get("overview"),
        genres=row.get("genres") or [],
        cast=[c["actor_name"] for c in row.get("cast") or [] if c.get("actor_name")],
        release_year=row.get("release_year"),
    )


async def main() -> None:
    from core.matrix.grid_oracle_database_manager import (
        create_tables,
        dispose_engine,
        get_mova_session_factory,
        reload_env,
    )
    from mova.adapter.outbound.pg.movies_pg_repository import MoviesPgRepository
    from ontology.adapter.outbound.llm.ollama_embedding_adapter import OllamaEmbeddingAdapter
    from ontology.adapter.outbound.repositories.hub_knowledge_repository import (
        HubKnowledgeRepository,
    )
    from ontology.app.dtos.hub_knowledge_dto import HubKnowledgeUpsertCommand
    from ontology.app.use_cases.hub_rag_interactor import HubRagInteractor

    reload_env()
    await create_tables()  # hub_knowledge 테이블 없으면 생성

    factory = get_mova_session_factory()
    embedding = OllamaEmbeddingAdapter()

    rows = [
        json.loads(line)
        for line in _DATASET.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    print(f"[backfill] {len(rows)}편 로드: {_DATASET}")

    ingested = 0
    skipped = 0
    failed = 0
    async with factory() as session:
        hub_rag = HubRagInteractor(
            repository=HubKnowledgeRepository(session=session), embedding=embedding
        )
        movies_repo = MoviesPgRepository(session)
        ids_by_slug = {slug: movie_id for movie_id, slug in await movies_repo.list_all_slugs()}

        for row in rows:
            slug = str(row.get("slug") or "")
            title = str(row.get("title") or "")
            if not slug or not title:
                skipped += 1
                continue
            movie_id = ids_by_slug.get(slug)
            if movie_id is None:
                print(f"[backfill] 카탈로그에 없는 slug, 스킵: {slug}")
                skipped += 1
                continue
            ok = await hub_rag.ingest_movie(
                HubKnowledgeUpsertCommand(
                    source="mova_movie",
                    source_ref=str(movie_id),
                    title=title,
                    content=_content(row),
                )
            )
            if not ok:  # 임베딩 실패 — 성공으로 세지 않는다
                failed += 1
                print(f"[backfill] 임베딩 실패: {slug}")
                continue
            ingested += 1
            print(f"[backfill] {ingested}/{len(rows)} {slug} -> movie_id={movie_id}")
        await session.commit()

    print(f"[backfill] 완료: 성공 {ingested}편 / 실패 {failed}편 / 스킵 {skipped}편")
    await dispose_engine()
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())
