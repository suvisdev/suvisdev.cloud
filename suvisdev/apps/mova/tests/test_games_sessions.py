"""미니게임 점수 검증(12-17) — 서버가 발급한 1회용 세션과 벽시계로 클라이언트 점수를 확인한다.

Redis는 대역(_FakeStore)으로 바꾸고, 규칙(checked_score)과 라우터 흐름(발급→문제 세기→저장→재사용 거절)을 고정한다.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

_ROOT = Path(__file__).resolve().parents[3]
for _p in (_ROOT, _ROOT / "apps"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from fastapi import FastAPI, HTTPException  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from shared.security.require_user import UserPrincipal, require_user  # noqa: E402

from mova.adapter.inbound.api.schemas.games_schema import ScoreSaveSchema  # noqa: E402
from mova.adapter.inbound.api.v1 import games_router as router_module  # noqa: E402
from mova.app.dtos.games_dto import GameSession  # noqa: E402
from mova.app.ports.output.game_session_store import GameSessionStorePort  # noqa: E402
from mova.app.ports.output.games_errors import GamesError  # noqa: E402
from mova.app.use_cases.games_interactor import GamesInteractor, checked_score  # noqa: E402
from mova.dependencies.games_provider import get_games_use_case  # noqa: E402

_NOW = 1_000_000.0


def _chosung(served: int, age: float, user_id: int = 1) -> GameSession:
    return GameSession(user_id, "chosung", None, _NOW - age, served)


def _memory(stage: int, age: float, user_id: int = 1) -> GameSession:
    return GameSession(user_id, "memory", stage, _NOW - age)


def _payload(
    game_type: str, score: int, stage: int | None = None, hints: int = 0
) -> ScoreSaveSchema:
    return ScoreSaveSchema(
        game_type=game_type,  # type: ignore[arg-type]
        stage=stage,
        score=score,
        hints_used=hints,
        session_id="s",
    )


class CheckedScoreTests(unittest.TestCase):
    def _rejects(self, session: GameSession | None, payload: ScoreSaveSchema) -> None:
        with self.assertRaises(GamesError) as ctx:
            checked_score(session, 1, payload, _NOW)
        self.assertEqual(ctx.exception.status_code, 400)

    def test_session_must_match(self) -> None:
        self._rejects(None, _payload("chosung", 0))
        self._rejects(_chosung(5, 60, user_id=2), _payload("chosung", 1))  # 다른 사람 세션
        self._rejects(_memory(1, 30), _payload("chosung", 1))  # 다른 게임
        self._rejects(_memory(2, 30), _payload("memory", 30, stage=3))  # 다른 단계

    def test_stage_checks_kept(self) -> None:
        self._rejects(_memory(1, 30), _payload("memory", 30))
        self._rejects(_memory(1, 30), _payload("memory", 30, stage=11))
        self._rejects(_chosung(5, 60), _payload("chosung", 1, stage=1))

    def test_chosung_rules(self) -> None:
        self.assertEqual(
            checked_score(_chosung(8, 61), 1, _payload("chosung", 8, hints=24), _NOW), 8
        )
        self._rejects(_chosung(8, 61), _payload("chosung", 9))  # 받은 문제보다 많이 맞힘
        self._rejects(_chosung(100, 61), _payload("chosung", 61))  # 1분에 60개 넘게
        self._rejects(_chosung(8, 61), _payload("chosung", 3, hints=25))  # 문제당 힌트 3개 초과
        self._rejects(_chosung(8, 30), _payload("chosung", 3))  # 1분이 안 지남
        self.assertEqual(checked_score(_chosung(0, 55), 1, _payload("chosung", 0), _NOW), 0)

    def test_memory_rules(self) -> None:
        self._rejects(_memory(2, 30), _payload("memory", 3601, stage=2))
        self._rejects(_memory(2, 30), _payload("memory", 20, stage=2, hints=1))
        # 정직한 기록은 그대로
        self.assertEqual(
            checked_score(_memory(2, 30), 1, _payload("memory", 20, stage=2), _NOW), 20
        )

    def test_memory_clamps_up_to_wall_time(self) -> None:
        # 세션 시작 100초 뒤에 1초라고 보내면 100 - 0(미리보기 없음) - 10 = 90초로 저장
        self.assertEqual(
            checked_score(_memory(2, 100), 1, _payload("memory", 1, stage=2), _NOW), 90
        )
        # 3단계부터는 미리보기 3초를 뺀다
        self.assertEqual(
            checked_score(_memory(3, 100), 1, _payload("memory", 1, stage=3), _NOW), 87
        )
        # 바닥은 2*stage초
        self.assertEqual(checked_score(_memory(5, 0), 1, _payload("memory", 0, stage=5), _NOW), 10)


class _FakeStore(GameSessionStorePort):
    """Redis 저장소 대역 — 포트 계약(1회 소모, chosung·시간 창 안에서만 문제 세기)만 흉내 낸다."""

    def __init__(self) -> None:
        self.data: dict[str, GameSession] = {}

    def create(self, session: GameSession) -> str:
        sid = f"sid{len(self.data)}"
        self.data[sid] = session
        return sid

    def count_served(self, session_id: str, *, started_after: float) -> None:
        s = self.data.get(session_id)
        if s and s.game_type == "chosung" and s.started_at >= started_after:
            self.data[session_id] = GameSession(
                s.user_id, s.game_type, s.stage, s.started_at, s.served + 1
            )

    def consume(self, session_id: str) -> GameSession | None:
        return self.data.pop(session_id, None)

    def age(self, session_id: str, seconds: float) -> None:
        s = self.data[session_id]
        self.data[session_id] = GameSession(
            s.user_id, s.game_type, s.stage, s.started_at - seconds, s.served
        )


class _FakeLimit:
    def __init__(self, max_requests: int = 30) -> None:
        self.max = max_requests
        self.count = 0

    def check(self, subject: str) -> None:
        self.count += 1
        if self.count > self.max:
            raise HTTPException(status_code=429)


class SessionRouterTests(unittest.TestCase):
    def setUp(self) -> None:
        self.store = _FakeStore()
        self.repo = AsyncMock()
        self.repo.sample_chosung_question.return_value = MagicMock(
            to_schema=lambda: {
                "movie_id": 1,
                "title": "테스트",
                "chosung_condensed": "ㅌㅅㅌ",
                "chosung_spaced": "ㅌㅅㅌ",
                "is_korean": True,
                "cast_names": [],
                "poster_url": "https://example.com/p.jpg",
            }
        )
        self.limit = _FakeLimit()
        patcher = patch.object(router_module, "_session_limit", self.limit)
        patcher.start()
        self.addCleanup(patcher.stop)
        app = FastAPI()
        app.include_router(router_module.games_router)
        app.dependency_overrides[get_games_use_case] = lambda: GamesInteractor(
            self.repo, self.store
        )
        app.dependency_overrides[require_user] = lambda: UserPrincipal(user_id=1, username="t")
        self.client = TestClient(app)

    def _start(self, body: dict[str, object]) -> str:
        res = self.client.post("/games/sessions", json=body)
        self.assertEqual(res.status_code, 201, res.text)
        sid: str = res.json()["session_id"]
        return sid

    def _save(self, body: dict[str, object]) -> int:
        return self.client.post("/games/scores", json=body).status_code

    def test_chosung_round_saves_once(self) -> None:
        sid = self._start({"game_type": "chosung"})
        for _ in range(3):
            self.assertEqual(
                self.client.get("/games/chosung/next", params={"session": sid}).status_code, 200
            )
        self.assertEqual(self.store.data[sid].served, 3)
        self.store.age(sid, 60)
        body = {"game_type": "chosung", "score": 3, "hints_used": 2, "session_id": sid}
        self.assertEqual(self._save(body), 201)
        self.assertEqual(self.repo.save_score.await_args.args[0].score, 3)
        self.assertEqual(self._save(body), 400)  # 같은 세션 재사용
        self.assertEqual(self.repo.save_score.await_count, 1)

    def test_chosung_rejects_more_than_served(self) -> None:
        sid = self._start({"game_type": "chosung"})
        self.client.get("/games/chosung/next", params={"session": sid})
        self.store.age(sid, 60)
        body = {"game_type": "chosung", "score": 2, "session_id": sid}
        self.assertEqual(self._save(body), 400)
        self.repo.save_score.assert_not_awaited()

    def test_served_not_counted_after_window(self) -> None:
        sid = self._start({"game_type": "chosung"})
        self.store.age(sid, 120)  # 시작 90초가 지나면 더 세지 않는다
        self.client.get("/games/chosung/next", params={"session": sid})
        self.assertEqual(self.store.data[sid].served, 0)

    def test_memory_saves_clamped_score(self) -> None:
        sid = self._start({"game_type": "memory", "stage": 2})
        self.store.age(sid, 40)
        self.assertEqual(
            self._save({"game_type": "memory", "stage": 2, "score": 1, "session_id": sid}), 201
        )
        self.assertEqual(self.repo.save_score.await_args.args[0].score, 30)

    def test_save_requires_session(self) -> None:
        self.assertEqual(self._save({"game_type": "chosung", "score": 1}), 422)
        self.assertEqual(self._save({"game_type": "chosung", "score": 1, "session_id": "x"}), 400)

    def test_start_validates_stage_and_rate_limits(self) -> None:
        self.assertEqual(
            self.client.post("/games/sessions", json={"game_type": "memory"}).status_code, 400
        )
        self.limit.count = 30
        self.assertEqual(
            self.client.post("/games/sessions", json={"game_type": "chosung"}).status_code, 429
        )

    def test_start_returns_503_when_store_down(self) -> None:
        self.store.create = MagicMock(  # type: ignore[method-assign]
            side_effect=GamesError("잠시 후 다시 시도하세요.", status_code=503)
        )
        self.assertEqual(
            self.client.post("/games/sessions", json={"game_type": "chosung"}).status_code, 503
        )


if __name__ == "__main__":
    unittest.main()
