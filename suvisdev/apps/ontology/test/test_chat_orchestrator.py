"""허브 채팅 오케스트레이터 뼈대 — 앱 지식 없이 순서만 지키는지(2026-12-11)."""

from __future__ import annotations

import asyncio
import unittest
from dataclasses import dataclass
from unittest.mock import AsyncMock

from ontology.app.agent import chat_orchestrator as mod
from ontology.app.agent.chat_orchestrator import ChatOrchestrator, ChatProfile
from ontology.app.ports.output.chat_understanding_port import ChatUnderstandingError


@dataclass(frozen=True)
class _Read:
    topic: str


class _UpperProfile(ChatProfile[_Read, str]):
    shadow_fields = ("topic",)

    async def verify(
        self, understanding: _Read, message: str, history: list[dict[str, str]], *, trace_id: str
    ) -> str:
        return understanding.topic.upper()


class ChatOrchestratorTests(unittest.IsolatedAsyncioTestCase):
    async def test_plan_returns_what_the_profile_verified(self) -> None:
        port = AsyncMock()
        port.understand.return_value = _Read("resume")

        plan = await ChatOrchestrator(port, _UpperProfile()).plan("이력", [], trace_id="t")

        self.assertEqual(plan, "RESUME")

    async def test_understanding_failure_returns_none_for_app_fallback(self) -> None:
        port = AsyncMock()
        port.understand.side_effect = ChatUnderstandingError("ollama down")

        self.assertIsNone(await ChatOrchestrator(port, _UpperProfile()).plan("?", [], trace_id="t"))

    async def test_shadow_compares_only_the_profiles_fields(self) -> None:
        port, shadow = AsyncMock(), AsyncMock()
        port.understand.return_value = _Read("resume")
        shadow.understand.return_value = _Read("project")
        records: list[dict] = []

        orch = ChatOrchestrator(port, _UpperProfile(), shadow=shadow, on_shadow=records.append)
        await orch.plan("이력", [], trace_id="t")
        await asyncio.gather(*list(mod._shadow_tasks))

        self.assertEqual(records[0]["diff"], ["topic"])
