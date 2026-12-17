from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

SectionCode = Literal["ai", "economy"]


class GroupSchema(BaseModel):
    code: str
    label: str
    feeds: list[str]


class SectionSchema(BaseModel):
    code: SectionCode
    label: str
    groups: list[GroupSchema]


class TopicSchema(BaseModel):
    id: int
    label: str
    query: str
    section: SectionCode


class AdminTopicSchema(TopicSchema):
    is_public: bool
    active: bool


class TopicCreateSchema(BaseModel):
    query: str = Field(..., min_length=1, max_length=100)
    label: str = Field(default="", max_length=50)
    is_public: bool = True
    section: SectionCode = "ai"


class TopicUpdateSchema(BaseModel):
    label: str | None = Field(default=None, max_length=50)
    is_public: bool | None = None
    active: bool | None = None


class TermSchema(BaseModel):
    term: str
    desc: str


class ArticleSchema(BaseModel):
    """화면용 기사. 본문은 없다 — 제목·요약·원문 링크만 (저작권)."""

    id: int
    title: str
    url: str
    summary: str
    source_domain: str
    source_name: str | None
    published_at: datetime | None
    badge: Literal["none", "ai_disclosed", "ai_suspected"]
    reasons_ko: list[str]
    section: SectionCode
    group: str  # 출처 묶음 코드 — /sections 의 groups[].code
    sort_at: datetime | None  # 다음 쪽은 마지막 글의 이 값을 before 로 넘긴다
    # 노트북 EXAONE 한국어 제목(영어 글만 번역)·2~3문장 요약 — 아직 안 만들었으면 null
    title_ko: str | None
    summary_ko: str | None
    terms: list[TermSchema]  # 글에 나오는 전문 용어와 뜻(고정 사전)
    hot_label: str | None  # 화제 수치 — "추천 83", "1,267점 · 댓글 741"


class HotSchema(BaseModel):
    """오늘의 핫한 소식 — 단위가 달라 출처별로 따로 순위를 매긴다."""

    papers: list[ArticleSchema]
    community: list[ArticleSchema]


class CollectReportSchema(BaseModel):
    topics: int
    feeds: int
    fetched: int
    irrelevant: int
    new_articles: int
    judged: int
    not_judged: int
    verdicts: dict[str, int]
    errors: list[str]


class DigestStatusSchema(BaseModel):
    """어드민 홈 — 오늘 아침 메일(어제 소식) 상태. enabled=False 면 메일 설정이 없다."""

    enabled: bool
    day: date | None = None
    state: str | None = None  # sent·sending·None(아직)
    failures: int = 0
    gave_up: bool = False
