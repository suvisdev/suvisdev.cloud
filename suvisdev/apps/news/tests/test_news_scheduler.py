import asyncio

import pytest

from news.adapter.inbound.scheduler import news_collect_scheduler as sched


@pytest.mark.asyncio
async def test_after_cycle_runs_each_cycle_even_if_steps_fail(monkeypatch):
    # 주기 끝 작업(main 이 mova 채팅 모델 다시 올리기를 넘긴다)은 앞 단계가 실패해도 돌고,
    # 자기가 실패해도 루프를 멈추지 않는다
    async def broken(*_a, **_k):
        raise RuntimeError("수집 실패")

    for name in ("run_collect_once", "run_hot_once", "run_summarize_once", "run_digest_once"):
        monkeypatch.setattr(sched, name, broken)
    sleeps = []

    async def fake_sleep(_s):
        sleeps.append(_s)
        if len(sleeps) == 2:
            raise asyncio.CancelledError

    monkeypatch.setattr(sched.asyncio, "sleep", fake_sleep)
    cycles = []
    monkeypatch.setattr(sched, "start_llm_cycle", lambda: cycles.append(1))
    calls = []

    async def after_cycle():
        calls.append(1)
        raise RuntimeError("모델 서버 없음")

    with pytest.raises(asyncio.CancelledError):
        await sched.run_news_collect_scheduler(after_cycle=after_cycle)
    assert len(calls) == 2  # 두 주기 모두 불렀다
    assert len(cycles) == 2  # 주기마다 여유 메모리 대기 예산을 새로 열었다


@pytest.mark.asyncio
async def test_next_cycle_keeps_schedule_when_cycle_takes_long(monkeypatch):
    # 요약이 여유 메모리를 기다려 주기가 10분 걸려도 다음 수집은 주기 시작 기준 — 쉬는 시간에서 그만큼 뺀다
    async def broken(*_a, **_k):
        raise RuntimeError("단계는 이 테스트와 무관")

    for name in ("run_collect_once", "run_hot_once", "run_summarize_once", "run_digest_once"):
        monkeypatch.setattr(sched, name, broken)
    clock = iter([1000.0, 1600.0])  # 주기 시작, 주기 끝

    class Loop:
        def time(self):
            return next(clock)

    monkeypatch.setattr(sched.asyncio, "get_running_loop", lambda: Loop())
    slept = []

    async def fake_sleep(s):
        slept.append(s)
        raise asyncio.CancelledError

    monkeypatch.setattr(sched.asyncio, "sleep", fake_sleep)
    with pytest.raises(asyncio.CancelledError):
        await sched.run_news_collect_scheduler()
    assert slept == [sched.NEWS_COLLECT_INTERVAL_SECONDS - 600]


@pytest.mark.asyncio
async def test_rests_at_least_a_minute_when_cycle_overruns(monkeypatch):
    # 짧은 간격 설정에서 메모리 대기로 주기가 간격을 넘겨도 쉬지 않고 바로 다시 돌지 않는다
    async def broken(*_a, **_k):
        raise RuntimeError("단계는 이 테스트와 무관")

    for name in ("run_collect_once", "run_hot_once", "run_summarize_once", "run_digest_once"):
        monkeypatch.setattr(sched, name, broken)
    clock = iter([0.0, sched.NEWS_COLLECT_INTERVAL_SECONDS + 600.0])

    class Loop:
        def time(self):
            return next(clock)

    monkeypatch.setattr(sched.asyncio, "get_running_loop", lambda: Loop())
    slept = []

    async def fake_sleep(s):
        slept.append(s)
        raise asyncio.CancelledError

    monkeypatch.setattr(sched.asyncio, "sleep", fake_sleep)
    with pytest.raises(asyncio.CancelledError):
        await sched.run_news_collect_scheduler()
    assert slept == [60.0]
