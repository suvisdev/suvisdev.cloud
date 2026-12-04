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
    calls = []

    async def after_cycle():
        calls.append(1)
        raise RuntimeError("모델 서버 없음")

    with pytest.raises(asyncio.CancelledError):
        await sched.run_news_collect_scheduler(after_cycle=after_cycle)
    assert len(calls) == 2  # 두 주기 모두 불렀다
