from __future__ import annotations

from fastapi import Depends

from ontology.adapter.outbound.llm.exaone_small_llm_adapter import ExaoneSmallLlmAdapter
from ontology.adapter.outbound.llm.fallback_hub_llm_adapter import FallbackHubLlmAdapter
from ontology.adapter.outbound.llm.gemini_llm_adapter import GeminiLlmAdapter
from ontology.adapter.outbound.llm.llm_intent_classifier import LlmIntentClassifier
from ontology.app.ports.input.mycroft_use_case import MycroftUseCase
from ontology.app.ports.output.hub_llm_port import HubLlmPort
from ontology.app.ports.output.intent_classifier_port import IntentClassifierPort
from ontology.app.use_cases.Mycroft_interactor import MycroftInteractor


def get_exaone_small_llm_port() -> HubLlmPort:
    return ExaoneSmallLlmAdapter()


def get_gemini_llm_port() -> HubLlmPort:
    return GeminiLlmAdapter()


def get_intent_classifier(
    local: HubLlmPort = Depends(get_exaone_small_llm_port),
    gemini: HubLlmPort = Depends(get_gemini_llm_port),
) -> IntentClassifierPort:
    # EXAONE(Ollama)은 로컬 GPU 전용 — 없는 환경에선 분류가 전부 기본값으로 새던
    # 잠복 결함(2026-08-28 실측). Gemini 폴백을 태워 양쪽 환경에서 분류가 산다.
    return LlmIntentClassifier(llm=FallbackHubLlmAdapter(primary=local, fallback=gemini))


def get_semantic_mycroft_use_case(
    llm: HubLlmPort = Depends(get_gemini_llm_port),
) -> MycroftUseCase:
    return MycroftInteractor(llm=llm)
