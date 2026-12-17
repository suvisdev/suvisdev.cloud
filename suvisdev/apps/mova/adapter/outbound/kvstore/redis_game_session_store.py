"""미니게임 세션 저장소(Redis 해시). 키는 2시간 뒤 사라진다.

클라이언트는 첫 사용 때 만든다 — 모듈 import가 .env 읽기보다 먼저라 REDIS_URL을 놓치지 않게(rate_limit.py와 같은 이유).
"""

from __future__ import annotations

import logging
import os
import secrets
from typing import cast

import redis
from redis.typing import EncodableT, FieldT

from mova.app.dtos.games_dto import GameSession
from mova.app.ports.output.game_session_store import GameSessionStorePort
from mova.app.ports.output.games_errors import GamesError

logger = logging.getLogger(__name__)

_TTL_S = 2 * 3600
# chosung이고 시작 시각이 ARGV[1] 이후일 때만 +1
_SERVE = (
    'if redis.call("hget", KEYS[1], "game_type") == "chosung" '
    'and tonumber(redis.call("hget", KEYS[1], "started_at")) >= tonumber(ARGV[1]) '
    'then return redis.call("hincrby", KEYS[1], "served", 1) end return 0'
)
# 읽고 지우기를 한 번에 — 같은 세션으로 두 번 저장 못 하게
_CONSUME = 'local v = redis.call("hgetall", KEYS[1]) redis.call("del", KEYS[1]) return v'


def _key(session_id: str) -> str:
    return f"mova:game-session:{session_id}"


class RedisGameSessionStore(GameSessionStorePort):
    def __init__(self) -> None:
        self._client: redis.Redis | None = None

    def _connect(self) -> redis.Redis:
        if self._client is None:
            self._client = redis.from_url(
                os.getenv("REDIS_URL") or "redis://localhost:6379/0",
                socket_timeout=0.5,
                socket_connect_timeout=0.5,
                decode_responses=True,
            )
        return self._client

    def create(self, session: GameSession) -> str:
        session_id = secrets.token_urlsafe(24)
        fields: dict[FieldT, EncodableT] = {
            "user_id": session.user_id,
            "game_type": session.game_type,
            "stage": "" if session.stage is None else session.stage,
            "started_at": session.started_at,
            "served": session.served,
        }
        try:
            pipe = self._connect().pipeline()
            pipe.hset(_key(session_id), mapping=fields)
            pipe.expire(_key(session_id), _TTL_S)
            pipe.execute()
        except redis.RedisError as e:
            logger.warning("[games] 세션 저장 실패: %s", e)
            raise GamesError("잠시 후 다시 시도하세요.", status_code=503) from None
        return session_id

    def count_served(self, session_id: str, *, started_after: float) -> None:
        try:
            self._connect().eval(_SERVE, 1, _key(session_id), started_after)
        except redis.RedisError as e:
            logger.warning("[games] 문제 수 기록 실패: %s", e)

    def consume(self, session_id: str) -> GameSession | None:
        try:
            raw = cast("list[str]", self._connect().eval(_CONSUME, 1, _key(session_id)))
        except redis.RedisError as e:
            logger.warning("[games] 세션 읽기 실패: %s", e)
            raise GamesError("잠시 후 다시 시도하세요.", status_code=503) from None
        if not raw:
            return None
        v = dict(zip(raw[::2], raw[1::2], strict=True))
        return GameSession(
            user_id=int(v["user_id"]),
            game_type=v["game_type"],
            stage=int(v["stage"]) if v["stage"] else None,
            started_at=float(v["started_at"]),
            served=int(v["served"]),
        )
