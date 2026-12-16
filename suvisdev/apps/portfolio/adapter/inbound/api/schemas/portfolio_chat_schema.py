"""홈 포트폴리오 채팅 요청/응답 스키마(2026-09-27)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator


class PortfolioChatTurnSchema(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=2000)


class PortfolioChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    history: list[PortfolioChatTurnSchema] = Field(default_factory=list, max_length=10)

    @field_validator("message")
    @classmethod
    def _not_blank(cls, v: str) -> str:
        # 명령이 쓰는 strip()과 같은 기준으로 거른다 — 정규식 \S는 U+001C 같은 문자를 공백으로 안 본다
        if not v.strip():
            raise ValueError("message is blank")
        return v


class PortfolioChatResponseSchema(BaseModel):
    reply: str
    sources: list[str] = []
