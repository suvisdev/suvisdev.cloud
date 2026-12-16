from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime

from analytics.app.dtos.visitor_event_dto import VisitorEventRecordDto, VisitorEventRowDto


class VisitorEventRepository(ABC):
    @abstractmethod
    async def add_events(self, events: list[VisitorEventRecordDto]) -> None: ...

    @abstractmethod
    async def recent_events(
        self,
        *,
        limit: int,
        visitor_id: str | None = None,
        user_id: int | None = None,
        members_only: bool = False,
        source: str | None = None,
        exclude_source: str | None = None,
    ) -> list[VisitorEventRowDto]:
        """최신순. user_id를 주면 그 계정 것만, visitor_id를 주면 그 브라우저의 익명 기록만,
        members_only면 회원 기록만(익명 허위 기록이 많아도 회원 기록은 묻히지 않게).
        source면 그 출처(IP 지문) 것만, exclude_source면 그 출처를 뺀 것(지문 없는 기록은 남김)."""
        ...

    @abstractmethod
    async def touch_presence(self, user_id: int, at: datetime) -> None:
        """로그인 회원의 heartbeat 시각을 남긴다(계정당 1행, 덮어씀)."""
        ...

    @abstractmethod
    async def accounts_last_seen(self) -> list[tuple[int, str, str, datetime | None]]:
        """가입 계정 전부 (user_id, username, nickname, 마지막 사건·heartbeat 중 늦은 시각 또는 None)."""
        ...

    @abstractmethod
    async def account_exists(self, user_id: int) -> bool:
        """가입 계정(users)에 아직 있는가 — 탈퇴한 뒤 남은 토큰으로 기록이 다시 생기지 않게."""
        ...

    @abstractmethod
    async def delete_withdrawn(self) -> int:
        """users에 없는(탈퇴한) 회원의 사건·heartbeat를 지우고 지운 사건 수를 준다."""
        ...

    @abstractmethod
    async def delete_before(self, cutoff: datetime) -> int:
        """cutoff보다 오래된 사건과 heartbeat를 지우고 지운 사건 수를 준다."""
        ...
