"""ontology inbound API 라우터 집약.

조립을 **지연**시킨다(PEP 562 `__getattr__`) — `import ...api`만으로는 하위 라우터 모듈을 로드하지 않고,
main.py(Composition Root)가 실제로 라우터를 꺼낼 때만 import한다. 한 번 만든 라우터는 모듈 전역에 캐시한다.
torch를 끌어오던 nlp sentiment 라우터와 semantic ask 라우터는 호출처가 없어 12-16 삭제했다(시작 때 torch 적재 제거).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from fastapi import APIRouter

__all__ = ["ontology_router"]


def _build_ontology_router() -> APIRouter:
    from fastapi import APIRouter

    from ontology.adapter.inbound.api.v1.harvester_router import harvester_router

    router = APIRouter(prefix="/ontology", tags=["ontology"])
    router.include_router(harvester_router)
    return router


_BUILDERS = {
    "ontology_router": _build_ontology_router,
}


def __getattr__(name: str) -> APIRouter:
    builder = _BUILDERS.get(name)
    if builder is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    router = builder()
    globals()[name] = router  # 캐시 — 다음 접근은 __getattr__을 거치지 않는다
    return router
