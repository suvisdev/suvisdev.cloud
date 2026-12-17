"""미니게임 Interactor — 얇게 포트 위임 + 스테이지 범위 가드 + 서버 발급 세션으로 점수 검증."""

from __future__ import annotations

import math
import time

from mova.adapter.inbound.api.schemas.games_schema import ScoreSaveSchema
from mova.app.dtos.games_dto import (
    ChosungQuestionDto,
    GameSession,
    LeaderboardDto,
    MemoryDeckDto,
    ScoreSaveCommand,
)
from mova.app.ports.input.games_use_case import GamesUseCase
from mova.app.ports.output.game_session_store import GameSessionStorePort
from mova.app.ports.output.games_errors import GamesError
from mova.app.ports.output.games_repository import GamesRepositoryPort

_MIN_RATING = 3.0  # 2026-08-13: 2.5 → 3.0 상향. 마이너 외국영화(태국·인도 등) 배제 강화.
_STAGE_MIN = 1
_STAGE_MAX = 10
_CHOSUNG_SECONDS = 60  # 프론트 1분 타임어택
_CHOSUNG_SERVE_WINDOW_S = 90  # 시작 뒤 이 시간 안에 받은 문제만 센다
_CHOSUNG_MIN_AGE_S = 55  # 1분이 (거의) 지나야 저장
_MEMORY_MAX_S = 3600
_MEMORY_SLACK_S = 10  # 덱 받기·이미지 예열 시간
_PREVIEW_STAGE = 3  # 이 단계부터 3초 미리보기(프론트와 같다)
_PREVIEW_S = 3


def _check_stage(game_type: str, stage: int | None) -> None:
    if game_type == "memory":
        if stage is None or not _STAGE_MIN <= stage <= _STAGE_MAX:
            raise GamesError("memory 게임은 stage가 필요합니다.", status_code=400)
    elif stage is not None:
        raise GamesError("chosung 게임엔 stage가 없습니다.", status_code=400)


def checked_score(
    session: GameSession | None, user_id: int, payload: ScoreSaveSchema, now: float
) -> int:
    """세션과 벽시계로 점수를 검증해 저장할 값을 돌려준다(memory는 위로 보정). 어긋나면 GamesError(400).

    ponytail: 상한선 — 클라이언트가 초성 정답과 카드 위치를 알고 있어서 봇은 여전히 "그럴듯한 최고점"을
    낼 수 있다. 근본 해결은 서버가 정답을 채점하고 카드 위치를 서버가 쥐는 것.
    """
    stage = payload.stage
    _check_stage(payload.game_type, stage)
    if (
        session is None
        or session.user_id != user_id
        or session.game_type != payload.game_type
        or session.stage != stage
    ):
        raise GamesError("게임 기록을 확인할 수 없습니다. 새 게임으로 다시 해 주세요.")
    age = now - session.started_at
    if stage is None:  # chosung
        if payload.score > min(session.served, _CHOSUNG_SECONDS):
            raise GamesError("점수가 받은 문제 수보다 많습니다.")
        if payload.hints_used > 3 * session.served:
            raise GamesError("힌트 수가 맞지 않습니다.")
        if age < _CHOSUNG_MIN_AGE_S:
            raise GamesError("아직 제한 시간이 끝나지 않았습니다.")
        return payload.score
    if payload.score > _MEMORY_MAX_S:
        raise GamesError("기록이 너무 깁니다.")
    if payload.hints_used != 0:
        raise GamesError("카드 뒤집기엔 힌트가 없습니다.")
    preview = _PREVIEW_S if stage >= _PREVIEW_STAGE else 0
    # 세션 시작 뒤 흐른 시간보다 빠르다고는 못 하게 위로 맞춘다
    return max(payload.score, 2 * stage, math.floor(age) - preview - _MEMORY_SLACK_S)


class GamesInteractor(GamesUseCase):
    def __init__(self, repository: GamesRepositoryPort, sessions: GameSessionStorePort) -> None:
        self._repository = repository
        self._sessions = sessions

    async def next_chosung_question(
        self,
        category: str = "all",
        exclude_ids: list[int] | None = None,
        session_id: str | None = None,
    ) -> ChosungQuestionDto:
        if category not in ("all", "kr", "foreign"):
            raise GamesError("알 수 없는 category입니다.", status_code=400)
        q = await self._repository.sample_chosung_question(
            _MIN_RATING, category=category, exclude_ids=exclude_ids
        )
        if q is None:
            raise GamesError("문제를 만들 영화가 부족합니다.", status_code=503)
        if session_id:
            self._sessions.count_served(
                session_id, started_after=time.time() - _CHOSUNG_SERVE_WINDOW_S
            )
        return q

    async def memory_deck(self, stage: int) -> MemoryDeckDto:
        if not _STAGE_MIN <= stage <= _STAGE_MAX:
            raise GamesError(f"단계는 {_STAGE_MIN}~{_STAGE_MAX} 범위여야 합니다.", status_code=400)
        deck = await self._repository.sample_memory_deck(stage, _MIN_RATING)
        expected = 2 * stage
        if len(deck.pairs) < expected:
            raise GamesError("카드를 만들 영화가 부족합니다.", status_code=503)
        return deck

    async def start_session(self, user_id: int, game_type: str, stage: int | None) -> str:
        _check_stage(game_type, stage)
        return self._sessions.create(
            GameSession(user_id=user_id, game_type=game_type, stage=stage, started_at=time.time())
        )

    async def save_score(self, user_id: int, payload: ScoreSaveSchema) -> None:
        _check_stage(payload.game_type, payload.stage)
        session = self._sessions.consume(payload.session_id)
        score = checked_score(session, user_id, payload, time.time())
        await self._repository.save_score(
            ScoreSaveCommand(
                user_id=user_id,
                game_type=payload.game_type,
                stage=payload.stage,
                score=score,
                hints_used=payload.hints_used,
            )
        )

    async def leaderboard(
        self, *, game_type: str, stage: int | None, limit: int, me_user_id: int | None
    ) -> LeaderboardDto:
        if game_type not in ("chosung", "memory"):
            raise GamesError("알 수 없는 게임입니다.", status_code=400)
        # 2026-08-13: memory 리더보드는 stage 무시 → 통합. stage 파라미터가 와도
        # 그냥 넘김(하위 호환).
        return await self._repository.leaderboard(
            game_type=game_type, stage=stage, limit=limit, me_user_id=me_user_id
        )
