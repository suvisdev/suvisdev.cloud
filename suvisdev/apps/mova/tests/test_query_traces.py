"""추천 검색 기록(mova_query_traces) — 기록 저장·실패 격리, 학습 파일 내보내기.

인터랙터 시험은 아무 환경에서나 돈다. 실제 Postgres 시험은 `MOVA_TEST_DATABASE_URL`(alembic head까지 올린
빈 임시 DB)이 있을 때만 돈다 — 운영 DB를 건드리지 않게 MOVA_DATABASE_URL은 쓰지 않는다.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

ROOT = Path(__file__).resolve().parents[3]
APPS = ROOT / "apps"
for _p in (APPS, ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from scripts.export_query_training import (  # noqa: E402
    SYSTEM_PROMPT,
    _parse_args,
    export,
    prune,
    to_example,
)

from mova.adapter.inbound.api.schemas.market_chat_schema import MovaChatRequest  # noqa: E402
from mova.app.use_cases.market_chat_interactor import ChatInteractor  # noqa: E402

TEST_DB_URL = os.getenv("MOVA_TEST_DATABASE_URL")


def _build(hits: list[Mock]) -> tuple[ChatInteractor, AsyncMock]:
    repo = AsyncMock()
    repo.save_chat.return_value = 41
    repo.search_tag_catalog.return_value = []
    repo.get_catalog_items.return_value = []
    classifier = AsyncMock()
    classifier.classify.return_value = ("rag", [])
    hub_rag = AsyncMock()
    hub_rag.search_movies.return_value = hits
    recommender = AsyncMock()
    recommender.extract_intent = Mock(
        return_value={
            "refined_query": "비 오는 날 잔잔한",
            "keywords": ["잔잔한"],
            "intent_type": "mood",
            "search_filters": {"must": {}, "similar_to": {}, "year_min": None, "year_max": None},
        }
    )
    recommender.generate_recommendation.return_value = ("답변입니다.", [])
    interactor = ChatInteractor(
        repository=repo,
        recommender=recommender,
        preferences=AsyncMock(),
        hub_rag=hub_rag,
        classifier=classifier,
        general=AsyncMock(),
    )
    return interactor, repo


class RecordQueryTraceTests(unittest.IsolatedAsyncioTestCase):
    async def test_search_is_recorded_with_chat_id_and_hub_results(self) -> None:
        hits = [
            Mock(source_ref="12", title="A", score=0.71),
            Mock(source_ref="7", title="B", score=0.55),
        ]
        interactor, repo = _build(hits)
        history = [{"role": "user", "content": f"이전 {i} " + "가" * 300} for i in range(6)]

        await interactor.chat(
            MovaChatRequest(message="비 오는 날 볼 영화", history=history, user_id=5)
        )

        kw = repo.save_query_trace.await_args.kwargs
        self.assertEqual(kw["chat_id"], 41)
        self.assertEqual(kw["user_id"], 5)
        self.assertEqual(kw["raw_message"], "비 오는 날 볼 영화")
        self.assertEqual(kw["final_query"], "비 오는 날 잔잔한")
        self.assertEqual(kw["understander"], "rule")
        self.assertEqual(kw["top_refs"], ["12", "7"])
        self.assertEqual(kw["top_score"], 0.71)
        # 최근 4턴·턴당 160자만
        self.assertEqual(
            [c["content"][:4] for c in kw["context"]], ["이전 2", "이전 3", "이전 4", "이전 5"]
        )
        self.assertTrue(all(len(c["content"]) == 160 for c in kw["context"]))

    async def test_anonymous_search_is_not_recorded(self) -> None:
        # 비로그인 기록은 탈퇴·대화 삭제로 지울 길이 없어 남기지 않는다
        interactor, repo = _build([Mock(source_ref="12", title="A", score=0.7)])
        history = [{"role": "user", "content": "회원 시절 대화"}]

        res = await interactor.chat(MovaChatRequest(message="비 오는 날 볼 영화", history=history))

        self.assertTrue(res.reply)
        repo.save_query_trace.assert_not_awaited()

    async def test_no_hits_records_empty_refs_and_null_score(self) -> None:
        interactor, repo = _build([])

        await interactor.chat(MovaChatRequest(message="비 오는 날 볼 영화", history=[], user_id=5))

        kw = repo.save_query_trace.await_args.kwargs
        self.assertEqual(kw["top_refs"], [])
        self.assertIsNone(kw["top_score"])
        self.assertEqual(kw["context"], [])

    async def test_record_failure_does_not_break_reply(self) -> None:
        interactor, repo = _build([Mock(source_ref="12", title="A", score=0.7)])
        repo.save_query_trace.side_effect = RuntimeError(
            "비 오는 날 볼 영화"
        )  # DB 오류에 원문이 실려 온 경우

        with self.assertLogs("mova.app.use_cases.market_chat_interactor", "WARNING") as logs:
            res = await interactor.chat(
                MovaChatRequest(message="비 오는 날 볼 영화", history=[], user_id=5)
            )

        self.assertEqual(res.chat_id, 41)
        self.assertTrue(res.reply)
        self.assertTrue(any("검색 기록 저장 실패" in m for m in logs.output))
        self.assertFalse(any("비 오는 날" in m for m in logs.output))  # 원문은 로그에 남기지 않는다


class OriginalMessageTests(unittest.IsolatedAsyncioTestCase):
    async def test_trace_keeps_user_wording_before_ordinal_rewrite(self) -> None:
        interactor, repo = _build([Mock(source_ref="12", title="A", score=0.7)])
        history = [
            {"role": "user", "content": "잔잔한 영화"},
            {
                "role": "assistant",
                "content": "[추천 카드] 1.『비긴 어게인』(2013) 2.『원스』(2007)",
            },
        ]
        with patch(
            "mova.app.use_cases.market_chat_interactor.resolve_ordinal_reference",
            return_value="원스랑 비슷한 분위기로 추천해 줘",
        ):
            await interactor.chat(
                MovaChatRequest(
                    message="두 번째 거랑 비슷한 분위기로 추천해 줘", history=history, user_id=5
                )
            )
        kw = repo.save_query_trace.await_args.kwargs
        self.assertEqual(kw["raw_message"], "두 번째 거랑 비슷한 분위기로 추천해 줘")

    def test_original_message_cannot_come_from_request_body(self) -> None:
        req = MovaChatRequest.model_validate({"message": "a", "_original_message": "b"})
        self.assertEqual(req.original_message, "a")


class ToExampleTests(unittest.TestCase):
    def _row(self, corrected: str | None) -> SimpleNamespace:
        return SimpleNamespace(
            id=3,
            raw_message="그거 말고 무서운 거",
            context=[{"role": "user", "content": "잔잔한 영화"}],
            final_query="무서운 거",
            corrected_query=corrected,
        )

    def test_completion_prefers_corrected_query(self) -> None:
        ex = to_example(self._row("공포 영화"))
        self.assertEqual(ex["completion"], "공포 영화")
        self.assertEqual(ex["system"], SYSTEM_PROMPT)
        self.assertEqual(ex["trace_id"], 3)
        self.assertEqual(
            ex["prompt"], "[최근 대화]\n사용자: 잔잔한 영화\n\n[발화]\n그거 말고 무서운 거"
        )

    def test_version_cannot_leave_export_folder(self) -> None:
        # 판 이름은 파일 이름이 된다 — 경로 문자면 야간 정리가 못 보는 곳에 원문 사본이 생긴다
        self.assertEqual(_parse_args(["--version", "qr-v1.2_a"]).version, "qr-v1.2_a")
        for bad in ("qr/v1", "../x", ".hidden", ""):
            with self.assertRaises(SystemExit):
                _parse_args(["--version", bad])

    def test_completion_falls_back_to_final_query(self) -> None:
        self.assertEqual(to_example(self._row(None))["completion"], "무서운 거")


@unittest.skipIf(not TEST_DB_URL, "MOVA_TEST_DATABASE_URL 없음")
class QueryTracePgTests(unittest.IsolatedAsyncioTestCase):
    """실제 Postgres — 저장소 기록·FK(CASCADE)·내보내기 선별·trained_in 갱신·dry-run."""

    async def asyncSetUp(self) -> None:
        from sqlalchemy import delete
        from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

        from core.matrix.grid_oracle_database_manager import _normalize_database_url
        from mova.adapter.outbound.orm.market_query_traces_orm import MovaQueryTrace

        self.engine = create_async_engine(_normalize_database_url(TEST_DB_URL or ""))
        self.factory = async_sessionmaker(self.engine, expire_on_commit=False)
        async with self.factory() as s:
            await s.execute(delete(MovaQueryTrace))
            await s.commit()

    async def asyncTearDown(self) -> None:
        await self.engine.dispose()

    async def _add(self, repo, chat_id: int | None, query: str) -> None:  # type: ignore[no-untyped-def]
        await repo.save_query_trace(
            chat_id=chat_id,
            conversation_id=None,
            user_id=None,
            raw_message=f"{query} 추천",
            context=[{"role": "user", "content": "안녕"}],
            final_query=query,
            understander="rule",
            top_refs=["1", "2"],
            top_score=0.6,
        )

    async def test_record_export_and_mark(self) -> None:
        from sqlalchemy import delete, select, update

        from mova.adapter.outbound.orm.market_chat_orm import MovaChat
        from mova.adapter.outbound.orm.market_query_traces_orm import MovaQueryTrace
        from mova.adapter.outbound.pg.market_chat_pg_repository import ChatPgRepository

        async with self.factory() as s:
            repo = ChatPgRepository(s)
            chat_id = await repo.save_chat(
                user_id=None,
                assistant_id=None,
                raw_message="좀비 추천",
                refined_query="좀비",
                keywords=["좀비"],
                intent_type="mood",
                search_filters={},
                reply="답",
            )
            for q in ("좀비", "로맨스", "스릴러", "코미디"):
                await self._add(repo, chat_id, q)
            rows = (
                (await s.execute(select(MovaQueryTrace).order_by(MovaQueryTrace.id)))
                .scalars()
                .all()
            )
            self.assertEqual(rows[0].review, "unreviewed")  # 기본값
            self.assertEqual(rows[0].top_refs, ["1", "2"])
            ids = [r.id for r in rows]
            # 좀비=맞음(고친 검색어), 로맨스=맞음, 스릴러=틀림, 코미디=이미 학습함
            await s.execute(
                update(MovaQueryTrace)
                .where(MovaQueryTrace.id == ids[0])
                .values(review="correct", corrected_query="좀비 영화")
            )
            await s.execute(
                update(MovaQueryTrace).where(MovaQueryTrace.id == ids[1]).values(review="correct")
            )
            await s.execute(
                update(MovaQueryTrace).where(MovaQueryTrace.id == ids[2]).values(review="wrong")
            )
            await s.execute(
                update(MovaQueryTrace)
                .where(MovaQueryTrace.id == ids[3])
                .values(review="correct", trained_in="old")
            )
            await s.commit()

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "q.jsonl"
            async with self.factory() as s:
                n = await export(s, out, version="qr-v1", dry_run=True)
            self.assertEqual(n, 2)
            lines = [json.loads(x) for x in out.read_text(encoding="utf-8").splitlines()]
            self.assertEqual([x["completion"] for x in lines], ["좀비 영화", "로맨스"])
            async with self.factory() as s:
                trained = (
                    (await s.execute(select(MovaQueryTrace.trained_in).order_by(MovaQueryTrace.id)))
                    .scalars()
                    .all()
                )
            self.assertEqual(trained, [None, None, None, "old"])  # dry-run은 안 채움

            out1 = Path(tmp) / "q1.jsonl"
            async with self.factory() as s:
                self.assertEqual(await export(s, out1, version="qr-v1", dry_run=False), 2)
            async with self.factory() as s:
                trained = (
                    (await s.execute(select(MovaQueryTrace.trained_in).order_by(MovaQueryTrace.id)))
                    .scalars()
                    .all()
                )
                self.assertEqual(trained, ["qr-v1", "qr-v1", None, "old"])
                self.assertEqual(
                    await export(s, out1, version="qr-v2", dry_run=False), 0
                )  # 두 번 학습 안 함
                self.assertEqual(
                    len(out1.read_text(encoding="utf-8").splitlines()), 2
                )  # 0줄이면 안 건드림
                await s.execute(
                    update(MovaQueryTrace)
                    .where(MovaQueryTrace.id == ids[2])
                    .values(review="correct")
                )
                await s.commit()
                with self.assertRaises(FileExistsError):  # 있는 파일에는 쓰지 않는다
                    await export(s, out1, version="qr-v2", dry_run=False)
                with self.assertRaises(FileExistsError):  # 미리보기도 학습 파일을 덮지 않는다
                    await export(s, out1, version=None, dry_run=True)
                self.assertEqual(len(out1.read_text(encoding="utf-8").splitlines()), 2)
            async with self.factory() as s:
                left = (
                    await s.execute(
                        select(MovaQueryTrace.trained_in).where(MovaQueryTrace.id == ids[2])
                    )
                ).scalar_one()
                self.assertIsNone(left)  # 실패한 내보내기는 표시도 안 한다

            async with self.factory() as s:  # 대화를 지우면 원문을 복제한 기록도 함께 지워진다
                await s.execute(delete(MovaChat).where(MovaChat.id == chat_id))
                await s.commit()
                left = (await s.execute(select(MovaQueryTrace.id))).scalars().all()
                self.assertEqual(left, [])
                # 학습 파일의 사본도 정리된다(q.jsonl 2줄 + q1.jsonl 2줄). trace_id 없는 다른 학습 파일·숨김 파일은 그대로
                other = Path(tmp) / "other.jsonl"
                other.write_text(
                    '{"prompt": "a\u2028b"}\n{"trace_id": "shadow-1"}\n', encoding="utf-8"
                )
                hidden = Path(tmp) / ".q.123.tmp.jsonl"  # 도는 중일 수 있는 임시 파일은 그대로
                hidden.write_text('{"trace_id": ', encoding="utf-8")
                # 끊겨 남은 지 한 시간 넘은 원문 사본은 지운다
                stale = Path(tmp) / ".q.99.tmp.jsonl"
                stale.write_text('{"trace_id": 1}\n', encoding="utf-8")
                old = time.time() - 2 * 3600
                os.utime(stale, (old, old))
                self.assertEqual(await prune(s, Path(tmp)), 4)
                self.assertTrue(hidden.exists())
                self.assertFalse(stale.exists())
                self.assertEqual(out1.read_text(encoding="utf-8"), "")
                self.assertEqual(
                    other.read_text(encoding="utf-8"),
                    '{"prompt": "a\u2028b"}\n{"trace_id": "shadow-1"}\n',
                )
                self.assertEqual(await prune(s, Path(tmp)), 0)

    async def test_rerun_after_crash_before_marking_only_marks(self) -> None:
        from sqlalchemy import select, update

        from mova.adapter.outbound.orm.market_query_traces_orm import MovaQueryTrace
        from mova.adapter.outbound.pg.market_chat_pg_repository import ChatPgRepository

        async with self.factory() as s:
            repo = ChatPgRepository(s)
            for q in ("좀비", "로맨스"):
                await self._add(repo, None, q)
            await s.execute(update(MovaQueryTrace).values(review="correct"))
            await s.commit()
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "query_train_qr-v1.jsonl"
            async with self.factory() as s:  # 파일만 만들고 표시 전에 끊긴 판과 같은 상태
                self.assertEqual(await export(s, out, version=None, dry_run=True), 2)
            before = out.read_text(encoding="utf-8")
            async with self.factory() as s:  # 같은 판으로 다시 돌리면 파일은 그대로, 표시만 한다
                self.assertEqual(await export(s, out, version="qr-v1", dry_run=False), 2)
            self.assertEqual(out.read_text(encoding="utf-8"), before)
            async with self.factory() as s:
                trained = (await s.execute(select(MovaQueryTrace.trained_in))).scalars().all()
                self.assertEqual(sorted(trained), ["qr-v1", "qr-v1"])
                # 옛 덤프 복구 뒤 같은 id가 다른 검색에 다시 쓰인 경우 — id가 있어도 원문이 다르면 사본을 지운다
                first = min((await s.execute(select(MovaQueryTrace.id))).scalars().all())
                await s.execute(
                    update(MovaQueryTrace)
                    .where(MovaQueryTrace.id == first)
                    .values(raw_message="다른 사람 검색")
                )
                await s.commit()
                self.assertEqual(await prune(s, Path(tmp)), 1)
                left = [
                    json.loads(x)["trace_id"]
                    for x in out.read_text(encoding="utf-8").split("\n")
                    if x
                ]
                self.assertNotIn(first, left)
                self.assertEqual(len(left), 1)

    async def test_failed_record_rolls_back_so_session_stays_usable(self) -> None:
        from sqlalchemy import select
        from sqlalchemy.exc import IntegrityError

        from mova.adapter.outbound.orm.market_query_traces_orm import MovaQueryTrace
        from mova.adapter.outbound.pg.market_chat_pg_repository import ChatPgRepository

        async with self.factory() as s:
            repo = ChatPgRepository(s)
            with self.assertRaises(IntegrityError):  # 없는 chat.id → FK 위반
                await self._add(repo, 2_000_000_000, "없는 채팅")
            # 리포지토리가 롤백했으므로 같은 세션의 다음 저장(대화 턴 등)이 깨지지 않는다
            await self._add(repo, None, "다시")
            rows = (await s.execute(select(MovaQueryTrace))).scalars().all()
            self.assertEqual([r.final_query for r in rows], ["다시"])


if __name__ == "__main__":
    unittest.main()
