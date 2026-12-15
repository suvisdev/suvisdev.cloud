"""공개(무인증) LLM 엔드포인트의 IP별 요청 제한 — 최근 60초에 20회, Redis에 센다.

2026-11-13: ontology·mova에 복사본으로 있던 프로세스 메모리 카운터를 합쳤다. 메모리 카운터는 main 머지마다
CD가 backend를 다시 띄울 때 0이 됐다. Redis는 별도 컨테이너라 재시작과 무관하다.
최근 60초 슬라이딩 로그(ZSET)를 Lua로 원자 처리한다 — 고정 창이면 창 경계 2초에 두 배(40회)가 통과한다.
Redis가 응답하지 않으면 그 엔드포인트만 503으로 막는다(비용 방어가 목적이라 열어 두지 않는다).
"""

from __future__ import annotations

import hmac
import logging
import os
import time
import uuid

import redis
from fastapi import HTTPException, Request

logger = logging.getLogger(__name__)

# 허용이면 0, 초과면 다시 시도할 수 있을 때까지 남은 초(올림, 최소 1)
_SLIDING_LOG = """
local key, now, window, limit = KEYS[1], tonumber(ARGV[1]), tonumber(ARGV[2]), tonumber(ARGV[3])
redis.call('ZREMRANGEBYSCORE', key, '-inf', now - window)
if redis.call('ZCARD', key) >= limit then
  local oldest = tonumber(redis.call('ZRANGE', key, 0, 0, 'WITHSCORES')[2])
  return math.max(1, math.ceil(oldest + window - now))
end
redis.call('ZADD', key, now, ARGV[4])
redis.call('EXPIRE', key, window + 1)
return 0
"""


# 두 키를 함께: 어느 한쪽이라도 차 있으면 아무것도 기록하지 않고 1, 아니면 둘 다 기록하고 0
_SLIDING_LOG_PAIR = """
local now = tonumber(ARGV[1])
local w1, l1, w2, l2 = tonumber(ARGV[2]), tonumber(ARGV[3]), tonumber(ARGV[4]), tonumber(ARGV[5])
redis.call('ZREMRANGEBYSCORE', KEYS[1], '-inf', now - w1)
redis.call('ZREMRANGEBYSCORE', KEYS[2], '-inf', now - w2)
if redis.call('ZCARD', KEYS[1]) >= l1 or redis.call('ZCARD', KEYS[2]) >= l2 then
  return 1
end
redis.call('ZADD', KEYS[1], now, ARGV[6])
redis.call('ZADD', KEYS[2], now, ARGV[6])
redis.call('EXPIRE', KEYS[1], w1 + 1)
redis.call('EXPIRE', KEYS[2], w2 + 1)
return 0
"""


def from_bff(request: Request) -> bool:
    """우리 BFF(Vercel)가 공유 비밀값을 붙여 보낸 요청인가 — 비밀값이 설정돼 있고 맞을 때만 True."""
    secret = os.getenv("BFF_SHARED_SECRET", "")
    # 바이트로 비교 — str 비교는 비ASCII 헤더 값에서 TypeError(500)를 낸다.
    given = request.headers.get("x-bff-secret", "").encode()
    return bool(secret) and hmac.compare_digest(given, secret.encode())


def client_ip(request: Request) -> str:
    # 브라우저 요청은 Vercel BFF를 거쳐 와서 CF-Connecting-IP가 Vercel IP다. BFF가 공유 비밀값과 함께 넘긴
    # 원 IP(X-Client-IP — Vercel이 덮어쓰는 X-Forwarded-For의 첫 요소)만 믿는다. 비밀값이 없으면(미설정) 무시.
    relayed = request.headers.get("x-client-ip", "").strip()
    if relayed and from_bff(request):
        return relayed
    # Cloudflare(cloudflared) 뒤에서는 CF-Connecting-IP가 신뢰 가능한 원 IP다(터널 외 경로 없음, 11-13 확인).
    # X-Forwarded-For의 "첫" 요소는 클라이언트가 위조할 수 있어(요청마다 난수 → 제한 우회, 2026-09-11 리뷰)
    # 가장 가까운 프록시가 기록한 마지막 요소를 쓴다.
    cf_ip = request.headers.get("cf-connecting-ip", "").strip()
    if cf_ip:
        return cf_ip
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[-1].strip()
    return request.client.host if request.client else "unknown"


class RateLimit:
    """FastAPI 의존성. scope마다 따로 센다 — 홈 채팅과 mova 채팅은 각자 20회다."""

    def __init__(
        self,
        scope: str,
        *,
        max_requests: int = 20,
        window_seconds: int = 60,
        redis_url: str | None = None,
    ) -> None:
        self._scope = scope
        self._max = max_requests
        self._window = window_seconds
        self._redis_url = redis_url
        self._client: redis.Redis | None = None

    def _connect(self) -> redis.Redis:
        # 클라이언트는 첫 요청 때 만든다 — 라우터 모듈은 main이 .env를 읽기(reload_env) 전에 import돼서,
        # 만들 때 REDIS_URL을 읽으면 .env에만 있는 값을 놓치고 localhost에 고정된다(12-08 Codex).
        if self._client is None:
            self._client = redis.from_url(
                self._redis_url or os.getenv("REDIS_URL") or "redis://localhost:6379/0",
                socket_timeout=0.5,
                socket_connect_timeout=0.5,
            )
        return self._client

    def __call__(self, request: Request) -> None:
        self.check(client_ip(request))

    def check_with(self, subject: str, other: RateLimit, other_subject: str) -> None:
        """두 한도를 한 번에 — 둘 다 여유가 있을 때만 둘 다 센다(Redis 원자 연산). 한쪽에서 거절된 요청이
        다른 쪽 한도를 쓰지 않는다. 초과면 429, Redis 장애면 503."""
        keys = [f"ratelimit:{self._scope}:{subject}", f"ratelimit:{other._scope}:{other_subject}"]
        try:
            full = int(
                self._connect().eval(
                    _SLIDING_LOG_PAIR,
                    2,
                    *keys,
                    time.time(),
                    self._window,
                    self._max,
                    other._window,
                    other._max,
                    uuid.uuid4().hex,
                )
            )
        except redis.RedisError as e:
            logger.warning("[rate-limit] Redis 응답 없음 — %s 요청을 막는다: %s", self._scope, e)
            raise HTTPException(status_code=503, detail="잠시 후 다시 시도하세요.") from None
        if full:
            raise HTTPException(
                status_code=429, detail="요청이 너무 많습니다. 잠시 후 다시 시도하세요."
            )

    def check(self, subject: str) -> None:
        """IP가 아닌 것(방문자 ID·전체 등)으로 셀 때 직접 부른다. 초과면 429, Redis 장애면 503."""
        key = f"ratelimit:{self._scope}:{subject}"
        try:
            retry_after = int(
                self._connect().eval(
                    _SLIDING_LOG, 1, key, time.time(), self._window, self._max, uuid.uuid4().hex
                )
            )
        except redis.RedisError as e:
            logger.warning("[rate-limit] Redis 응답 없음 — %s 요청을 막는다: %s", self._scope, e)
            raise HTTPException(status_code=503, detail="잠시 후 다시 시도하세요.") from None
        if retry_after:
            raise HTTPException(
                status_code=429,
                detail="요청이 너무 많습니다. 잠시 후 다시 시도하세요.",
                headers={"Retry-After": str(retry_after)},
            )
