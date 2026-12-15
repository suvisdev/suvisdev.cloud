from __future__ import annotations

from fastapi import APIRouter

__all__ = ["reports_router"]


def __getattr__(name: str) -> APIRouter:
    if name == "reports_router":
        from reports.adapter.inbound.api.v1.report_router import report_router

        return report_router
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
