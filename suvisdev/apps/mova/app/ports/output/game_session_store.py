"""미니게임 세션 Output Port — 서버가 발급한 1회용 게임 세션(점수 저장의 근거)."""

from __future__ import annotations

from abc import ABC, abstractmethod

from mova.app.dtos.games_dto import GameSession


class GameSessionStorePort(ABC):
    @abstractmethod
    def create(self, session: GameSession) -> str:
        """세션을 저장하고 추측할 수 없는 id를 돌려준다. 저장소 장애면 GamesError(503)."""

    @abstractmethod
    def count_served(self, session_id: str, *, started_after: float) -> None:
        """살아 있는 chosung 세션이고 started_after 이후 시작됐으면 낸 문제 수 +1(원자적). 실패는 조용히 넘긴다."""

    @abstractmethod
    def consume(self, session_id: str) -> GameSession | None:
        """세션을 꺼내며 지운다(원자적) — 세션 하나로 점수는 한 번만. 없으면 None, 저장소 장애면 GamesError(503)."""
