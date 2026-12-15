"""방문자 사건 정리 — 90일 지난 것과 탈퇴한 회원의 것. lifespan 백그라운드 루프, 1시간마다(파드가 뜰 때도 한 번).
탈퇴 기록을 오래 두지 않으려고 1시간이다(FK CASCADE를 못 거는 이유는 visitor_event_orm).

기동 때 DB 연결 확인이 실패해도 띄운다(main) — 실패하면 10분 뒤 다시 해서, DB가 돌아오면 재시작 없이 정리한다."""

from __future__ import annotations

import asyncio
import logging

from analytics.dependencies.visitor_provider import purge_visitor_events_once

logger = logging.getLogger(__name__)

PURGE_INTERVAL_SECONDS = 60 * 60
RETRY_SECONDS = 10 * 60


async def run_visitor_event_purge_scheduler() -> None:
    while True:
        try:
            deleted = await purge_visitor_events_once()
            if deleted:
                logger.info("[analytics] 방문자 사건 %d건 삭제(90일·탈퇴)", deleted)
            wait = PURGE_INTERVAL_SECONDS
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("[analytics] 방문자 사건 정리 실패 — 10분 뒤 다시")
            wait = RETRY_SECONDS
        await asyncio.sleep(wait)
