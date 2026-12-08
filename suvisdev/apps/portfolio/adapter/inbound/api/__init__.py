"""portfolio inbound API — 홈 AI 채팅(/portfolio/chat). 허브(ontology)의 지식 저장소를 쓰는 스포크다."""

from fastapi import APIRouter

from portfolio.adapter.inbound.api.v1.portfolio_chat_router import portfolio_chat_router

portfolio_router = APIRouter(prefix="/portfolio", tags=["portfolio"])
portfolio_router.include_router(portfolio_chat_router)

__all__ = ["portfolio_router"]
