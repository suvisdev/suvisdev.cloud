"""아침 메일 한 번 — 어제 AI 글을 분류해 기술 소식만 골라 보낸다(11-09).
영상·팟캐스트는 분류하지 않고 인사이트가 있는 것을 따로 칸에 담는다(12-17)."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, replace
from datetime import date, datetime

from news.app.dtos.news_dtos import ArticleDto
from news.app.ports.output.news_digest_ports import (
    ArticleClassifierPort,
    ArticleExplainerPort,
    ArticleJudgement,
    ArticlePageReaderPort,
    ClassifierUnavailableError,
    DigestLedgerPort,
    DigestMailerPort,
    ModelMemoryLowError,
    NightJobsPort,
    NightJobsUnavailableError,
)
from news.app.ports.output.news_repository import NewsRepositoryPort
from news.domain.digest import (
    NIGHT_JOBS_UNREADABLE,
    DigestItem,
    digest_day,
    digest_window,
    is_due,
    night_job_alert,
    render_digest,
    select_items,
    select_videos,
)
from news.domain.glossary import find_terms
from news.domain.sections import VIDEO_GROUP

logger = logging.getLogger(__name__)


class _LockLostError(Exception):
    """분류·풀이 도중 발송 잠금을 잃음(만료돼 다른 실행이 잡음) — 이 실행은 보내지 않는다."""


@dataclass(frozen=True)
class DigestReport:
    status: str  # not_due·skipped·model_unavailable·mail_failed·no_items·sent
    candidates: int = 0
    tech: int = 0
    sent: int = 0


# 대기업 적용·한국·해외 차이 글은 모델이 industry로 봐도 받는다(11-13 사용자 지시)
_ALWAYS_SEND_FOCUS = ("bigtech", "korea_global")


def _item(article: ArticleDto, judgement: ArticleJudgement) -> DigestItem:
    return DigestItem(
        title=article.title_ko or article.title,
        url=article.url,
        group=article.group,
        source=article.source_name or article.source_domain,
        summary=article.summary_ko or "",
        hot_label=article.hot_label,
        sort_at=article.sort_at,
        value=judgement.value,
        focus=judgement.focus,
        terms=find_terms(
            f"{article.title_ko or ''} {article.title} {article.summary_ko or ''} {article.summary}",
            article.section,
        ),
    )


def _video(article: ArticleDto) -> DigestItem:
    return DigestItem(
        title=article.title_ko or article.title,
        url=article.url,
        group=article.group,
        source=article.source_name or article.source_domain,
        summary=article.summary_ko or "",
        sort_at=article.sort_at,
    )


class NewsDigestInteractor:
    def __init__(
        self,
        repository: NewsRepositoryPort,
        classifier: ArticleClassifierPort,
        mailer: DigestMailerPort,
        ledger: DigestLedgerPort,
        page_reader: ArticlePageReaderPort | None = None,
        explainer: ArticleExplainerPort | None = None,
        night_jobs: NightJobsPort | None = None,
    ) -> None:
        self._repository = repository
        self._classifier = classifier
        self._mailer = mailer
        self._ledger = ledger
        self._page_reader = page_reader
        self._explainer = explainer
        self._night_jobs = night_jobs

    async def send_if_due(self, now: datetime) -> DigestReport:
        if not is_due(now):
            return DigestReport("not_due")
        day = digest_day(now)
        if not await asyncio.to_thread(self._ledger.begin, day):
            return DigestReport("skipped")

        since, until = digest_window(day)
        found = await self._repository.list_digest_candidates(since=since, until=until)
        candidates = [a for a in found if a.group != VIDEO_GROUP]
        videos = select_videos(
            [_video(a) for a in found if a.group == VIDEO_GROUP and a.summary_ko]
        )
        tech: list[DigestItem] = []
        try:
            for article in candidates:
                await self._hold(day)
                judgement = await self._classifier.classify(article)
                if judgement is not None and (
                    judgement.label == "tech" or judgement.focus in _ALWAYS_SEND_FOCUS
                ):
                    tech.append(_item(article, judgement))
        except _LockLostError:
            return DigestReport("skipped", len(candidates))
        except ClassifierUnavailableError as e:
            logger.warning("[news] 메일 분류 모델 응답 없음 — 다음 주기에 다시: %s", e)
            await asyncio.to_thread(self._ledger.release, day)
            return DigestReport("model_unavailable", len(candidates))

        items = select_items(tech)
        alerts = await self._night_alerts()
        if not items and not videos and not alerts:
            # 잃은 잠금으로 '끝냄'을 남기면 넘겨받은 실행이 물러날 때 그날 메일이 빠진다
            try:
                await self._hold(day)
            except _LockLostError:
                return DigestReport("skipped", len(candidates))
            await asyncio.to_thread(self._ledger.finish, day)
            return DigestReport("no_items", len(candidates))

        try:
            items, trend = await self._explain(day, items)
            await self._hold(day)
        except _LockLostError:
            return DigestReport("skipped", len(candidates), len(tech))
        except ModelMemoryLowError as e:
            logger.warning("[news] 풀이 모델을 올릴 메모리가 없음 — 메일을 다음 주기에: %s", e)
            await asyncio.to_thread(self._ledger.release, day)
            return DigestReport("model_unavailable", len(candidates), len(tech))
        subject, text, html = render_digest(day, items, trend, alerts, videos)
        # 보내기 전에 남긴다 — 보낸 뒤 기록이 실패해도 다음 주기가 같은 메일을 다시 보내지 않는다
        await asyncio.to_thread(self._ledger.mark_sending, day)
        try:
            await asyncio.to_thread(self._mailer.send, subject=subject, text=text, html=html)
        except OSError as e:  # smtplib 예외는 OSError 계열
            logger.warning("[news] 메일 발송 실패 — 다음 주기에 다시: %s", type(e).__name__)
            await asyncio.to_thread(self._ledger.record_failure, day)
            await asyncio.to_thread(self._ledger.unmark_sending, day)
            await asyncio.to_thread(self._ledger.release, day)
            return DigestReport("mail_failed", len(candidates), len(tech))
        await asyncio.to_thread(self._ledger.finish, day)
        return DigestReport("sent", len(candidates), len(tech), len(items))

    async def _night_alerts(self) -> list[str]:
        """밤 작업 실패 — 소식이 없는 날도 실패가 있으면 메일을 보낸다."""
        if self._night_jobs is None:
            return []
        try:
            return [night_job_alert(name) for name in await self._night_jobs.failed_jobs()]
        except NightJobsUnavailableError as e:
            logger.warning("[news] 밤 작업 결과를 못 읽음: %s", e)
            return [NIGHT_JOBS_UNREADABLE]

    async def _hold(self, day: date) -> None:
        """기사마다 발송 잠금(15분)을 연장한다 — 후보가 많아 분류·풀이가 길어도 만료되지 않게, 잃었으면 멈춘다."""
        if not await asyncio.to_thread(self._ledger.keep, day):
            logger.warning(
                "[news] 발송 잠금을 잃음(만료돼 다른 실행이 잡음) — 이 실행은 보내지 않음"
            )
            raise _LockLostError

    async def _explain(
        self, day: date, items: list[DigestItem]
    ) -> tuple[list[DigestItem], list[str]]:
        """기사별 풀이·분석과 오늘의 흐름(11-16). 풀이가 없어도 메일은 보낸다 — 모델이 멈추면 남은 것만 건너뛴다."""
        if self._explainer is None or not items:
            return items, []
        out = list(items)
        try:
            for i, item in enumerate(items):
                await self._hold(day)
                page = await self._page_reader.read(item.url) if self._page_reader else ""
                out[i] = replace(item, explanation=await self._explainer.explain(item, page))
            return out, await self._explainer.trend(out)
        except ModelMemoryLowError:
            raise  # 곧 풀리는 메모리 부족 — 풀이 빠진 메일로 그날을 끝내지 않는다
        except ClassifierUnavailableError as e:
            logger.warning("[news] 풀이 모델 응답 없음 — 풀이 없이 보냄: %s", e)
            return out, []
