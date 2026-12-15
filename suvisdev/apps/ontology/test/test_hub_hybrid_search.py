"""허브 하이브리드 검색의 순수 부분 — 두 글자 BM25와 RRF 합치기(2026-12-08)."""

from ontology.adapter.outbound.repositories.hub_knowledge_repository import fuse_rrf
from ontology.adapter.outbound.repositories.keyword_index import Bm25Index, tokenize


def test_tokenize_shares_bigrams_across_particles() -> None:
    assert {"쿠모", "모니", "니지"} <= set(tokenize("쿠모니지는 뭐야")) & set(
        tokenize("쿠모니지의 규칙")
    )
    assert tokenize("FastAPI 3개") == ["fastapi", "3", "개"]


def test_bm25_ranks_rare_word_match_first() -> None:
    docs = [
        tokenize("프로젝트 소개 프로젝트 구조"),
        tokenize("쿠모니지 프로젝트에서 어려웠던 점"),
        tokenize("영화 추천 프로젝트"),
    ]
    scores = Bm25Index(docs).scores(tokenize("쿠모니지 어려웠던 점은?"))
    assert scores.index(max(scores)) == 1
    assert Bm25Index(docs).scores(tokenize("날씨")) == [0.0, 0.0, 0.0]


def test_rrf_prefers_items_ranked_by_both() -> None:
    dense = ["a", "b", "c"]
    keyword = ["c", "d", "a"]
    fused = fuse_rrf(dense, keyword)
    assert fused[:2] == ["a", "c"]
    assert set(fused) == {"a", "b", "c", "d"}


def test_score_floor_applies_before_top_k_cut() -> None:
    """낱말만 겹치는 낮은 유사도 조각이 상위 k를 차지해도, 하한을 넘는 벡터 결과가 밀려나지 않는다.
    낱말로만 찾은 조각의 유사도는 캐시가 아니라 DB(_similarities)의 지금 임베딩으로 잰다."""
    import asyncio
    from unittest.mock import AsyncMock

    from ontology.adapter.outbound.repositories.hub_knowledge_repository import (
        HubKnowledgeRepository,
        _KeywordCorpus,
    )
    from ontology.app.dtos.hub_knowledge_dto import HubKnowledgeHitDto

    def hit(ref: str, score: float, text: str = "무관") -> HubKnowledgeHitDto:
        return HubKnowledgeHitDto(source_ref=ref, title=ref, content=text, score=score)

    noise = [hit(f"n{i}", 0.0, "쿠모니지") for i in range(3)]
    good = hit("good", 0.5)
    docs = [*noise, good]
    index = Bm25Index([tokenize(f"{h.title} {h.content}") for h in docs])
    repo = HubKnowledgeRepository(session=AsyncMock())
    repo.search = AsyncMock(return_value=[noise[0], good])  # type: ignore[method-assign]  # n0은 두 목록 모두 → RRF 1위
    repo._keyword_corpus = AsyncMock(return_value=_KeywordCorpus((4, "sig"), docs, index))  # type: ignore[method-assign]
    repo._similarities = AsyncMock(return_value={"n1": hit("n1", 0.05, "새 본문")})  # type: ignore[method-assign]  # n2는 그사이 지워짐

    floored = asyncio.run(repo.hybrid_search([1.0], "쿠모니지", k=1, source="s", min_score=0.15))
    assert [h.source_ref for h in floored] == ["good"]
    plain = asyncio.run(repo.hybrid_search([1.0], "쿠모니지", k=9, source="s"))
    assert [h.source_ref for h in plain][0] == "n0"
    n1 = next(h for h in plain if h.source_ref == "n1")
    assert (n1.score, n1.content) == (0.05, "새 본문")  # 캐시의 옛 본문("쿠모니지")이 아니라 DB 행
    assert "n2" not in {h.source_ref for h in plain}
