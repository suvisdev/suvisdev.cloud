"""용어 사전 후보 — 채팅에서 나온 모르는 말과 공개 자료 근거, 어드민 승인 상태(ADR-0049)."""

from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from mova.adapter.outbound.orm.base_orm import MovaModel


class MovaGlossaryCandidate(MovaModel):
    __tablename__ = "mova_glossary_candidates"

    term: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    # pending | approved | rejected | no_source — 우리가 정한 값이라 길이를 둔다(가장 긴 값 9자)
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, server_default="pending", index=True
    )
    # 승인할 때 어드민이 확정한 뜻. 승인된 것만 채팅 프롬프트에 들어간다
    meaning: Mapped[str | None] = mapped_column(Text, nullable=True)
    # [{"source": 자료 이름, "url": 주소 또는 None, "meaning": 그 자료의 뜻풀이}] — 비어 있으면 승인할 수 없다
    sources: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, server_default="[]", default=list
    )
    example: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
