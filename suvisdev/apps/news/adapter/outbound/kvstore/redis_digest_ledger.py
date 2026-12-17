"""아침 메일 하루 한 통 기록(Redis). 발송이 MAX_TRIES 번 실패하면 그날은 멈춘다(틀린 비밀번호로 온종일 분류하지 않게).
분류 모델 장애는 세지 않는다 — 발송을 시도하지도 않았으니 모델이 돌아오면 그날 메일을 보낸다.

잠금은 분류·발송 시간(수 분)을 넉넉히 덮고 다음 수집 주기(30분) 전에 풀린다. 모델 장애·메모리 부족·발송 실패로 물러날
때는 release 로 바로 풀어 다음 주기가 기다리지 않게 한다(2026-12-07). 메일 단계는 여유 메모리를 기다리지 않아(llm/host_memory.py)
실행 시간이 늘지 않는다.
begin 의 확인(보냄·실패 횟수)과 잠금 획득은 Lua 스크립트 하나로 원자적이다 — 배포 중 두 파드가 겹쳐도 한도를 넘지 않는다.
Redis 가 안 되면 예외가 그대로 올라간다 — 기록 없이 보내면 주기마다 중복 발송되기 때문이다.
발송 직전에 '보내는 중'(sending)을 먼저 남긴다(12-16) — 보낸 뒤 '보냄' 기록이 실패해도 begin 이 다시 열지 않는다.
대신 표시와 발송 사이에 프로세스가 죽으면 그날 메일은 빠진다(두 번 보내기보다 한 번 빠지는 쪽을 고름).
"""

from __future__ import annotations

from datetime import date
from uuid import uuid4

import redis

from news.app.ports.output.news_digest_ports import DigestDayStatus, DigestLedgerPort

MAX_TRIES = 3
_LOCK_S = 15 * 60
_KEEP_S = 3 * 24 * 3600
# 안 보냈고 실패가 한도 아래일 때만 잠근다. KEYS: 보냄·실패·잠금, ARGV: 한도·토큰·잠금 초
_BEGIN = (
    'if redis.call("exists", KEYS[1]) == 1 then return 0 end '
    'if tonumber(redis.call("get", KEYS[2]) or "0") >= tonumber(ARGV[1]) then return 0 end '
    'if redis.call("set", KEYS[3], ARGV[2], "NX", "EX", ARGV[3]) then return 1 end return 0'
)
# 내 잠금일 때만 연장한다 — 분류·풀이가 길어 만료된 뒤 다른 실행이 잡았으면 보내지 않는다
_KEEP_IF_MINE = 'if redis.call("get", KEYS[1]) == ARGV[1] then return redis.call("expire", KEYS[1], ARGV[2]) end return 0'
# 내 잠금일 때만 지운다 — 잠금이 만료된 뒤 다른 실행이 잡은 잠금을 지우면 두 실행이 겹쳐 같은 메일이 두 번 나간다
_RELEASE_IF_MINE = (
    'if redis.call("get", KEYS[1]) == ARGV[1] then return redis.call("del", KEYS[1]) end return 0'
)


class RedisDigestLedger(DigestLedgerPort):
    def __init__(self, client: redis.Redis) -> None:
        self._client = client
        self._token = uuid4().hex  # 실행마다 새로 만든다(news_provider.build_digest_use_case)

    def begin(self, day: date) -> bool:
        key = f"news:digest:{day.isoformat()}"
        keys = (key, f"{key}:failures", f"{key}:lock")
        return bool(self._client.eval(_BEGIN, 3, *keys, MAX_TRIES, self._token, _LOCK_S))

    def record_failure(self, day: date) -> None:
        key = f"news:digest:{day.isoformat()}:failures"
        self._client.incr(key)
        self._client.expire(key, _KEEP_S)

    def keep(self, day: date) -> bool:
        key = f"news:digest:{day.isoformat()}:lock"
        return bool(self._client.eval(_KEEP_IF_MINE, 1, key, self._token, _LOCK_S))

    def release(self, day: date) -> None:
        self._client.eval(_RELEASE_IF_MINE, 1, f"news:digest:{day.isoformat()}:lock", self._token)

    def mark_sending(self, day: date) -> None:
        self._client.set(f"news:digest:{day.isoformat()}", "sending", ex=_KEEP_S)

    def unmark_sending(self, day: date) -> None:
        self._client.delete(f"news:digest:{day.isoformat()}")

    def finish(self, day: date) -> None:
        self._client.set(f"news:digest:{day.isoformat()}", "sent", ex=_KEEP_S)

    def day_status(self, day: date) -> DigestDayStatus:
        key = f"news:digest:{day.isoformat()}"
        failures = int(self._client.get(f"{key}:failures") or 0)
        state = self._client.get(key)  # decode_responses=True 라 str(sent·sending) 또는 None
        return DigestDayStatus(
            state=state if isinstance(state, str) else None,
            failures=failures,
            gave_up=failures >= MAX_TRIES,
        )
