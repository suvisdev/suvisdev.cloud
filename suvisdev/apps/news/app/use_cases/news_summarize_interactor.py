"""한국어 제목·요약 한 주기 — 수집 뒤에 이어서 돈다(노트북 스케줄러).

영어 글은 제목을 옮기고 요약하고, 한국어 글은 요약만 한다(domain/ko_summary.py). AI 섹션이 먼저다 —
목적이 AI 기술 공부라서(11-05). 모델 서버가 안 되면 그 주기는 바로 멈춘다 — 실패 횟수를 세지 않으니
노트북이 다시 켜지면 그대로 이어진다. 모델 출력이 틀린 글만 실패를 세고 MAX_TRIES 번이면 더 시도하지 않는다.
영상 묶음은 자막이 있으면 자막으로 핵심 인사이트를 만들고, 없으면 설명글을 보통 글처럼 요약한다(12-17).
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta

from news.app.dtos.news_dtos import SummaryReport, SummaryTarget
from news.app.ports.input.news_use_cases import NewsSummarizeUseCase
from news.app.ports.output.news_repository import NewsRepositoryPort
from news.app.ports.output.news_source_ports import TranscriptPort, TranscriptUnavailableError
from news.app.ports.output.news_summarizer_port import (
    ArticleSummarizerPort,
    SummarizerUnavailableError,
)
from news.domain.ko_summary import KoSummary
from news.domain.sections import VIDEO_GROUP

logger = logging.getLogger(__name__)

MAX_TRIES = 3
# 경제 글은 하루 약 6,300건 들어와 요약(주기당 80건)이 영영 못 따라간다 — 밀린 글이 10만 건을 넘어 7.8B 가
# 30분마다 GPU 에 올라 채팅 모델을 밀어냈다(2026-12-04). 경제는 하루 안에 모은 최신 글만 주기당 이만큼 요약한다.
ECONOMY_PER_RUN = 20
ECONOMY_WINDOW = timedelta(days=1)
# 자막은 한 주기에 이만큼만 — 첫 수집에서 28건을 한꺼번에 요청해 유튜브가 IP를 막았다(12-17)
TRANSCRIPTS_PER_RUN = 3
# 자막을 이만큼 기다려도 못 받은 영상은 설명글로 요약한다(막힘이 길어져도 메일에서 영영 빠지지 않게)
TRANSCRIPT_WAIT = timedelta(days=1)


class _SkipError(Exception):
    """이번 주기엔 건너뛰고 다음 주기에 다시 — 실패로 세지 않는다."""


class NewsSummarizeInteractor(NewsSummarizeUseCase):
    def __init__(
        self,
        repository: NewsRepositoryPort,
        summarizer: ArticleSummarizerPort,
        transcripts: TranscriptPort | None = None,
    ) -> None:
        self._repository = repository
        self._summarizer = summarizer
        self._transcripts = transcripts
        self._transcript_budget = TRANSCRIPTS_PER_RUN

    async def summarize_pending(self, limit: int) -> SummaryReport:
        report = SummaryReport(model=self._summarizer.model_name)
        self._transcript_budget = TRANSCRIPTS_PER_RUN
        targets = await self._repository.pending_summaries(
            limit=limit,
            max_tries=MAX_TRIES,
            economy_limit=ECONOMY_PER_RUN,
            economy_since=datetime.now(UTC) - ECONOMY_WINDOW,
        )
        for target in targets:
            try:
                result = await self._summarize(target)
            except _SkipError:
                continue
            except SummarizerUnavailableError as e:
                logger.warning("[news] 요약 모델 응답 없음 — 이번 주기 멈춤: %s", e)
                report.unavailable = True
                break
            if result is None:
                await self._repository.mark_summary_failed(target.id)
                report.failed += 1
                continue
            await self._repository.save_summary(target.id, result, report.model)
            report.done += 1
        return report

    async def _summarize(self, target: SummaryTarget) -> KoSummary | None:
        if target.group == VIDEO_GROUP and self._transcripts is not None:
            transcript = await self._transcript(self._transcripts, target)
            if transcript:
                return await self._summarizer.summarize_video(target, transcript)
        return await self._summarizer.summarize(target)

    async def _transcript(self, transcripts: TranscriptPort, target: SummaryTarget) -> str | None:
        """자막 글, 자막이 없으면 None(설명글로 요약). 지금 못 받으면 하루까지는 건너뛰고(_SkipError) 그 뒤엔 None."""
        waited_out = (
            target.fetched_at is not None
            and datetime.now(UTC) - target.fetched_at > TRANSCRIPT_WAIT
        )
        if self._transcript_budget <= 0:
            if waited_out:
                return None
            raise _SkipError
        self._transcript_budget -= 1
        try:
            return await transcripts.fetch(target.url)
        except TranscriptUnavailableError as e:
            logger.warning("[news] 자막 지금 못 받음 — 이번 주기 자막 멈춤: %s", e)
            self._transcript_budget = 0  # 막혔으면 같은 주기에 더 두드리지 않는다
            if waited_out:
                return None
            raise _SkipError from None
