"""용어 사전 후보 DTO."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

MEANING_MAX_CHARS = 200  # 승인한 뜻은 그 낱말이 나온 모든 채팅의 프롬프트에 들어간다
STATUS_PENDING = "pending"
STATUS_APPROVED = "approved"
STATUS_REJECTED = "rejected"
# 공개 자료에서 뜻풀이를 못 찾은 말 — 다시 찾아보지 않게 기록만 하고 승인 목록에는 올리지 않는다
STATUS_NO_SOURCE = "no_source"
STATUSES = (STATUS_PENDING, STATUS_APPROVED, STATUS_REJECTED, STATUS_NO_SOURCE)


@dataclass(frozen=True)
class GlossarySourceDto:
    source: str
    meaning: str
    url: str | None = None


@dataclass(frozen=True)
class GlossaryCandidateDto:
    id: int
    term: str
    status: str
    meaning: str | None
    sources: tuple[GlossarySourceDto, ...]
    example: str | None
    created_at: datetime


@dataclass(frozen=True)
class NewGlossaryCandidate:
    term: str
    example_message_id: int  # 발화 원문은 옮기지 않는다 — 메시지가 지워지면 연결이 끊긴다
    sources: tuple[GlossarySourceDto, ...] = field(default=())
