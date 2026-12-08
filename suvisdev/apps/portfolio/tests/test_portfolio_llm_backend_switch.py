"""PORTFOLIO_LLM_BACKEND 스위치 — 기본은 EXAONE 7.8B→Gemini(재시도), gemini면 Gemini(재시도)만."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
APPS = ROOT / "apps"
if str(APPS) not in sys.path:
    sys.path.insert(0, str(APPS))

from ontology.adapter.outbound.llm.exaone_llm_adapter import ExaoneLlmAdapter  # noqa: E402
from ontology.adapter.outbound.llm.fallback_hub_llm_adapter import (  # noqa: E402
    FallbackHubLlmAdapter,
)
from ontology.adapter.outbound.llm.retry_hub_llm_adapter import RetryHubLlmAdapter  # noqa: E402
from portfolio.dependencies.portfolio_chat_provider import (  # noqa: E402
    get_portfolio_llm_port,
    get_portfolio_scope_llm_port,
)


class PortfolioLlmBackendSwitchTests(unittest.TestCase):
    def test_unset_defaults_to_exaone_with_gemini_fallback(self) -> None:
        with patch.dict("os.environ", {}, clear=False):
            import os

            os.environ.pop("PORTFOLIO_LLM_BACKEND", None)
            self.assertIsInstance(get_portfolio_llm_port(), FallbackHubLlmAdapter)

    def test_gemini_selects_gemini_only(self) -> None:
        with patch.dict(
            "os.environ", {"PORTFOLIO_LLM_BACKEND": "gemini", "PORTFOLIO_LLM_OLLAMA_URL": ""}
        ):
            self.assertIsInstance(get_portfolio_llm_port(), RetryHubLlmAdapter)

    def test_gemini_is_case_and_space_insensitive(self) -> None:
        with patch.dict(
            "os.environ", {"PORTFOLIO_LLM_BACKEND": "  GEMINI ", "PORTFOLIO_LLM_OLLAMA_URL": ""}
        ):
            self.assertIsInstance(get_portfolio_llm_port(), RetryHubLlmAdapter)

    def test_unknown_value_falls_back_to_default(self) -> None:
        with patch.dict("os.environ", {"PORTFOLIO_LLM_BACKEND": "claude"}):
            self.assertIsInstance(get_portfolio_llm_port(), FallbackHubLlmAdapter)

    def test_scope_llm_is_local_only_without_gemini(self) -> None:
        """범위 판단은 로컬 7.8B만(폴백 없음) — Gemini 한도를 판단이 쓰지 않게, gemini 모드면 판단 생략."""
        with patch.dict("os.environ", {"PORTFOLIO_LLM_BACKEND": "exaone"}):
            scope = get_portfolio_scope_llm_port()
            self.assertIsInstance(scope, ExaoneLlmAdapter)
            assert isinstance(scope, ExaoneLlmAdapter)
            self.assertLessEqual(scope._orchestrator._timeout, 10)  # 답변 호출(40초)보다 짧게
        with patch.dict("os.environ", {"PORTFOLIO_LLM_BACKEND": "gemini"}):
            self.assertIsNone(get_portfolio_scope_llm_port())


if __name__ == "__main__":
    unittest.main()
