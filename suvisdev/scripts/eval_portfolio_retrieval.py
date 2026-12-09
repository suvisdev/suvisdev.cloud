"""홈 AI 채팅 검색 평가 — 질문 → 정답 문서, Hit@6·MRR@6(2026-12-08).

평가셋은 `apps/portfolio/_docs/retrieval_eval.jsonl`. 정답은 문서 단위(`source_ref`의 `portfolio:` 뒤, `#` 앞)이고
여러 개면 하나만 나와도 맞음. 운영 검색(`PortfolioChatInteractor`)과 같은 조건: 같은 임베딩·같은 하이브리드 검색, 상위 6조각.
멀티턴 문항은 `history`(앞선 사용자 질문들)를 받아 운영과 같은 검색어 다시 쓰기(`rewrite_query`, 로컬 7.8B)로 검색한다.
프로필 고정(상위 2조각을 항상 근거에 넣음)은 빼고 검색 순위만 본다 — `kind=기본`의 프로필 문항은 고정 덕에 실제 답에는 들어간다.

Usage (suvisdev 폴더에서, 노트북 운영 DB·올라마를 읽기만 함):
  # .env의 올라마 주소(host.docker.internal)는 --network host에서 안 풀린다 — 임베딩·다시 쓰기 둘 다 localhost로.
  # 다시 쓰기 모델에 못 닿으면 멀티턴이 예전 지시어 규칙으로 평가된다(운영과 다른 경로).
  docker run --rm --network host --env-file .env -e OLLAMA_EMBED_URL=http://localhost:11434 \\
    -e PORTFOLIO_LLM_OLLAMA_URL=http://localhost:11434 \\
    -v "$PWD":/suvisdev -w /suvisdev suvisdev-app:latest \\
    sh -c 'PYTHONPATH=/suvisdev:/suvisdev/apps python scripts/eval_portfolio_retrieval.py'
"""

from __future__ import annotations

import asyncio
import json
import logging
from collections import defaultdict
from pathlib import Path

from core.matrix.grid_oracle_database_manager import get_session_factory
from ontology.adapter.outbound.repositories.hub_knowledge_repository import HubKnowledgeRepository
from ontology.dependencies.hub_rag_provider import get_hub_embedding_port
from portfolio.app.dtos.portfolio_chat_dto import PortfolioChatTurn
from portfolio.app.use_cases.portfolio_chat_interactor import (
    MIN_HIT_SCORE,
    SOURCE,
    TOP_K,
    rewrite_query,
)
from portfolio.app.use_cases.portfolio_chat_interactor import logger as interactor_logger
from portfolio.dependencies.portfolio_chat_provider import get_portfolio_scope_llm_port

_SET = Path(__file__).resolve().parents[1] / "apps" / "portfolio" / "_docs" / "retrieval_eval.jsonl"


class _CountWarnings(logging.Handler):
    def __init__(self) -> None:
        super().__init__(logging.WARNING)
        self.count = 0

    def emit(self, record: logging.LogRecord) -> None:
        self.count += 1


def _doc(source_ref: str) -> str:
    return source_ref.removeprefix("portfolio:").split("#")[0]


async def main() -> None:
    cases = [json.loads(line) for line in _SET.read_text().splitlines() if line.strip()]
    embedding = get_hub_embedding_port()
    # 운영과 같은 다시 쓰기 모델(로컬 7.8B). PORTFOLIO_LLM_BACKEND=gemini면 None → 표식 방식(예전 결과)
    llm = get_portfolio_scope_llm_port()
    if any(c.get("history") for c in cases):
        # 다시 쓰기 실패는 운영처럼 조용히 예전 표식 방식으로 넘어간다 — 평가는 그 경로를 재지 않게 먼저 확인하고 멈춘다
        if llm is None:
            raise SystemExit(
                "다시 쓰기 모델 없음(PORTFOLIO_LLM_BACKEND) — 멀티턴을 운영과 같은 경로로 잴 수 없다"
            )
        try:
            await llm.generate("확인", system="한 단어로 답한다.")
        except Exception as e:  # noqa: BLE001 — 어떤 실패든 멈춘다
            raise SystemExit(
                f"다시 쓰기 모델에 못 닿음({e}) — 올라마 주소(.env가 덮어쓰는지)를 확인"
            ) from e
    # 문항 도중의 다시 쓰기 실패도 예전 방식으로 조용히 넘어간다 — 경고 로그를 세어 섞인 결과는 내지 않는다
    failures = _CountWarnings()
    interactor_logger.addHandler(failures)
    by_kind: dict[str, list[tuple[bool, float]]] = defaultdict(list)
    async with get_session_factory()() as db:
        repo = HubKnowledgeRepository(session=db)
        for c in cases:
            history = [PortfolioChatTurn(role="user", content=h) for h in c.get("history", [])]
            query = await rewrite_query(llm, c["q"], history)
            hits = await repo.hybrid_search(
                await embedding.embed(query), query, k=TOP_K, source=SOURCE, min_score=MIN_HIT_SCORE
            )
            docs = [_doc(h.source_ref) for h in hits]
            rank = next((i for i, d in enumerate(docs, 1) if d in c["relevant"]), None)
            by_kind[c["kind"]].append((rank is not None, 1 / rank if rank else 0.0))
            shown = ", ".join(dict.fromkeys(docs))  # 같은 문서 조각은 한 번만
            print(
                f"{'O' if rank else 'X'} {rank or '-'} [{c['kind']}] {' → '.join([*c.get('history', []), c['q']])}{'' if query == c['q'] else f' ⇒ 검색어 {query!r}'}\n     정답 {c['relevant'][0]}… | 상위: {shown}"
            )
    if failures.count:
        raise SystemExit(f"다시 쓰기 실패 {failures.count}건 — 예전 방식이 섞인 결과라 내지 않는다")
    print()
    allr = [r for rs in by_kind.values() for r in rs]
    for kind, rs in [*by_kind.items(), ("전체", allr)]:
        hit = sum(h for h, _ in rs) / len(rs)
        mrr = sum(m for _, m in rs) / len(rs)
        print(f"{kind:4} {len(rs):2}문항  Hit@{TOP_K} {hit:.3f}  MRR@{TOP_K} {mrr:.3f}")


if __name__ == "__main__":
    asyncio.run(main())
