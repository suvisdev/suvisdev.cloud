"""미니게임 Input Port."""

from __future__ import annotations

from abc import ABC, abstractmethod

from mova.adapter.inbound.api.schemas.games_schema import ScoreSaveSchema
from mova.app.dtos.games_dto import ChosungQuestionDto, LeaderboardDto, MemoryDeckDto


class GamesUseCase(ABC):
    @abstractmethod
    async def next_chosung_question(
        self,
        category: str = "all",
        exclude_ids: list[int] | None = None,
        session_id: str | None = None,
    ) -> ChosungQuestionDto:
        """다음 초성 문제. category: 'all' | 'kr' | 'foreign'.
        exclude_ids: 이번 게임 세션 중 이미 나온 movie.id 배제(중복 방지).
        session_id: 타임어택 세션이면 낸 문제 수를 센다(점수 상한)."""

    @abstractmethod
    async def memory_deck(self, stage: int) -> MemoryDeckDto:
        """카드 뒤집기 N단계 카드 세트."""

    @abstractmethod
    async def start_session(self, user_id: int, game_type: str, stage: int | None) -> str:
        """점수 저장에 쓸 1회용 게임 세션 발급."""

    @abstractmethod
    async def save_score(self, user_id: int, payload: ScoreSaveSchema) -> None:
        """스코어 저장(로그인 유저만, 세션 1회 소모)."""

    @abstractmethod
    async def leaderboard(
        self, *, game_type: str, stage: int | None, limit: int, me_user_id: int | None
    ) -> LeaderboardDto:
        """리더보드 조회."""
