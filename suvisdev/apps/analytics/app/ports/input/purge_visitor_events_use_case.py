from __future__ import annotations

from abc import ABC, abstractmethod


class PurgeVisitorEventsUseCase(ABC):
    @abstractmethod
    async def purge_expired(self) -> int:
        """보관 기간(90일)이 지난 사건을 지우고 지운 수를 준다."""
        ...

    @abstractmethod
    async def purge_withdrawn(self) -> int:
        """탈퇴한 회원의 사건을 지우고 지운 수를 준다(계정 DB를 읽는다)."""
        ...
