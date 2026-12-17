"""news 앱 Command·Dto. 수집 원천(검색 API·RSS)이 달라도 같은 FetchedArticle 로 모은다.

섹션(section)은 ai(메인) · economy(부록), 묶음(group)은 domain/sections.py 의 GROUPS 코드다.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from news.domain.glossary import GlossaryTerm
from news.domain.sections import DEFAULT_SECTION, section_of_group


@dataclass(frozen=True)
class FetchedArticle:
    """검색 API·RSS 에서 받은 기사 1건 (저장 전). body 는 RSS 가 직접 준 본문만 — 원문 페이지는 가져오지 않는다."""

    url: str
    title: str
    summary: str
    source_domain: str
    origin: str  # "search" | "feed"
    published_at: datetime | None = None
    source_name: str | None = None
    link: str | None = None  # 검색 API 의 네이버 링크 등 원문 주소와 다른 경우
    body: str = ""
    author: str = ""  # RSS 작성자 필드 — 본문에 기자명이 없을 때 NO_BYLINE 오탐을 막는다
    section: str = DEFAULT_SECTION
    group: str = ""


@dataclass(frozen=True)
class FeedSource:
    name: str
    url: str
    group: str
    max_items: int = 50  # 피드가 보관본 전체를 주는 곳(OpenAI 1,359건 등)이 있어 최신 N건만
    # 날짜에 시간대가 안 붙은 피드의 현지 시각 UTC 차이(분). AI타임스·인공지능신문은 "2026-11-05 17:27:15"(한국 시각)
    naive_tz_minutes: int = 0

    @property
    def section(self) -> str:
        return section_of_group(self.group)


@dataclass(frozen=True)
class TopicDto:
    id: int
    query: str
    label: str
    is_public: bool
    active: bool
    section: str = DEFAULT_SECTION


@dataclass(frozen=True)
class TopicCreateCommand:
    query: str
    label: str
    is_public: bool = True
    section: str = DEFAULT_SECTION


@dataclass(frozen=True)
class TopicUpdateCommand:
    topic_id: int
    label: str | None = None
    is_public: bool | None = None
    active: bool | None = None


@dataclass(frozen=True)
class StoredArticle:
    """저장된 기사 id 와 판정 입력에 필요한 값."""

    id: int
    url: str
    title: str
    summary: str
    body: str
    source_domain: str
    source_name: str | None
    author: str
    is_new: bool
    section: str = DEFAULT_SECTION
    group: str = ""


@dataclass(frozen=True)
class VerdictCommand:
    article_id: int
    layer: str  # "rules" | "llm"
    harness_version: str
    verdict: str  # "normal" | "pending" | "ai"
    badge: str  # "none" | "ai_disclosed" | "ai_suspected"
    reasons_ko: list[str]
    signals: list[dict[str, Any]]


@dataclass(frozen=True)
class ArticleDto:
    """화면에 내보내는 기사. 본문은 담지 않는다 (제목·요약·원문 링크만)."""

    id: int
    title: str
    url: str
    summary: str
    source_domain: str
    source_name: str | None
    published_at: datetime | None
    badge: str
    reasons_ko: list[str]
    section: str = DEFAULT_SECTION
    group: str = ""
    # 목록 정렬·다음 쪽(before) 기준 시각. 날짜를 안 주는 피드가 있어 published_at 대신 이것으로 넘긴다.
    sort_at: datetime | None = None
    # 노트북 EXAONE 이 만든 한국어 제목(영어 글만 번역, 한국어 글은 원제 그대로)·2~3문장 요약. 아직 안 만들었으면 None
    title_ko: str | None = None
    summary_ko: str | None = None
    # 글에 나오는 전문 용어와 뜻(domain/glossary.py 사전). 읽을 때 계산한다 — 저장하지 않는다
    terms: tuple[GlossaryTerm, ...] = ()
    hot_label: str | None = None  # 오늘의 핫한 소식에서만 — "추천 83", "1,267점 · 댓글 741"


@dataclass(frozen=True)
class HotItem:
    """화제 출처(HF Daily Papers·Hacker News)에서 받은 글 1건과 그 반응 수치."""

    article: FetchedArticle
    source: str  # domain/hot.py HOT_PAPERS | HOT_COMMUNITY
    score: int
    label: str


@dataclass(frozen=True)
class HotUpdate:
    article_id: int
    source: str
    score: int
    label: str


@dataclass(frozen=True)
class HotDto:
    """오늘의 핫한 소식 — 단위가 달라 출처별로 따로 순위를 매긴다."""

    papers: list[ArticleDto]
    community: list[ArticleDto]


@dataclass
class HotReport:
    fetched: dict[str, int] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class SummaryTarget:
    """한국어 제목·요약을 만들 기사 1건."""

    id: int
    title: str
    summary: str
    body: str
    source_name: str | None
    section: str
    url: str = ""
    group: str = ""  # video 묶음은 자막으로 인사이트를 만든다
    fetched_at: datetime | None = None


@dataclass
class SummaryReport:
    done: int = 0
    failed: int = 0  # 모델 출력이 형식에 안 맞음 — 실패 횟수를 세고 3번이면 더 시도하지 않는다
    unavailable: bool = False  # 올라마가 꺼졌거나 시간 초과 — 이번 주기는 멈추고 다음 주기에 다시
    model: str = ""


@dataclass(frozen=True)
class GroupDto:
    code: str
    label: str
    feeds: list[str]


@dataclass(frozen=True)
class SectionDto:
    code: str
    label: str
    groups: list[GroupDto]


@dataclass
class CollectReport:
    topics: int = 0
    feeds: int = 0
    fetched: int = 0
    irrelevant: int = 0
    new_articles: int = 0
    judged: int = 0
    not_judged: int = 0  # 판정 범위 밖(영어·1차 출처 묶음)이라 규칙 판정을 하지 않은 기사
    verdicts: dict[str, int] = field(default_factory=lambda: {"normal": 0, "pending": 0, "ai": 0})
    errors: list[str] = field(default_factory=list)
