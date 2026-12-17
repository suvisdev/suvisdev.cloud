"""EXAONE-3.5-7.8B(Ollama) 어댑터 — 홈 포트폴리오 채팅의 답변 LLM(HubLlmPort 구현체).

2026-09-27 사용자 결정: 홈 AI 채팅의 오케스트레이터는 로컬 EXAONE 7.8B. 문서 근거를
프롬프트에 넣어 답하므로 컨텍스트를 8192로 명시한다(ollama 기본 4096이면 근거가 잘린다).
노트북 RTX 4060 실측(09-27): num_ctx 8192에서 5.7GB, lora-server(2.4GB)와 동시 상주 가능,
콜드 로드 5s·근거 2,240토큰 응답 7s. keep_alive는 운영과 같이 상주(-1m) — 7.8B는 mova·news와 한 벌로 같이 쓴다(ADR-0044).
OrchestratorError는 HubRagError로 감싼다 — FallbackHubLlmAdapter(→Gemini)가 그것만 잡는다.
"""

from __future__ import annotations

import asyncio
import os

from core.lol.ollama_client import OllamaClient, OllamaClientError
from ontology.app.ports.output.hub_llm_port import HubLlmPort
from ontology.app.ports.output.hub_rag_errors import HubRagError

_DEFAULT_MODEL = os.getenv("PORTFOLIO_LLM_MODEL", "exaone3.5:7.8b")
# 기본값도 상주(-1m) — 운영 밖(평가 스크립트 등)에서 짧은 값을 보내면 공용 7.8B 상주 시간을 덮어써 내려 버린다(2026-12-17:
# 평가 뒤 2분에 내려가 다음 운영 요청이 다시 올리며 50초·Ollama 메모리 상한 3,128회).
_DEFAULT_KEEP_ALIVE = os.getenv("PORTFOLIO_LLM_KEEP_ALIVE", "-1m")
# 7.8B가 막히면 Gemini로 넘어가야 하므로 OllamaClient 기본(120초)보다 짧게 둔다(2026-10-06).
_DEFAULT_TIMEOUT_S = float(os.getenv("PORTFOLIO_LLM_TIMEOUT_S", "40"))
_NUM_CTX = 8192


class ExaoneLlmAdapter(HubLlmPort):
    def __init__(
        self,
        *,
        model: str = _DEFAULT_MODEL,
        keep_alive: str = _DEFAULT_KEEP_ALIVE,
        num_ctx: int = _NUM_CTX,
        base_url: str | None = None,
        timeout_s: float = _DEFAULT_TIMEOUT_S,
    ) -> None:
        # base_url: 기본은 OLLAMA_BASE_URL(중계기). 노트북은 PORTFOLIO_LLM_OLLAMA_URL로 노트북 올라마를 직접
        # 가리킨다 — 중계기를 거치면 노트북 올라마가 죽었을 때 집컴 CPU(8.9GB)에 7.8B를 올리게 된다(2026-10-06).
        if base_url:
            self._orchestrator = OllamaClient(
                model=model, keep_alive=keep_alive, base_url=base_url, timeout=timeout_s
            )
        else:
            self._orchestrator = OllamaClient(model=model, keep_alive=keep_alive, timeout=timeout_s)
        self._num_ctx = num_ctx

    async def generate(self, prompt: str, *, system: str | None = None) -> str:
        try:
            return await asyncio.to_thread(
                self._orchestrator.generate,
                prompt,
                system=system,
                temperature=0,
                num_ctx=self._num_ctx,
            )
        except OllamaClientError as e:
            raise HubRagError(e.detail, status_code=e.status_code) from e
