from __future__ import annotations

from abc import ABC, abstractmethod

from news.app.dtos.news_dtos import FeedSource, FetchedArticle, HotItem


class NewsSearchPort(ABC):
    """검색어로 기사 목록을 받는다 (네이버 뉴스 검색 API)."""

    @property
    @abstractmethod
    def enabled(self) -> bool:
        """키가 없으면 False — 수집기는 검색어 수집을 건너뛰고 최신 뉴스(RSS)만 모은다."""

    @abstractmethod
    async def search(self, query: str, display: int = 100) -> list[FetchedArticle]: ...


class FeedReaderPort(ABC):
    """언론사 RSS 에서 최신 기사를 받는다."""

    @abstractmethod
    async def read(self, feed: FeedSource) -> list[FetchedArticle]: ...


class HotSourcePort(ABC):
    """사람들의 반응 수치를 주는 화제 출처 (Hugging Face Daily Papers, Hacker News)."""

    @property
    @abstractmethod
    def name(self) -> str: ...

    @abstractmethod
    async def fetch(self) -> list[HotItem]: ...


class TranscriptPort(ABC):
    """영상 자막 원문(유튜브). 요약에만 쓰고 저장·노출하지 않는다."""

    @abstractmethod
    async def fetch(self, url: str) -> str | None:
        """자막 글. 자막 없음·막힘·네트워크 오류면 None — 예외를 내지 않는다."""
