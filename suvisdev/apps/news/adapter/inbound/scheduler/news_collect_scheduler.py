"""뉴스 수집 스케줄러 — lifespan 백그라운드 루프 (기본 30분 주기).

노트북에서만 켠다(`ENABLE_NEWS_SCHEDULER=true`). 집컴 예비 서버까지 돌면 같은 기사를 두 번 모으고
검색 API 하루 한도(25,000회)를 두 배로 쓴다. 기본값은 꺼짐 — 머지만으로는 아무것도 수집하지 않는다.
"""

from __future__ import annotations

import asyncio
import logging
import os
from collections.abc import Awaitable, Callable

from news.dependencies.news_provider import (
    run_collect_once,
    run_digest_once,
    run_hot_once,
    run_summarize_once,
    start_llm_cycle,
)

logger = logging.getLogger(__name__)

NEWS_COLLECT_INTERVAL_SECONDS = max(300, int(os.getenv("NEWS_COLLECT_INTERVAL_SECONDS", "1800")))
# 수집 뒤 한국어 제목·요약을 몇 건까지 할지. 노트북 EXAONE 7.8B 글당 약 3초 → 80건이면 4분 남짓(11-05 실측 기준).
# 30분 주기면 하루 3,840건까지 — 하루 수집량(약 1,000건)과 첫 적재분을 넉넉히 따라간다. 0 이면 요약하지 않는다.
NEWS_SUMMARY_BATCH = max(0, int(os.getenv("NEWS_SUMMARY_BATCH", "80")))


def news_scheduler_enabled() -> bool:
    return os.getenv("ENABLE_NEWS_SCHEDULER", "false").strip().lower() in ("true", "1", "yes")


async def run_news_collect_scheduler(
    after_cycle: Callable[[], Awaitable[None]] | None = None,
) -> None:
    """after_cycle: 주기가 끝날 때마다 부른다. main 이 mova 채팅 모델 다시 올리기를 넘긴다 — 요약에 쓴
    7.8B 가 8GB GPU 에서 그 모델을 밀어내 다음 채팅이 적재 4초를 떠안았다(2026-12-04). 앱끼리 import 하지
    않으려고 주입한다. 7.8B 를 썼는지 따지지 않는다: 이미 올라 있으면 ollama 는 아무것도 다시 올리지 않고
    (실측 0.000초, 다른 모델도 그대로), 내려가 있으면 다음 채팅이 어차피 올릴 모델이라 미리 올려도 손해가 없다.
    '썼는지' 판정은 시간 초과·후보 0건 같은 경우마다 빗나갔다(Codex 2·3차).
    우선순위: mova 이해 모델은 상주가 원칙이고(OLLAMA_KEEP_ALIVE=-1m, CLAUDE.md VRAM 절), 홈 AI 채팅의 7.8B 는
    요청 때 올렸다 5분 뒤 내리는 모델이라 올라올 때마다 어차피 2.4B 를 밀어낸다. 둘이 겹치면 상주 모델을 지킨다."""
    loop = asyncio.get_running_loop()
    while True:
        started = loop.time()
        start_llm_cycle()  # 요약·메일의 여유 메모리 대기 예산(주기당 9분)을 새로 연다
        try:
            report = await run_collect_once()
            logger.info(
                "[news] 수집 완료 | 탭 %d · RSS %d · 받음 %d · 무관 %d · 새 기사 %d · 판정 %d %s · 오류 %d",
                report.topics,
                report.feeds,
                report.fetched,
                report.irrelevant,
                report.new_articles,
                report.judged,
                report.verdicts,
                len(report.errors),
            )
            for err in report.errors:
                logger.warning("[news] %s", err)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("[news] 수집 주기 실패 — 다음 주기에 다시 시도")
        try:
            hot = await run_hot_once()  # 요약보다 먼저 — 새 화제 글이 이번 주기에 요약되게
            logger.info("[news] 화제 수치 | %s · 오류 %d", hot.fetched, len(hot.errors))
            for err in hot.errors:
                logger.warning("[news] %s", err)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("[news] 화제 수치 갱신 실패 — 다음 주기에 다시 시도")
        if NEWS_SUMMARY_BATCH:
            try:
                summary = await run_summarize_once(NEWS_SUMMARY_BATCH)
                logger.info(
                    "[news] 한국어 요약 | 완료 %d · 실패 %d · 모델 응답 없음 %s · %s",
                    summary.done,
                    summary.failed,
                    summary.unavailable,
                    summary.model,
                )
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.exception("[news] 요약 주기 실패 — 다음 주기에 다시 시도")
        try:  # 요약 뒤라 GPU 가 겹치지 않고, 노트북이 7시에 꺼져 있었으면 켜진 뒤 첫 주기에 보낸다
            digest = await run_digest_once()
            if digest is not None and digest.status not in ("not_due", "skipped"):
                logger.info(
                    "[news] 아침 메일 | %s · 후보 %d · 기술 %d · 보냄 %d",
                    digest.status,
                    digest.candidates,
                    digest.tech,
                    digest.sent,
                )
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("[news] 아침 메일 실패 — 다음 주기에 다시 시도")
        if after_cycle is not None:
            try:
                await after_cycle()
            except asyncio.CancelledError:
                raise
            except Exception as e:
                logger.warning("[news] 주기 뒤 작업 실패: %s", e)
        # 주기 시작 기준으로 잔다 — 요약이 여유 메모리를 기다려도(llm/host_memory.py, 한 주기 최대 9분) 기본 30분
        # 주기에서는 다음 수집 시각이 밀리지 않는다(예전엔 주기 실행 시간 + 30분이었다). 수집·요약·메일을 한 루프에서
        # 차례로 돌려야 메일이 요약까지 끝난 기사를 본다 — 루프를 나누면 그 순서를 잠금으로 다시 맞춰야 한다(12-07 시도·철회).
        # 주기가 간격보다 길어져도(짧은 간격 설정 + 메모리 대기) 최소 1분은 쉰다
        await asyncio.sleep(max(60.0, NEWS_COLLECT_INTERVAL_SECONDS - (loop.time() - started)))
