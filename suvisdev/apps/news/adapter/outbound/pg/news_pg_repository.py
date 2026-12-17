"""news 저장소. Postgres 전용 구문(ON CONFLICT 등)을 쓰지 않아 SQLite 로도 테스트할 수 있다.
수집기는 노트북 한 곳에서만 돌므로(ENABLE_NEWS_SCHEDULER) 동시 삽입 경합은 고려하지 않는다."""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from datetime import UTC, datetime

from sqlalchemy import Select, and_, case, delete, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from news.adapter.outbound.orm.news_orm import (
    NewsArticleOrm,
    NewsTopicArticleOrm,
    NewsTopicOrm,
    NewsVerdictOrm,
)
from news.app.dtos.news_dtos import (
    ArticleDto,
    FetchedArticle,
    HotUpdate,
    StoredArticle,
    SummaryTarget,
    TopicCreateCommand,
    TopicDto,
    TopicUpdateCommand,
    VerdictCommand,
)
from news.app.ports.output.news_repository import NewsRepositoryPort
from news.domain.ko_summary import KoSummary
from news.domain.url import canonical_url

_CHUNK = 500


def _chunks[T](items: Sequence[T], size: int = _CHUNK) -> Iterator[Sequence[T]]:
    for i in range(0, len(items), size):
        yield items[i : i + size]


_URL_MAX = 1000  # news_articles.canonical_url·link 칼럼 길이


def _older_than(
    stmt: Select[tuple[NewsArticleOrm]], before: datetime | None, before_id: int | None
) -> Select[tuple[NewsArticleOrm]]:
    """다음 쪽 조건 — 정렬(sort_at, id 내림차순)과 같은 키로 자른다. 날짜 없는 글은 한 배치가 같은 sort_at이라
    시각만으로 자르면 쪽 경계의 같은 시각 글이 빠졌다(12-15 점검). before_id가 없으면 예전처럼 시각만 본다."""
    if before is None:
        return stmt
    if before_id is None:
        return stmt.where(NewsArticleOrm.sort_at < before)
    return stmt.where(
        or_(
            NewsArticleOrm.sort_at < before,
            and_(NewsArticleOrm.sort_at == before, NewsArticleOrm.id < before_id),
        )
    )


def _topic_dto(row: NewsTopicOrm) -> TopicDto:
    return TopicDto(
        id=row.id,
        query=row.query,
        label=row.label,
        is_public=row.is_public,
        active=row.active,
        section=row.section,
    )


class NewsPgRepository(NewsRepositoryPort):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    # ── 검색어 탭 ──────────────────────────────────────────────
    async def list_topics(
        self, *, public_only: bool, active_only: bool, section: str | None = None
    ) -> list[TopicDto]:
        stmt = select(NewsTopicOrm).order_by(NewsTopicOrm.id)
        if public_only:
            stmt = stmt.where(NewsTopicOrm.is_public.is_(True))
        if active_only:
            stmt = stmt.where(NewsTopicOrm.active.is_(True))
        if section is not None:
            stmt = stmt.where(NewsTopicOrm.section == section)
        rows = (await self._session.execute(stmt)).scalars().all()
        return [_topic_dto(r) for r in rows]

    async def get_topic(self, topic_id: int) -> TopicDto | None:
        row = await self._session.get(NewsTopicOrm, topic_id)
        return _topic_dto(row) if row else None

    async def find_topic_by_query(self, query: str) -> TopicDto | None:
        row = (
            await self._session.execute(select(NewsTopicOrm).where(NewsTopicOrm.query == query))
        ).scalar_one_or_none()
        return _topic_dto(row) if row else None

    async def create_topic(self, command: TopicCreateCommand) -> TopicDto:
        row = NewsTopicOrm(
            query=command.query,
            label=command.label,
            section=command.section,
            is_public=command.is_public,
            active=True,
        )
        self._session.add(row)
        await self._session.flush()
        dto = _topic_dto(row)
        await self._session.commit()
        return dto

    async def update_topic(self, command: TopicUpdateCommand) -> TopicDto | None:
        row = await self._session.get(NewsTopicOrm, command.topic_id)
        if row is None:
            return None
        if command.label is not None:
            row.label = command.label
        if command.is_public is not None:
            row.is_public = command.is_public
        if command.active is not None:
            row.active = command.active
        await self._session.flush()
        dto = _topic_dto(row)
        await self._session.commit()
        return dto

    async def delete_topic(self, topic_id: int) -> bool:
        row = await self._session.get(NewsTopicOrm, topic_id)
        if row is None:
            return False
        await self._session.execute(
            delete(NewsTopicArticleOrm).where(NewsTopicArticleOrm.topic_id == topic_id)
        )
        await self._session.delete(row)
        await self._session.commit()
        return True

    # ── 기사 ──────────────────────────────────────────────────
    async def save_articles(self, items: Sequence[FetchedArticle]) -> list[StoredArticle]:
        unique: dict[str, FetchedArticle] = {}
        for item in items:
            url = canonical_url(item.url)
            # 칼럼이 String(1000) — 더 긴 주소 하나가 flush를 깨면 그 주기 저장이 통째로 롤백됐다(12-15 점검)
            if len(url) <= _URL_MAX and len(item.link or "") <= _URL_MAX:
                unique.setdefault(url, item)
        urls = list(unique)

        existing: dict[str, NewsArticleOrm] = {}
        for chunk in _chunks(urls):
            rows = await self._session.execute(
                select(NewsArticleOrm).where(NewsArticleOrm.canonical_url.in_(chunk))
            )
            existing.update({r.canonical_url: r for r in rows.scalars()})

        now = datetime.now(UTC)
        new_urls: set[str] = set()
        for url, item in unique.items():
            if url in existing:
                continue
            row = NewsArticleOrm(
                canonical_url=url,
                link=item.link,
                source_domain=item.source_domain[:200],
                source_name=item.source_name[:100] if item.source_name else None,
                title=item.title[:500],
                summary=item.summary,
                body=item.body,
                author=item.author[:100],
                origin=item.origin,
                section=item.section,
                feed_group=item.group,
                published_at=item.published_at,
                sort_at=item.published_at or now,
            )
            self._session.add(row)
            existing[url] = row
            new_urls.add(url)
        await self._session.flush()

        stored = [
            StoredArticle(
                id=existing[url].id,
                url=url,
                title=existing[url].title,
                summary=existing[url].summary,
                body=existing[url].body,
                source_domain=existing[url].source_domain,
                source_name=existing[url].source_name,
                author=existing[url].author,
                is_new=url in new_urls,
                section=existing[url].section,
                group=existing[url].feed_group,
            )
            for url in urls
        ]
        await self._session.commit()
        return stored

    async def link_topic_articles(self, topic_id: int, pairs: Sequence[tuple[int, float]]) -> None:
        if not pairs:
            return
        ids = [a for a, _ in pairs]
        have: set[int] = set()
        for chunk in _chunks(ids):
            rows = await self._session.execute(
                select(NewsTopicArticleOrm.article_id).where(
                    NewsTopicArticleOrm.topic_id == topic_id,
                    NewsTopicArticleOrm.article_id.in_(chunk),
                )
            )
            have.update(rows.scalars())
        for article_id, score in pairs:
            if article_id not in have:
                self._session.add(
                    NewsTopicArticleOrm(topic_id=topic_id, article_id=article_id, relevance=score)
                )
        await self._session.commit()

    async def missing_verdicts(
        self, article_ids: Sequence[int], harness_version: str, layer: str
    ) -> set[int]:
        done: set[int] = set()
        for chunk in _chunks(list(article_ids)):
            rows = await self._session.execute(
                select(NewsVerdictOrm.article_id).where(
                    NewsVerdictOrm.layer == layer,
                    NewsVerdictOrm.harness_version == harness_version,
                    NewsVerdictOrm.article_id.in_(chunk),
                )
            )
            done.update(rows.scalars())
        return set(article_ids) - done

    async def save_verdicts(self, commands: Sequence[VerdictCommand]) -> None:
        for layer in {c.layer for c in commands}:
            group = [c for c in commands if c.layer == layer]
            existing: dict[int, NewsVerdictOrm] = {}
            for chunk in _chunks([c.article_id for c in group]):
                rows = await self._session.execute(
                    select(NewsVerdictOrm).where(
                        NewsVerdictOrm.layer == layer, NewsVerdictOrm.article_id.in_(chunk)
                    )
                )
                existing.update({r.article_id: r for r in rows.scalars()})
            for c in group:
                row = existing.get(c.article_id)
                if row is None:
                    row = NewsVerdictOrm(article_id=c.article_id, layer=layer)
                    self._session.add(row)
                row.harness_version = c.harness_version
                row.verdict = c.verdict
                row.badge = c.badge
                row.reasons_ko = c.reasons_ko
                row.signals = c.signals
        await self._session.commit()

    async def list_topic_articles(
        self, topic_id: int, *, limit: int, before: datetime | None, before_id: int | None = None
    ) -> list[ArticleDto]:
        stmt = (
            select(NewsArticleOrm)
            .join(NewsTopicArticleOrm, NewsTopicArticleOrm.article_id == NewsArticleOrm.id)
            .where(NewsTopicArticleOrm.topic_id == topic_id)
        )
        stmt = _older_than(stmt, before, before_id)
        stmt = stmt.order_by(NewsArticleOrm.sort_at.desc(), NewsArticleOrm.id.desc()).limit(limit)
        return await self._with_badges(list((await self._session.execute(stmt)).scalars()))

    async def list_latest(
        self,
        *,
        section: str,
        group: str | None,
        limit: int,
        before: datetime | None,
        before_id: int | None = None,
    ) -> list[ArticleDto]:
        stmt = select(NewsArticleOrm).where(
            NewsArticleOrm.origin == "feed", NewsArticleOrm.section == section
        )
        if group is not None:
            stmt = stmt.where(NewsArticleOrm.feed_group == group)
        stmt = _older_than(stmt, before, before_id)
        stmt = stmt.order_by(NewsArticleOrm.sort_at.desc(), NewsArticleOrm.id.desc()).limit(limit)
        return await self._with_badges(list((await self._session.execute(stmt)).scalars()))

    async def list_digest_candidates(self, *, since: datetime, until: datetime) -> list[ArticleDto]:
        stmt = (
            select(NewsArticleOrm)
            .where(
                NewsArticleOrm.origin == "feed",
                NewsArticleOrm.section == "ai",
                NewsArticleOrm.sort_at >= since,
                NewsArticleOrm.sort_at < until,
                or_(NewsArticleOrm.feed_group != "paper", NewsArticleOrm.hot_source.is_not(None)),
            )
            .order_by(NewsArticleOrm.sort_at.desc(), NewsArticleOrm.id.desc())
        )
        out = await self._with_badges(list((await self._session.execute(stmt)).scalars()))
        # 읽기 트랜잭션을 닫는다 — 이어지는 분류·풀이가 몇 분 걸려도 잠금을 쥔 채 있지 않게(pending_summaries와 같은 이유)
        await self._session.commit()
        return out

    async def search_articles(
        self,
        tokens: Sequence[str],
        *,
        section: str,
        limit: int,
        before: datetime | None,
        before_id: int | None = None,
    ) -> list[ArticleDto]:
        stmt = select(NewsArticleOrm).where(NewsArticleOrm.section == section)
        for tok in tokens:
            needle = tok.lower()
            # 한국어 제목·요약도 찾는다 — 영어 논문을 "전문가 혼합" 같은 한국어로 찾을 수 있게
            stmt = stmt.where(
                or_(
                    func.lower(NewsArticleOrm.title).contains(needle, autoescape=True),
                    func.lower(NewsArticleOrm.summary).contains(needle, autoescape=True),
                    func.lower(NewsArticleOrm.title_ko).contains(needle, autoescape=True),
                    func.lower(NewsArticleOrm.summary_ko).contains(needle, autoescape=True),
                )
            )
        stmt = _older_than(stmt, before, before_id)
        stmt = stmt.order_by(NewsArticleOrm.sort_at.desc(), NewsArticleOrm.id.desc()).limit(limit)
        return await self._with_badges(list((await self._session.execute(stmt)).scalars()))

    async def _with_badges(self, rows: list[NewsArticleOrm]) -> list[ArticleDto]:
        verdicts: dict[int, dict[str, NewsVerdictOrm]] = {}
        if rows:
            found = await self._session.execute(
                select(NewsVerdictOrm).where(NewsVerdictOrm.article_id.in_([r.id for r in rows]))
            )
            for v in found.scalars():
                verdicts.setdefault(v.article_id, {})[v.layer] = v
        out: list[ArticleDto] = []
        for r in rows:
            layers = verdicts.get(r.id, {})
            chosen = layers.get("llm") or layers.get("rules")  # 2차 판정이 있으면 그것을 따른다
            out.append(
                ArticleDto(
                    id=r.id,
                    title=r.title,
                    url=r.canonical_url,
                    summary=r.summary,
                    source_domain=r.source_domain,
                    source_name=r.source_name,
                    published_at=r.published_at,
                    badge=chosen.badge if chosen else "none",
                    reasons_ko=list(chosen.reasons_ko) if chosen else [],
                    section=r.section,
                    group=r.feed_group,
                    sort_at=r.sort_at,
                    title_ko=r.title_ko,
                    summary_ko=r.summary_ko,
                    hot_label=r.hot_label,
                )
            )
        return out

    # ── 오늘의 핫한 소식 ───────────────────────────────────────
    async def set_hot(self, updates: Sequence[HotUpdate]) -> None:
        now = datetime.now(UTC)
        for u in updates:
            await self._session.execute(
                update(NewsArticleOrm)
                .where(NewsArticleOrm.id == u.article_id)
                .values(hot_source=u.source, hot_score=u.score, hot_label=u.label[:60], hot_at=now)
            )
        await self._session.commit()

    async def list_hot(self, source: str, *, limit: int, since: datetime) -> list[ArticleDto]:
        stmt = (
            select(NewsArticleOrm)
            .where(NewsArticleOrm.hot_source == source, NewsArticleOrm.hot_at >= since)
            .order_by(NewsArticleOrm.hot_score.desc(), NewsArticleOrm.id.desc())
            .limit(limit)
        )
        return await self._with_badges(list((await self._session.execute(stmt)).scalars()))

    # ── 한국어 제목·요약 ───────────────────────────────────────
    async def pending_summaries(
        self, *, limit: int, max_tries: int, economy_limit: int, economy_since: datetime
    ) -> list[SummaryTarget]:
        # 핫한 소식이 맨 위에 보이니 먼저, 그다음 AI 섹션(목적이 AI 공부), 경제는 마지막.
        # 경제는 따로 상한까지만 가져온다 — 한 쿼리에서 자르면 화제 경제 글이 AI 몫까지 차지한다.
        hot_first = case((NewsArticleOrm.hot_source.is_not(None), 0), else_=1)
        order = (hot_first, NewsArticleOrm.sort_at.desc(), NewsArticleOrm.id.desc())
        pending = (NewsArticleOrm.summary_ko.is_(None), NewsArticleOrm.ko_tries < max_tries)
        ai = select(NewsArticleOrm).where(*pending, NewsArticleOrm.section == "ai")
        economy = select(NewsArticleOrm).where(
            *pending,
            NewsArticleOrm.section != "ai",
            # 오래전에 받은 글도 지금 화제면 '핫한 소식'에 뜨니 요약한다(Codex 6차)
            or_(NewsArticleOrm.fetched_at >= economy_since, NewsArticleOrm.hot_at >= economy_since),
        )
        rows = [
            *(await self._session.execute(ai.order_by(*order).limit(limit))).scalars(),
            *(await self._session.execute(economy.order_by(*order).limit(economy_limit))).scalars(),
        ]
        rows.sort(
            key=lambda r: (r.hot_source is None, r.section != "ai", -r.sort_at.timestamp(), -r.id)
        )
        rows = rows[:limit]
        targets = [
            SummaryTarget(
                id=r.id,
                title=r.title,
                summary=r.summary,
                body=r.body,
                source_name=r.source_name,
                section=r.section,
                url=r.canonical_url,
                group=r.feed_group,
                fetched_at=r.fetched_at,
            )
            for r in rows
        ]
        # 읽기 트랜잭션을 닫는다 — 첫 요약이 모델 적재·여유 메모리 대기(최대 9분)로 길어져도 테이블 읽기 잠금을
        # 쥔 채 있지 않게(마이그레이션 DDL 이 막히지 않게, 2026-12-07)
        await self._session.commit()
        return targets

    async def save_summary(self, article_id: int, summary: KoSummary, model: str) -> None:
        await self._session.execute(
            update(NewsArticleOrm)
            .where(NewsArticleOrm.id == article_id)
            .values(
                title_ko=summary.title_ko,
                summary_ko=summary.summary_ko,
                ko_model=model[:40],
                ko_at=datetime.now(UTC),
            )
        )
        await self._session.commit()

    async def mark_summary_failed(self, article_id: int) -> None:
        await self._session.execute(
            update(NewsArticleOrm)
            .where(NewsArticleOrm.id == article_id)
            .values(ko_tries=NewsArticleOrm.ko_tries + 1)
        )
        await self._session.commit()
