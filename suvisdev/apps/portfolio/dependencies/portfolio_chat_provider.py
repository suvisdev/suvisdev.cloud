"""홈 포트폴리오 채팅 DI — 임베딩·지식 저장소는 hub_rag_provider 것을 그대로 쓴다."""

from __future__ import annotations

import os

from fastapi import Depends

from ontology.adapter.outbound.llm.exaone_llm_adapter import ExaoneLlmAdapter
from ontology.adapter.outbound.llm.fallback_hub_llm_adapter import FallbackHubLlmAdapter
from ontology.adapter.outbound.llm.gemini_llm_adapter import GeminiLlmAdapter
from ontology.adapter.outbound.llm.retry_hub_llm_adapter import RetryHubLlmAdapter
from ontology.app.ports.output.hub_knowledge_port import HubKnowledgePort
from ontology.app.ports.output.hub_llm_port import HubLlmPort
from ontology.app.ports.output.knowledge_embedding_port import EmbeddingPort
from ontology.dependencies.hub_rag_provider import (
    get_hub_embedding_port,
    get_hub_knowledge_repository,
)
from portfolio.app.ports.input.portfolio_chat_use_case import PortfolioChatUseCase
from portfolio.app.use_cases.portfolio_chat_interactor import PortfolioChatInteractor


def get_portfolio_llm_port() -> HubLlmPort:
    """`PORTFOLIO_LLM_BACKEND` — exaone(기본): EXAONE 7.8B 먼저, 실패하면 Gemini / gemini: Gemini만.

    Gemini는 일시 오류(429·502·503·504)면 한 번 더 부른다(2026-10-06, 'high demand' 503 실측).
    exaone 모드의 올라마 주소는 `PORTFOLIO_LLM_OLLAMA_URL`(없으면 OLLAMA_BASE_URL). 운영(2026-10-06):
    노트북 `.env` = exaone + `http://host.docker.internal:11434`(노트북 GPU 직접), 집컴 `.env` = gemini —
    집컴(8.9GB)엔 7.8B를 올리지 않는다.
    매 호출 환경변수를 읽는다(테스트에서 patch.dict 가능해야 하므로 — hub_rag_provider와 동일).
    """
    gemini = RetryHubLlmAdapter(GeminiLlmAdapter())
    if os.getenv("PORTFOLIO_LLM_BACKEND", "exaone").strip().lower() == "gemini":
        return gemini
    ollama_url = os.getenv("PORTFOLIO_LLM_OLLAMA_URL", "").strip() or None
    return FallbackHubLlmAdapter(primary=ExaoneLlmAdapter(base_url=ollama_url), fallback=gemini)


# 판단은 보통 0.2~0.7초(12-06 운영 실측). 올라마가 응답 없이 멈춘 장애에서 판단이 답변 호출의 40초 앞에
# 또 40초를 붙이지 않게 짧게 둔다 — 넘기면 판단 없이 답변 호출로 간다(최악 +8초).
_SCOPE_TIMEOUT_S = 8.0


def get_portfolio_scope_llm_port() -> HubLlmPort | None:
    """범위 판단용 — exaone 모드의 로컬 7.8B만, 폴백 없음(Gemini 한도를 판단이 쓰지 않게). gemini 모드는 None."""
    if os.getenv("PORTFOLIO_LLM_BACKEND", "exaone").strip().lower() == "gemini":
        return None
    ollama_url = os.getenv("PORTFOLIO_LLM_OLLAMA_URL", "").strip() or None
    return ExaoneLlmAdapter(base_url=ollama_url, timeout_s=_SCOPE_TIMEOUT_S)


def get_portfolio_chat_use_case(
    repository: HubKnowledgePort = Depends(get_hub_knowledge_repository),
    embedding: EmbeddingPort = Depends(get_hub_embedding_port),
    llm: HubLlmPort = Depends(get_portfolio_llm_port),
    scope_llm: HubLlmPort | None = Depends(get_portfolio_scope_llm_port),
) -> PortfolioChatUseCase:
    return PortfolioChatInteractor(
        repository=repository, embedding=embedding, llm=llm, scope_llm=scope_llm
    )
