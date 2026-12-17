from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from news.app.dtos.news_dtos import ArticleDto
from news.domain.digest import DigestItem, Explanation


class ClassifierUnavailableError(Exception):
    """분류·풀이 모델 서버가 꺼졌거나 응답이 너무 느림. 분류에서 나면 이번 메일을 보내지 않고 다음 주기에 다시 한다,
    풀이에서 나면 남은 풀이를 건너뛰고 보낸다."""


class ModelMemoryLowError(ClassifierUnavailableError):
    """호스트 여유 메모리가 모자라 모델을 올리지 않았다(2026-12-07). 풀이에서 나도 메일을 다음 주기로 미룬다 —
    서버 장애와 달리 곧 풀리므로 풀이 빠진 메일을 보내고 그날을 끝내지 않는다."""


@dataclass(frozen=True)
class ArticleJudgement:
    label: str  # tech·industry·other
    value: int  # 학습 가치 1~5
    focus: str = "none"  # new_tech·bigtech·korea_global·none — 메일 우선순위(11-13 사용자 지시)


class ArticleClassifierPort(ABC):
    @abstractmethod
    async def classify(self, article: ArticleDto) -> ArticleJudgement | None:
        """모델 출력이 형식에 안 맞으면 None, 서버 문제면 예외."""


class ArticlePageReaderPort(ABC):
    @abstractmethod
    async def read(self, url: str) -> str:
        """원문 본문 텍스트. 막히거나 실패하면 빈 문자열(예외 없음)."""


class ArticleExplainerPort(ABC):
    @abstractmethod
    async def explain(self, item: DigestItem, page_text: str) -> Explanation | None:
        """쉬운 풀이·이점·단점. 모델 출력이 형식에 안 맞으면 None, 서버 문제면 ClassifierUnavailableError."""

    @abstractmethod
    async def trend(self, items: Sequence[DigestItem]) -> list[str]:
        """메일 전체를 묶은 오늘의 흐름 몇 줄. 형식이 틀리면 빈 목록, 서버 문제면 ClassifierUnavailableError."""


class DigestMailerPort(ABC):
    @abstractmethod
    def send(self, *, subject: str, text: str, html: str) -> None: ...


@dataclass(frozen=True)
class DigestDayStatus:
    """어드민 홈 — 그날 메일 상태. state: sent·sending·None(아직), gave_up: 발송 실패가 한도에 닿아 그날은 멈춤."""

    state: str | None
    failures: int
    gave_up: bool


class DigestLedgerPort(ABC):
    """하루 한 통을 보장하는 기록. 동기 함수 — 인터랙터가 스레드로 넘긴다."""

    @abstractmethod
    def begin(self, day: date) -> bool:
        """보낼 차례면 True. 이미 보냈거나, 다른 파드가 진행 중이거나, 발송 실패가 한도를 넘으면 False."""

    @abstractmethod
    def record_failure(self, day: date) -> None:
        """메일 발송 실패 한 번."""

    @abstractmethod
    def keep(self, day: date) -> bool:
        """기사마다 — 아직 내 진행 중 표시면 연장하고 True. 만료돼 다른 실행이 잡았으면 False(보내지 않는다)."""

    @abstractmethod
    def release(self, day: date) -> None:
        """모델을 못 써 물러남 — 진행 중 표시만 풀어 다음 주기가 바로 다시 할 수 있게 한다(실패로 세지 않음)."""

    @abstractmethod
    def mark_sending(self, day: date) -> None:
        """발송 직전 — '보내는 중'을 남긴다. 보낸 뒤 finish 기록이 실패해도 begin 이 다시 열지 않는다(중복 발송 방지)."""

    @abstractmethod
    def unmark_sending(self, day: date) -> None:
        """발송 실패 — '보내는 중'을 지워 다음 주기가 다시 보낼 수 있게 한다."""

    @abstractmethod
    def finish(self, day: date) -> None: ...

    @abstractmethod
    def day_status(self, day: date) -> DigestDayStatus:
        """그날 기록 읽기만 — 잠그거나 바꾸지 않는다."""


class NightJobsUnavailableError(Exception):
    """운영 에이전트에서 밤 작업 결과를 읽지 못함."""


class NightJobsPort(ABC):
    """노트북 밤 작업(user 타이머) 결과 — 실패는 아침 메일 맨 위 '확인할 것'에 붙인다(12-17)."""

    @abstractmethod
    async def failed_jobs(self) -> list[str]:
        """마지막 실행이 실패한(또는 상태를 못 읽은) 작업의 사람이 읽는 이름. 에이전트가 응답하지 않으면 NightJobsUnavailableError."""
