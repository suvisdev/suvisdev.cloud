"""llama.cpp `llama-server --reranking`의 /v1/rerank 어댑터(2026-12-09).

모델은 BAAI/bge-reranker-v2-m3를 GGUF Q8로 바꾼 것(노트북 GPU 약 0.7GB, 30편 채점 약 0.46초).
서비스 설치·모델 변환은 `k8s/reranker/README.md`, 고른 근거는 `apps/mova/_docs/MOVA_RETRIEVAL_RUNLOG.md` 12-09.
"""

from __future__ import annotations

import httpx

from ontology.app.ports.output.hub_rag_errors import HubRagError
from ontology.app.ports.output.rerank_port import RerankPort


class LlamaRerankAdapter(RerankPort):
    def __init__(
        self,
        *,
        base_url: str,
        api_key: str = "",
        timeout: float = 5.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._url = f"{base_url.rstrip('/')}/v1/rerank"
        self._headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
        self._timeout = timeout
        self._transport = transport

    async def scores(self, query: str, documents: list[str]) -> list[float]:
        try:
            async with httpx.AsyncClient(
                timeout=self._timeout, transport=self._transport
            ) as client:
                r = await client.post(
                    self._url,
                    json={"query": query, "documents": documents},
                    headers=self._headers,
                )
        except httpx.TimeoutException as e:
            raise HubRagError("리랭커 응답 타임아웃", status_code=504) from e
        except httpx.TransportError as e:
            raise HubRagError(f"리랭커 서버에 연결할 수 없습니다: {e!s}", status_code=503) from e
        if r.status_code != 200:
            raise HubRagError(f"리랭커 호출 실패 (HTTP {r.status_code}): {r.text[:200]}")
        out = [0.0] * len(documents)
        seen = set()
        for item in r.json().get("results", []):
            index = item.get("index")
            if isinstance(index, int) and 0 <= index < len(documents):
                out[index] = float(item["relevance_score"])
                seen.add(index)
        if len(seen) != len(documents):
            raise HubRagError(f"리랭커가 문서 {len(documents)}개 중 {len(seen)}개만 채점했습니다.")
        return out
