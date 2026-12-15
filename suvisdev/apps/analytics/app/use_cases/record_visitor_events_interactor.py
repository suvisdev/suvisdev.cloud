from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime, timedelta

from shared.user_agent import is_bot_user_agent

from analytics.app.dtos.visitor_event_dto import VisitorEventInputDto, VisitorEventRecordDto
from analytics.app.ports.input.record_visitor_events_use_case import RecordVisitorEventsUseCase
from analytics.app.ports.output.visitor_event_repository import VisitorEventRepository

logger = logging.getLogger(__name__)

ALLOWED_ACTIONS = frozenset({"page_view", "click"})
MAX_EVENTS_PER_REQUEST = 20
_MAX_PATH = 300
# 브라우저 시각은 이만큼 과거까지만 믿는다 — 순서를 맞추는 용도라 짧게, 미래·더 먼 과거는 범위 끝으로 자른다
_CLIENT_CLOCK_WINDOW = timedelta(seconds=60)
_MAX_LABEL = 60


def is_recordable(action: str, path: str) -> bool:
    """저장할 사건인지 — 요청 제한(라우터)도 같은 판정을 쓴다. 관리자 화면은 화면에서 추적기를 끄지만
    API를 직접 불러도 남지 않게 여기서도 뺀다."""
    if action not in ALLOWED_ACTIONS or not path.startswith("/"):
        return False
    return path != "/admin" and not path.startswith("/admin/")


def _clean_label(label: str | None) -> str | None:
    text = " ".join((label or "").replace("\x00", "").split())[:_MAX_LABEL]
    return text or None


class RecordVisitorEventsInteractor(RecordVisitorEventsUseCase):
    def __init__(self, *, repository: VisitorEventRepository) -> None:
        self._repository = repository

    async def record(
        self,
        visitor_id: str,
        user_id: int | None,
        events: list[VisitorEventInputDto],
        user_agent: str | None = None,
        source: str | None = None,
    ) -> int:
        try:
            # 중괄호·대문자·하이픈 없는 표기도 UUID로 통과하므로 36자 표준형으로 바꿔 저장한다(칸이 String(36)).
            visitor_id = str(uuid.UUID(visitor_id))
        except (ValueError, AttributeError, TypeError):
            logger.warning("[RecordVisitorEventsInteractor] 유효하지 않은 visitor_id 무시")
            return 0
        # 봇은 방문자 수에서도 빼는데(record_visit_interactor) 행동 기록은 아예 남기지 않는다 — 볼 이유가 없다.
        # 관리자(JWT sub 음수 = admins.id)도 남기지 않는다 — /admin처럼 운영자 트래픽이고, user_id는 users.id다.
        if is_bot_user_agent(user_agent) or (user_id is not None and user_id < 0):
            return 0
        now = datetime.now(UTC)
        records = [
            VisitorEventRecordDto(
                visitor_id=visitor_id,
                user_id=user_id,
                occurred_at=_occurred_at(e.at_ms, now),
                action=e.action,
                path=e.path.replace("\x00", "")[:_MAX_PATH],  # PostgreSQL TEXT는 NUL을 못 담는다
                label=_clean_label(e.label) if e.action == "click" else None,
                source=source,
            )
            for e in events[:MAX_EVENTS_PER_REQUEST]
            if is_recordable(e.action, e.path)
        ]
        # 토큰이 아직 유효해도 다른 브라우저에서 탈퇴했으면 남기지 않는다 — 정리 루프가 지워도 다음 요청이 다시 만든다.
        # 저장할 사건이 있을 때만 조회한다 — 요청 제한이 세지 않는 버릴 사건으로 DB 를 두드리지 못하게
        if records and user_id is not None and not await self._repository.account_exists(user_id):
            return 0
        if records:
            await self._repository.add_events(records)
        return len(records)

    async def heartbeat(self, user_id: int | None, user_agent: str | None = None) -> None:
        # 사건 기록과 같은 기준 — 익명은 계정이 없고, 관리자(음수 sub)·봇은 남기지 않는다.
        if user_id is None or user_id < 0 or is_bot_user_agent(user_agent):
            return
        if not await self._repository.account_exists(user_id):  # 탈퇴한 계정의 남은 토큰
            return
        await self._repository.touch_presence(user_id, datetime.now(UTC))


def _occurred_at(at_ms: int | None, now: datetime) -> datetime:
    """브라우저가 준 시각을 [now-60초, now] 안으로 자른다 — 없거나 이상하면 받은 시각."""
    if at_ms is None:
        return now
    try:
        at = datetime.fromtimestamp(at_ms / 1000, UTC)
    except (OverflowError, OSError, ValueError):
        return now
    return min(now, max(now - _CLIENT_CLOCK_WINDOW, at))
