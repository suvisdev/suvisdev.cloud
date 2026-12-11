"""채팅 오케스트레이터 뼈대 — 발화를 한 번 이해하고, 사실은 앱이 확인한다(2026-12-11, 허브 공용).

mova 안에 있던 오케스트레이터(09-27)에서 어느 채팅에나 같은 순서만 꺼냈다:
  1) 이해 모델(`ChatUnderstandingPort`)이 발화를 한 번 읽는다. 실패하면 None — 앱이 기존 경로로 폴백한다.
  2) 앱의 `ChatProfile.verify`가 읽은 값을 자기 데이터로 확인해 갈래와 확정된 칸을 돌려준다.
  3) 섀도 이해 모델을 주면 같은 발화를 백그라운드로 한 번 더 읽혀 주 모델과 칸별로 비교해 기록한다.
     응답은 주 모델 결과로 이미 나가므로 사용자 지연·결과에 영향이 없다.
허브는 스포크를 import하지 않으므로(`.importlinter` hub-independence) 이 뼈대는 앱의 의도 목록·칸 형식·
데이터를 알 수 없다 — 전부 `ChatProfile`로 받는다. mova의 것은 `mova/app/use_cases/chat_profile.py`.
"""

from __future__ import annotations

import asyncio
import logging
import time
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import asdict
from typing import Any

from ontology.app.ports.output.chat_understanding_port import (
    ChatUnderstandingError,
    ChatUnderstandingPort,
)

logger = logging.getLogger(__name__)

# 백그라운드 태스크가 GC로 사라지지 않게 참조를 잡아 둔다(asyncio 문서 권고)
_shadow_tasks: set[asyncio.Task[None]] = set()


class ChatProfile[U, S](ABC):
    """앱이 오케스트레이터에 넘기는 설정 — 이해 결과(`U`)를 확인해 확정된 칸(`S`)으로 바꾼다."""

    # 섀도 비교에서 주 모델과 견줄 칸 이름(`U`의 필드)
    shadow_fields: tuple[str, ...]

    @abstractmethod
    async def verify(
        self, understanding: U, message: str, history: list[dict[str, str]], *, trace_id: str
    ) -> S: ...


class ChatOrchestrator[U, S]:
    def __init__(
        self,
        understanding: ChatUnderstandingPort[U],
        profile: ChatProfile[U, S],
        *,
        shadow: ChatUnderstandingPort[U] | None = None,
        on_shadow: Callable[[dict[str, Any]], None] | None = None,
    ) -> None:
        self._understanding = understanding
        self._profile = profile
        self._shadow = shadow
        self._on_shadow = on_shadow

    async def plan(self, message: str, history: list[dict[str, str]], *, trace_id: str) -> S | None:
        t0 = time.monotonic()
        try:
            u = await self._understanding.understand(message, history)
        except ChatUnderstandingError as e:
            logger.warning("[Orchestrator] trace=%s 이해 실패 → 결정론 경로 폴백 | %s", trace_id, e)
            self._start_shadow(message, history, None, 0.0, trace_id)
            return None
        self._start_shadow(message, history, u, time.monotonic() - t0, trace_id)
        return await self._profile.verify(u, message, history, trace_id=trace_id)

    def _start_shadow(
        self,
        message: str,
        history: list[dict[str, str]],
        primary: U | None,
        primary_s: float,
        trace_id: str,
    ) -> None:
        if self._shadow is None:
            return
        task = asyncio.create_task(self._run_shadow(message, history, primary, primary_s, trace_id))
        _shadow_tasks.add(task)
        task.add_done_callback(_shadow_tasks.discard)

    async def _run_shadow(
        self,
        message: str,
        history: list[dict[str, str]],
        primary: U | None,
        primary_s: float,
        trace_id: str,
    ) -> None:
        assert self._shadow is not None
        t0 = time.monotonic()
        shadow: U | None
        error = None
        try:
            shadow = await self._shadow.understand(message, history)
        except Exception as e:  # noqa: BLE001 — 섀도 실패는 기록만 하고 서비스엔 영향 없음
            shadow, error = None, str(e)[:200]
        p = asdict(primary) if primary else None  # type: ignore[call-overload]
        sh = asdict(shadow) if shadow else None  # type: ignore[call-overload]
        diff = [f for f in self._profile.shadow_fields if (p or {}).get(f) != (sh or {}).get(f)]
        record = {
            "trace_id": trace_id,
            "message": message,
            "history": history[-4:],
            "primary": p,
            "shadow": sh,
            "match": not diff,
            "diff": diff,
            "primary_s": round(primary_s, 2),
            "shadow_s": round(time.monotonic() - t0, 2),
            "shadow_error": error,
        }
        logger.info(
            "[OrchestratorShadow] trace=%s match=%s diff=%s primary=%s shadow=%s",
            trace_id,
            record["match"],
            ",".join(diff) or "-",
            p,
            sh if sh else error,
        )
        if self._on_shadow is not None:
            try:
                await asyncio.to_thread(self._on_shadow, record)
            except Exception:  # noqa: BLE001
                logger.warning("[OrchestratorShadow] 기록 실패", exc_info=True)
