"""PortfolioChatInteractor 정책 — 근거 없으면 LLM 미호출·고정 답, 잡음 컷, 프롬프트 구성, 히스토리 상한."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import ANY, AsyncMock

ROOT = Path(__file__).resolve().parents[3]
APPS = ROOT / "apps"
if str(APPS) not in sys.path:
    sys.path.insert(0, str(APPS))

from ontology.app.dtos.hub_knowledge_dto import HubKnowledgeHitDto  # noqa: E402
from ontology.app.ports.output.hub_llm_port import HubLlmPort  # noqa: E402
from portfolio.app.dtos.portfolio_chat_dto import (  # noqa: E402
    PortfolioChatCommand,
    PortfolioChatTurn,
)
from portfolio.app.use_cases.portfolio_chat_interactor import (  # noqa: E402
    NO_CONTEXT_REPLY,
    OUT_OF_SCOPE_REPLY,
    REWRITE_SYSTEM_PROMPT,
    SCOPE_SYSTEM_PROMPT,
    SYSTEM_PROMPT,
    PortfolioChatInteractor,
    rewrite_query,
)


class _FakeLlm(HubLlmPort):
    def __init__(self) -> None:
        self.calls: list[tuple[str, str | None]] = []

    async def generate(self, prompt: str, *, system: str | None = None) -> str:
        self.calls.append((prompt, system))
        return "  답변  "


def _hit(title: str, content: str, score: float) -> HubKnowledgeHitDto:
    return HubKnowledgeHitDto(
        source_ref=f"portfolio:{title}#0", title=title, content=content, score=score
    )


def _interactor(
    hits: list[HubKnowledgeHitDto], llm: _FakeLlm, *, with_scope: bool = True
) -> tuple[PortfolioChatInteractor, AsyncMock]:
    """repo.search는 실제 저장소처럼 ref_prefix로 거르고 점수순 상위 k개를 돌려준다."""

    async def search(
        vector: list[float], *, k: int, source: str | None = None, ref_prefix: str | None = None
    ) -> list[HubKnowledgeHitDto]:
        rows = [h for h in hits if ref_prefix is None or h.source_ref.startswith(ref_prefix)]
        return sorted(rows, key=lambda h: -h.score)[:k]

    async def hybrid_search(
        vector: list[float], query: str, *, k: int, source: str, min_score: float = 0.0
    ) -> list[HubKnowledgeHitDto]:
        rows = await search(vector, k=len(hits), source=source)
        return [h for h in rows if h.score >= min_score][:k]

    repo = AsyncMock()
    repo.search.side_effect = search
    repo.hybrid_search.side_effect = hybrid_search
    embedding = AsyncMock()
    embedding.embed.return_value = [0.1] * 1024
    interactor = PortfolioChatInteractor(
        repository=repo, embedding=embedding, llm=llm, scope_llm=llm if with_scope else None
    )
    return interactor, repo


class RetrievalQueryTests(unittest.IsolatedAsyncioTestCase):
    """후속 질문 검색어 보강 — 지시어 있으면 직전 사용자 발화를 붙이고, 자기완결 질문은 그대로."""

    async def _embedded_query(self, message: str, history: tuple[PortfolioChatTurn, ...]) -> str:
        repo = AsyncMock()
        repo.hybrid_search.return_value = []  # 히트 0 → LLM 미호출, embed 호출 인자만 검증
        embedding = AsyncMock()
        embedding.embed.return_value = [0.1] * 1024
        interactor = PortfolioChatInteractor(repository=repo, embedding=embedding, llm=_FakeLlm())
        await interactor.chat(PortfolioChatCommand(message=message, history=history))
        return embedding.embed.await_args.args[0]

    async def test_followup_with_pronoun_prepends_last_user_turn(self) -> None:
        q = await self._embedded_query(
            "그거 누가 만들었어?",
            (
                PortfolioChatTurn(role="user", content="gildle이 뭐야?"),
                PortfolioChatTurn(role="assistant", content="산책 경로 앱이에요."),
            ),
        )
        self.assertIn("gildle", q)
        self.assertIn("그거 누가 만들었어?", q)

    async def test_self_contained_question_is_not_augmented(self) -> None:
        q = await self._embedded_query(
            "mova는 뭐야?",
            (PortfolioChatTurn(role="user", content="gildle이 뭐야?"),),
        )
        self.assertEqual(q, "mova는 뭐야?")

    async def test_followup_without_history_uses_message_only(self) -> None:
        q = await self._embedded_query("그거 누가 만들었어?", ())
        self.assertEqual(q, "그거 누가 만들었어?")


class _ScriptedLlm(HubLlmPort):
    """시스템 프롬프트별로 정해 둔 답을 돌려준다(없으면 "범위안"·"답변")."""

    def __init__(self, rewrite: str | Exception) -> None:
        self.rewrite = rewrite
        self.calls: list[tuple[str, str | None]] = []

    async def generate(self, prompt: str, *, system: str | None = None) -> str:
        self.calls.append((prompt, system))
        if system == REWRITE_SYSTEM_PROMPT:
            if isinstance(self.rewrite, Exception):
                raise self.rewrite
            return self.rewrite
        return "범위안" if system == SCOPE_SYSTEM_PROMPT else "답변"


_KUMO = (PortfolioChatTurn(role="user", content="쿠모니지는 뭐야"),)


class RewriteQueryTests(unittest.IsolatedAsyncioTestCase):
    """검색어 다시 쓰기 — 대화가 있으면 모델이 쓴 검색어로, 실패·이상한 출력이면 표식 방식으로."""

    async def test_uses_model_rewrite_with_history(self) -> None:
        llm = _ScriptedLlm("  쿠모니지 어려웠던 점\n덧붙인 설명")
        self.assertEqual(await rewrite_query(llm, "어려웠던 점은?", _KUMO), "쿠모니지 어려웠던 점")
        prompt, _ = llm.calls[0]
        self.assertIn("사용자: 쿠모니지는 뭐야", prompt)

    async def test_no_history_or_no_model_skips_call(self) -> None:
        llm = _ScriptedLlm("바뀐 검색어")
        self.assertEqual(await rewrite_query(llm, "어려웠던 점은?", ()), "어려웠던 점은?")
        self.assertEqual(llm.calls, [])
        self.assertEqual(await rewrite_query(None, "어려웠던 점은?", _KUMO), "어려웠던 점은?")

    async def test_failure_or_bad_output_falls_back_to_marker_rule(self) -> None:
        for out in (RuntimeError("timeout"), "   ", "가" * 201):
            llm = _ScriptedLlm(out)
            # 표식 방식: 지시어("그거")가 있으면 앞 질문을 붙인다
            self.assertEqual(
                await rewrite_query(llm, "그거 누가 만들었어?", _KUMO),
                "쿠모니지는 뭐야 그거 누가 만들었어?",
            )

    async def test_chat_searches_rewrite_but_answers_original(self) -> None:
        llm = _ScriptedLlm("쿠모니지 어려웠던 점")
        interactor, repo = _interactor([_hit("쿠모니지", "타일 게임", 0.7)], llm)
        await interactor.chat(PortfolioChatCommand(message="어려웠던 점은?", history=_KUMO))
        self.assertEqual(repo.hybrid_search.await_args.args[1], "쿠모니지 어려웠던 점")
        answer_prompt, _ = llm.calls[-1]
        self.assertTrue(answer_prompt.endswith("[질문]\n어려웠던 점은?"))


class PortfolioChatInteractorTests(unittest.IsolatedAsyncioTestCase):
    async def test_no_hits_returns_fixed_reply_without_llm(self) -> None:
        llm = _FakeLlm()
        interactor, _ = _interactor([], llm)
        dto = await interactor.chat(PortfolioChatCommand(message="오늘 날씨 어때?"))
        self.assertEqual(dto.reply, NO_CONTEXT_REPLY)
        self.assertEqual(dto.sources, ())
        self.assertEqual(llm.calls, [])  # 근거가 없으면 모델을 부르지 않는다(판단 호출도)

    async def test_noise_hits_are_filtered(self) -> None:
        llm = _FakeLlm()
        interactor, _ = _interactor([_hit("Mova", "영화", 0.05), _hit("Gildle", "산책", 0.04)], llm)
        dto = await interactor.chat(PortfolioChatCommand(message="아무거나"))
        self.assertEqual(dto.reply, NO_CONTEXT_REPLY)
        self.assertEqual(llm.calls, [])

    async def test_hits_build_grounded_prompt(self) -> None:
        llm = _FakeLlm()
        hits = [
            _hit("Mova", "AI 영화 추천 앱", 0.7),
            _hit("Mova", "LoRA 재학습", 0.6),
            _hit("Gildle", "산책", 0.5),
        ]
        interactor, _ = _interactor(hits, llm)
        history = (
            PortfolioChatTurn(role="user", content="안녕"),
            PortfolioChatTurn(role="assistant", content="반가워요"),
        )
        dto = await interactor.chat(
            PortfolioChatCommand(message="무슨 앱 만들었어?", history=history)
        )
        prompt, system = llm.calls[-1]
        self.assertEqual(system, SYSTEM_PROMPT)
        self.assertIn("AI 영화 추천 앱", prompt)
        self.assertIn("사용자: 안녕", prompt)
        self.assertIn("AI: 반가워요", prompt)
        self.assertTrue(prompt.endswith("[질문]\n무슨 앱 만들었어?"))
        self.assertEqual(dto.reply, "답변")
        self.assertEqual(dto.sources, ("Mova", "Gildle"))

    async def test_history_is_trimmed_to_last_six_turns(self) -> None:
        llm = _FakeLlm()
        interactor, _ = _interactor([_hit("Mova", "영화", 0.7)], llm)
        history = tuple(PortfolioChatTurn(role="user", content=f"턴{i}") for i in range(8))
        await interactor.chat(PortfolioChatCommand(message="q", history=history))
        prompt, _ = llm.calls[-1]
        self.assertNotIn("턴0", prompt)
        self.assertNotIn("턴1", prompt)
        self.assertIn("턴2", prompt)
        self.assertIn("턴7", prompt)

    async def test_out_of_scope_mark_is_replaced_with_fixed_reply(self) -> None:
        """모델이 [범위밖]을 내면 고정 거절 문구로 바꾸고 출처를 비운다(2026-09-28 사용자:
        "나에 관한 질문 말고는 대답하지 말아야"). 검색 점수로는 주제 안·밖이 갈리지 않았다."""
        llm = _FakeLlm()
        llm.generate = AsyncMock(return_value=" [범위밖] ")  # type: ignore[method-assign]
        interactor, _ = _interactor([_hit("Mova", "AI 영화 추천 앱", 0.45)], llm)
        answer = await interactor.chat(PortfolioChatCommand(message="김치찌개 레시피 알려줘"))
        self.assertEqual(answer.reply, OUT_OF_SCOPE_REPLY)
        self.assertEqual(answer.sources, ())

    async def test_scope_out_refuses_without_answer_call(self) -> None:
        """범위 판단 호출이 범위밖이면 답변 호출 없이 고정 거절(12-06: 긴 자료 속 규칙을 7.8B가 놓침)."""
        llm = _FakeLlm()
        llm.generate = AsyncMock(return_value="범위밖")  # type: ignore[method-assign]
        interactor, _ = _interactor([_hit("Mova", "AI 영화 추천 앱", 0.7)], llm)
        answer = await interactor.chat(PortfolioChatCommand(message="김치찌개 레시피 알려줘"))
        self.assertEqual(answer.reply, OUT_OF_SCOPE_REPLY)
        llm.generate.assert_awaited_once()
        self.assertEqual(llm.generate.await_args.kwargs["system"], SCOPE_SYSTEM_PROMPT)

    async def test_scope_call_failure_falls_through_to_answer(self) -> None:
        """판단 호출이 실패해도 오류로 끝내지 않고 답변 호출로 간다(답변 지시문에도 범위 규칙이 있다)."""
        from ontology.app.ports.output.hub_rag_errors import HubRagError

        llm = _FakeLlm()
        llm.generate = AsyncMock(side_effect=[HubRagError("quota", status_code=429), "답변"])  # type: ignore[method-assign]
        interactor, _ = _interactor([_hit("Mova", "영화", 0.7)], llm)
        answer = await interactor.chat(PortfolioChatCommand(message="mova가 뭐야"))
        self.assertEqual(answer.reply, "답변")
        self.assertEqual(llm.generate.await_args.kwargs["system"], SYSTEM_PROMPT)

    async def test_scope_call_bad_json_falls_through_to_answer(self) -> None:
        import json

        llm = _FakeLlm()
        llm.generate = AsyncMock(side_effect=[json.JSONDecodeError("x", "", 0), "답변"])  # type: ignore[method-assign]
        interactor, _ = _interactor([_hit("Mova", "영화", 0.7)], llm)
        answer = await interactor.chat(PortfolioChatCommand(message="mova가 뭐야"))
        self.assertEqual(answer.reply, "답변")

    async def test_scope_call_unexpected_error_falls_through_to_answer(self) -> None:
        llm = _FakeLlm()
        llm.generate = AsyncMock(side_effect=[AttributeError("message None"), "답변"])  # type: ignore[method-assign]
        interactor, _ = _interactor([_hit("Mova", "영화", 0.7)], llm)
        answer = await interactor.chat(PortfolioChatCommand(message="mova가 뭐야"))
        self.assertEqual(answer.reply, "답변")

    async def test_scope_verdict_must_be_exact_label(self) -> None:
        """설명이 붙은 '범위안' 판정은 거절하지 않고, 라벨만(꾸밈 허용) 있을 때 거절한다."""
        for verdict, refused in (
            ("범위안 — 범위밖 질문이 아닙니다", False),
            (" **범위밖** ", True),
        ):
            llm = _FakeLlm()
            llm.generate = AsyncMock(side_effect=[verdict, "답변"])  # type: ignore[method-assign]
            interactor, _ = _interactor([_hit("Mova", "영화", 0.7)], llm)
            answer = await interactor.chat(PortfolioChatCommand(message="mova가 뭐야"))
            self.assertEqual(answer.reply == OUT_OF_SCOPE_REPLY, refused, verdict)

    async def test_no_scope_llm_skips_scope_call(self) -> None:
        """gemini 전용 모드(scope_llm 없음)는 판단 호출 없이 답변만 — Gemini 한도를 두 배로 쓰지 않는다."""
        llm = _FakeLlm()
        interactor, _ = _interactor([_hit("Mova", "영화", 0.7)], llm, with_scope=False)
        await interactor.chat(PortfolioChatCommand(message="mova가 뭐야"))
        self.assertEqual([c[1] for c in llm.calls], [SYSTEM_PROMPT])

    async def test_scope_call_sees_recent_history(self) -> None:
        """후속 질문("그거 누가 만들었어?")을 맥락 없이 범위밖으로 보지 않게 대화를 함께 넘긴다."""
        llm = _FakeLlm()
        interactor, _ = _interactor([_hit("Mova", "영화", 0.7)], llm)
        history = (PortfolioChatTurn(role="user", content="mova가 뭐야?"),)
        await interactor.chat(PortfolioChatCommand(message="그거 누가 만들었어?", history=history))
        scope_prompt, system = next(c for c in llm.calls if c[1] == SCOPE_SYSTEM_PROMPT)
        self.assertIn("사용자: mova가 뭐야?", scope_prompt)
        self.assertTrue(scope_prompt.endswith("[질문]\n그거 누가 만들었어?"))

    async def test_system_prompt_defines_scope_rule(self) -> None:
        llm = _FakeLlm()
        interactor, _ = _interactor([_hit("Mova", "AI 영화 추천 앱", 0.7)], llm)
        await interactor.chat(PortfolioChatCommand(message="mova가 뭐야"))
        self.assertIn("[범위밖]", llm.calls[-1][1] or "")

    async def test_profile_chunks_always_included(self) -> None:
        """프로필 청크가 전체 상위권 밖이어도 2개는 근거에 들어간다(ARDA 채용 문서가 '학력'을 선점).
        12-06 운영: 상위 30개가 모두 ARDA여서 30개 안에서 고르던 방식은 프로필을 하나도 못 넣었다."""
        llm = _FakeLlm()
        pool = [_hit(f"ARDA {i}", "지원자 학력 필터", 0.6 - i * 0.01) for i in range(40)]
        pool += [
            HubKnowledgeHitDto(
                source_ref="portfolio:profile#2",
                title="프로필 — 학력",
                content="경상대학교",
                score=0.3,
            ),
            HubKnowledgeHitDto(
                source_ref="portfolio:profile#0", title="프로필 — 소개", content="풀스택", score=0.2
            ),
            HubKnowledgeHitDto(
                source_ref="portfolio:profile#4",
                title="프로필 — 기술",
                content="FastAPI",
                score=0.1,
            ),
        ]
        interactor, _ = _interactor(pool, llm)
        await interactor.chat(PortfolioChatCommand(message="학력이 어떻게 돼"))
        prompt = llm.calls[-1][0]
        self.assertIn("경상대학교", prompt)
        self.assertIn("풀스택", prompt)
        self.assertNotIn("FastAPI", prompt)  # 프로필은 2개까지

    async def test_search_is_hybrid_on_portfolio_source(self) -> None:
        interactor, repo = _interactor([], _FakeLlm())
        await interactor.chat(PortfolioChatCommand(message="q"))
        repo.hybrid_search.assert_awaited_once_with(
            ANY, "q", k=6, source="portfolio_doc", min_score=0.15
        )

    async def test_profile_search_is_filtered_by_prefix(self) -> None:
        interactor, repo = _interactor([_hit("Mova", "영화", 0.7)], _FakeLlm())
        await interactor.chat(PortfolioChatCommand(message="q"))
        repo.search.assert_awaited_with(
            ANY, k=2, source="portfolio_doc", ref_prefix="portfolio:profile#"
        )


if __name__ == "__main__":
    unittest.main()
