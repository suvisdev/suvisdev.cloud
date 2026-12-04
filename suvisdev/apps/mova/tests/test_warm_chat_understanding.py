"""뉴스 7.8B 가 밀어낸 이해 모델을 미리 올리기(2026-12-04). 같은 num_ctx 여야 첫 채팅에서 다시 올리지 않는다."""

import pytest

from mova.adapter.outbound.llm.exaone_chat_understanding_adapter import (
    ExaoneChatUnderstandingAdapter,
)
from mova.dependencies import market_chat_provider as provider


class _Client:
    def __init__(self) -> None:
        self.ctx: dict[str, int | None] = {}

    def understand_json(self, prompt, *, system=None, num_ctx=None, temperature=0.0):
        self.ctx["understand"] = num_ctx
        return {"intent": "general"}

    def preload(self, *, num_ctx=None):
        self.ctx["preload"] = num_ctx


@pytest.mark.asyncio
async def test_warm_uses_same_context_as_chat():
    client = _Client()
    adapter = ExaoneChatUnderstandingAdapter(client=client)  # type: ignore[arg-type]
    await adapter.understand("액션 영화 추천해줘", [])
    await adapter.warm()
    assert client.ctx["preload"] == client.ctx["understand"] is not None


@pytest.mark.asyncio
async def test_warm_skips_model_chat_never_used():
    # 채팅이 한 번도 안 쓴 모델(설정 기본값 7.8B 등)은 올리지 않는다
    client = _Client()
    await ExaoneChatUnderstandingAdapter(client=client).warm()  # type: ignore[arg-type]
    assert "preload" not in client.ctx


@pytest.mark.asyncio
@pytest.mark.parametrize(("flag", "expected"), [("1", True), ("0", False)])
async def test_warm_respects_rollback_switch(monkeypatch, flag, expected):
    client = _Client()
    adapter = ExaoneChatUnderstandingAdapter(client=client)  # type: ignore[arg-type]
    await adapter.understand("안녕", [])
    monkeypatch.setattr(provider, "_shared_understanding_adapter", lambda: adapter)
    monkeypatch.setenv("MOVA_ORCHESTRATOR_ENABLED", flag)
    await provider.warm_chat_understanding()
    assert ("preload" in client.ctx) is expected


@pytest.mark.asyncio
async def test_warm_skips_model_whose_only_call_failed():
    from core.lol.ollama_client import OllamaClientError
    from mova.app.ports.output.chat_understanding_port import ChatUnderstandingError

    class _Timeout(_Client):
        def understand_json(self, *a, **k):
            raise OllamaClientError("시간 초과", status_code=504)

    client = _Timeout()
    adapter = ExaoneChatUnderstandingAdapter(client=client)  # type: ignore[arg-type]
    with pytest.raises(ChatUnderstandingError):
        await adapter.understand("안녕", [])
    await adapter.warm()
    assert "preload" not in client.ctx
