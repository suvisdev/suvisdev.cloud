"""TMDB·KOFIC 키는 URL 쿼리로 간다 — 로그와 예외 traceback에 키가 남으면 안 된다(12-15 점검: 운영 파드 로그에 키 5줄)."""

from __future__ import annotations

import logging
import traceback
from unittest.mock import patch

import httpx
import pytest

from mova.adapter.outbound.http.kofic_adapter import KoficAdapter
from mova.adapter.outbound.http.tmdb_adapter import TmdbAdapter

KEY = "secretkey1234567890"


def _patched_client(status: int):
    real = httpx.AsyncClient
    transport = httpx.MockTransport(lambda req: httpx.Response(status, json={}))
    return patch("httpx.AsyncClient", side_effect=lambda **kw: real(transport=transport, **kw))


@pytest.mark.asyncio
@pytest.mark.parametrize("make", [lambda: TmdbAdapter(KEY), lambda: KoficAdapter(KEY)])
async def test_key_absent_from_info_log_and_error_traceback(make, caplog) -> None:
    adapter = make()
    caplog.set_level(
        logging.INFO
    )  # 루트가 INFO여도(운영 main.py) httpx 요청 줄에 키가 남지 않아야 한다
    with _patched_client(200):
        await adapter._get("/x", params={"targetDt": "20261201"})
    with _patched_client(404), pytest.raises(Exception) as err:
        await adapter._get("/x", params={"targetDt": "20261201"})
    tb = "".join(traceback.format_exception(err.value))
    assert KEY not in caplog.text
    assert KEY not in tb
