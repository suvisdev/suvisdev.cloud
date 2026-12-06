"""2026-09-11 리뷰 H4 — 무인증이던 GPU·LLM 엔드포인트 가드 회귀 고정.

sentiment/analyze·semantic/ask는 admin 전용. 무토큰 요청은 전부 401이어야 한다(비전 라우터는 12-06 보관 저장소로).
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock

ROOT = Path(__file__).resolve().parents[3]
APPS = ROOT / "apps"
if str(APPS) not in sys.path:
    sys.path.insert(0, str(APPS))

from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from ontology.adapter.inbound.api.v1.semantic_router import semantic_router  # noqa: E402
from ontology.adapter.inbound.api.v1.sentiment_analysis_router import (  # noqa: E402
    sentiment_analysis_router,
)
from ontology.dependencies.echo_sentiment_provider import (  # noqa: E402
    get_sentiment_analysis_use_case,
)
from ontology.dependencies.semantic_router_provider import (  # noqa: E402
    get_semantic_router_use_case,
)


def _make_app() -> FastAPI:
    app = FastAPI()
    for r in (
        sentiment_analysis_router,
        semantic_router,
    ):
        app.include_router(r)
    for dep in (
        get_sentiment_analysis_use_case,
        get_semantic_router_use_case,
    ):
        app.dependency_overrides[dep] = lambda: MagicMock()
    return app


class RouterAuthGuardTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(_make_app())

    def test_sentiment_and_semantic_reject_anonymous(self) -> None:
        self.assertEqual(
            self.client.post("/sentiment/analyze", json={"text": "좋아요"}).status_code, 401
        )
        self.assertEqual(
            self.client.post("/semantic/ask", json={"question": "안녕"}).status_code, 401
        )


if __name__ == "__main__":
    unittest.main()
