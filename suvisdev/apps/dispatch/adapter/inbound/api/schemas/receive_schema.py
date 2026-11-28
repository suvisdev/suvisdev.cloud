from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ReceiveRequestSchema(BaseModel):
    # 로그인 없이 받는 외부 수신이라 크기를 묶는다(2026-11-28, 충식님 보안 07 남용 방어). 모르는 필드도 거부
    model_config = ConfigDict(extra="forbid")

    sender: str = Field("", max_length=500)
    subject: str = Field("", max_length=2000)  # 메일 제목 한 줄 한도 998자보다 크게
    body: str = Field("", max_length=100_000)  # 긴 메일 본문도 들어가게


class ReceiveItemSchema(BaseModel):
    id: int
    sender: str
    subject: str
    body: str
    received_at: datetime
