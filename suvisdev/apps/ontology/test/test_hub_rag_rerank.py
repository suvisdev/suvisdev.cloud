"""영화 검색 리랭커(12-09) — 다시 채점한 순서로 k개, 리랭커가 죽으면 벡터 순서 그대로."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path
from unittest.mock import AsyncMock

import httpx

ROOT = Path(__file__).resolve().parents[3]
APPS = ROOT / "apps"
if str(APPS) not in sys.path:
    sys.path.insert(0, str(APPS))

from ontology.adapter.outbound.llm.llama_rerank_adapter import LlamaRerankAdapter  # noqa: E402
from ontology.app.dtos.hub_knowledge_dto import HubKnowledgeHitDto  # noqa: E402
from ontology.app.ports.output.hub_rag_errors import HubRagError  # noqa: E402
from ontology.app.use_cases.hub_rag_interactor import HubRagInteractor  # noqa: E402


def _hits(*titles: str) -> list[HubKnowledgeHitDto]:
    return [
        HubKnowledgeHitDto(source_ref=str(i), title=t, content=f"{t} 줄거리", score=0.6 - i * 0.01)
        for i, t in enumerate(titles)
    ]


def _interactor(hits, reranker):
    repo = AsyncMock()
    repo.search.return_value = hits
    embedding = AsyncMock()
    embedding.embed.return_value = [0.1] * 1024
    return HubRagInteractor(repository=repo, embedding=embedding, reranker=reranker), repo


class RerankSearchTests(unittest.IsolatedAsyncioTestCase):
    async def test_reranked_order_cut_to_k(self) -> None:
        reranker = AsyncMock()
        reranker.scores.return_value = [0.1, 0.9, 0.5]
        interactor, repo = _interactor(_hits("인셉션", "트루먼 쇼", "토탈 리콜"), reranker)

        result = await interactor.search_movies("인생이 몰래카메라인 영화", k=2)

        self.assertEqual([h.title for h in result], ["트루먼 쇼", "토탈 리콜"])
        self.assertGreater(repo.search.await_args.kwargs["k"], 2)  # 넓게 뽑아 다시 채점
        query, docs = reranker.scores.await_args.args
        self.assertEqual(query, "인생이 몰래카메라인 영화")
        self.assertEqual(docs[1], "트루먼 쇼\n트루먼 쇼 줄거리")  # 색인 때와 같은 "제목\n문서"

    async def test_reranker_failure_keeps_vector_order(self) -> None:
        reranker = AsyncMock()
        reranker.scores.side_effect = HubRagError("down", status_code=503)
        interactor, _ = _interactor(_hits("인셉션", "트루먼 쇼", "토탈 리콜"), reranker)

        result = await interactor.search_movies("꿈 영화", k=2)

        self.assertEqual([h.title for h in result], ["인셉션", "트루먼 쇼"])

    async def test_without_reranker_asks_only_k(self) -> None:
        interactor, repo = _interactor(_hits("인셉션"), None)

        await interactor.search_movies("꿈 영화", k=8)

        self.assertEqual(repo.search.await_args.kwargs["k"], 8)


class LlamaRerankAdapterTests(unittest.IsolatedAsyncioTestCase):
    def _adapter(self, handler) -> LlamaRerankAdapter:
        return LlamaRerankAdapter(
            base_url="http://rr:8220/", api_key="k", transport=httpx.MockTransport(handler)
        )

    async def test_scores_follow_document_order(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            self.assertEqual(request.url.path, "/v1/rerank")
            self.assertEqual(request.headers["authorization"], "Bearer k")
            self.assertEqual(json.loads(request.content)["documents"], ["a", "b"])
            # 서버는 점수 순으로 돌려준다 — index로 원래 자리에 놓아야 한다
            return httpx.Response(
                200,
                json={
                    "results": [
                        {"index": 1, "relevance_score": 2.0},
                        {"index": 0, "relevance_score": -1.0},
                    ]
                },
            )

        self.assertEqual(await self._adapter(handler).scores("q", ["a", "b"]), [-1.0, 2.0])

    async def test_missing_scores_is_an_error(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, json={"results": [{"index": 0, "relevance_score": 1.0}]})

        with self.assertRaises(HubRagError):
            await self._adapter(handler).scores("q", ["a", "b"])

    async def test_http_error_is_an_error(self) -> None:
        with self.assertRaises(HubRagError):
            await self._adapter(lambda r: httpx.Response(401, text="unauthorized")).scores(
                "q", ["a"]
            )


if __name__ == "__main__":
    unittest.main()
