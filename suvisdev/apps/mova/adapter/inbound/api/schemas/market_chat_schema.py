from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, PrivateAttr, field_validator

MESSAGE_MAX_CHARS = 2000
_HISTORY_CONTENT_MAX = 4000  # 추천 답(카드 목록+근거)도 넉넉히 들어가는 길이


class MovaChatRequest(BaseModel):
    # 공개 엔드포인트라 길이 상한을 둔다(프론트는 최근 10턴만 보낸다).
    message: str = Field(max_length=MESSAGE_MAX_CHARS)
    history: list[dict[str, Any]] = Field(default_factory=list, max_length=20)
    model: Literal["flash", "flash15", "pro"] | None = None
    user_id: int | None = None
    conversation_id: int | None = Field(
        default=None,
        description="로그인 사용자의 기존 대화 스레드에 이어 붙일 때 지정. "
        "미지정이고 로그인 상태면 서버가 새 스레드를 생성해 응답에 id를 담아 돌려준다. "
        "비로그인은 이 값과 무관하게 저장하지 않는다.",
    )
    # 진단용(2026-10-07) — 같은 질문이 드물게 두 번 저장되는 원인 추적. 프론트가 "어떻게 보냈나|화면 모드|마운트 id"
    # (예: "chip|db|m=k3f9a")를 실어 보내고 서버는 로그에만 남긴다. 동작에는 쓰지 않는다.
    send_source: str | None = Field(default=None, max_length=60)
    # 서버 안에서만 쓰는 사용자 원문 — 서수 치환·후보 선택이 message를 바꾼 뒤에도 검색 기록에 원래 발화를 남긴다.
    # PrivateAttr라 요청 본문으로 들어올 수 없고, model_copy가 그대로 옮긴다.
    _original_message: str | None = PrivateAttr(default=None)

    @property
    def original_message(self) -> str:
        return self._original_message if self._original_message is not None else self.message

    @field_validator("history")
    @classmethod
    def _history_content_bounded(cls, v: list[dict[str, Any]]) -> list[dict[str, Any]]:
        # 거절하지 않고 자른다 — 프론트가 저장된 긴 답을 그대로 다시 보내므로 거절하면 그 대화가 계속 막힌다
        return [{**h, "content": str(h.get("content", ""))[:_HISTORY_CONTENT_MAX]} for h in v]

    def history_dicts(self) -> list[dict[str, str]]:
        return [
            {"role": str(h.get("role", "")), "content": str(h.get("content", ""))}
            for h in self.history
        ]


class MovaChatRecommendationSchema(BaseModel):
    id: str
    movie_id: int | None = None
    title: str
    year: str = ""
    poster: str = ""
    synopsis: str = ""
    platform: str | None = None
    hook: str = ""


class MovaChatEvaluationSchema(BaseModel):
    """evaluate 트랙 정량 payload — 정성 서술은 reply에 담긴다."""

    movie_id: int
    review_count: int
    avg_rating: float | None = None
    tmdb_rating: float | None = None
    excerpts: list[str] = Field(default_factory=list)


class MovaChatTheaterSchema(BaseModel):
    name: str
    address: str = ""
    distance_m: int | None = None
    place_url: str = ""
    phone: str = ""


class MovaChatBookingLinkSchema(BaseModel):
    chain: str
    url: str


class MovaChatShowtimeSlotSchema(BaseModel):
    screen: str
    start_time: str
    end_time: str
    film_type: str = ""
    seats_available: int = 0
    seats_total: int = 0
    booking_url: str = ""


class MovaChatCinemaShowtimeSchema(BaseModel):
    cinema_name: str
    timetable_url: str = ""
    slots: list[MovaChatShowtimeSlotSchema] = Field(default_factory=list)


class MovaChatBookingSchema(BaseModel):
    status: Literal["showing", "not_showing", "need_region"]
    region: str | None = None
    theaters: list[MovaChatTheaterSchema] = Field(default_factory=list)
    booking_links: list[MovaChatBookingLinkSchema] = Field(default_factory=list)
    watch_links: list[MovaChatBookingLinkSchema] = Field(default_factory=list)
    showtimes: list[MovaChatCinemaShowtimeSchema] = Field(default_factory=list)


class MovaChatChoiceSchema(BaseModel):
    """모호한 제목의 후보 — 프론트가 클릭 칩으로 렌더해 사용자가 하나를 고른다."""

    title: str
    year: str = ""
    slug: str


class MovaChatResponseSchema(BaseModel):
    reply: str
    recommendations: list[MovaChatRecommendationSchema] = Field(default_factory=list)
    # 제목이 모호할 때(evaluate) 후보 목록. 있으면 프론트가 선택 칩을 띄운다.
    choices: list[MovaChatChoiceSchema] = Field(default_factory=list)
    refined_query: str | None = None
    keywords: list[str] = Field(default_factory=list)
    intent_type: str | None = None
    search_filters: dict[str, Any] = Field(default_factory=dict)
    conversation_id: int | None = Field(
        default=None,
        description="로그인 사용자에 한해 이 응답이 append된 대화 스레드 id. "
        "요청에 없어서 새로 만든 경우 생성된 id가 여기 담긴다. 비로그인은 항상 null.",
    )
    response_type: Literal["recommendation", "evaluation", "booking"] = Field(
        default="recommendation",
        description="응답 트랙(2026-08-28 3트랙). evaluation/booking이면 해당 payload가 함께 온다.",
    )
    evaluation: MovaChatEvaluationSchema | None = None
    booking: MovaChatBookingSchema | None = None
