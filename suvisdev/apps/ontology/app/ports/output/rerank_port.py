from __future__ import annotations

from abc import ABC, abstractmethod


class RerankPort(ABC):
    """질문과 문서를 한 쌍씩 읽어 다시 채점한다(크로스 인코더). 실패는 HubRagError."""

    @abstractmethod
    async def scores(self, query: str, documents: list[str]) -> list[float]:
        """documents와 같은 순서·길이의 점수. 클수록 질문에 맞다."""
