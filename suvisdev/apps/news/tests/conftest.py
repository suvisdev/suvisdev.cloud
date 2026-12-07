import sys
from pathlib import Path

_here = Path(__file__).parent  # apps/news/tests/

_paths = [
    _here,  # apps/news/tests/ → news_fakes 임포트
    _here.parent.parent,  # apps/      → news.* 임포트
    _here.parent.parent.parent,  # suvisdev/  → core.*·shared.* 임포트
]
for _p in _paths:
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))


import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _model_already_loaded(monkeypatch):
    """어댑터 테스트는 모델이 이미 올라 있다고 둔다 — 이 기계의 여유 메모리에 따라 10분씩 기다리거나, 가짜 핸들러가
    `/api/ps`·`/api/tags` 를 받지 않게. 적재·메모리 확인 자체는 test_host_memory 가 원래 함수로 시험한다."""
    from news.adapter.outbound.llm import host_memory

    async def loaded(*_a, **_k):
        return True

    async def installed(*_a, **_k):
        return 0, None

    monkeypatch.setattr(host_memory, "_loaded", loaded)
    monkeypatch.setattr(host_memory, "_installed", installed)
