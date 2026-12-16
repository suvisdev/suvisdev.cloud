"""출처 지문 — 원 IP를 되살릴 수 없고 같은 출처만 맞춰 본다(묶어 보기·나중의 차단이 같은 값을 쓴다)."""

from __future__ import annotations

import pytest
from shared.security.source_hash import source_hash


@pytest.fixture(autouse=True)
def _key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("JWT_SECRET", "k1")


def test_same_ip_same_source_and_ipv6_grouped_by_64() -> None:
    assert source_hash("203.0.113.7") == source_hash(" 203.0.113.7 ")
    assert source_hash("203.0.113.7") != source_hash("203.0.113.8")
    # IPv4를 담은 IPv6 표기는 IPv4와 같은 출처
    assert source_hash("::ffff:203.0.113.7") == source_hash("203.0.113.7")
    # 한 가입자가 /64 안에서 바꿔 쓰는 주소는 한 출처
    assert source_hash("2001:db8:1:2::1") == source_hash("2001:db8:1:2:ffff::9")
    assert source_hash("2001:db8:1:2::1") != source_hash("2001:db8:1:3::1")


def test_key_changes_source_and_missing_key_or_ip_gives_none(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    before = source_hash("203.0.113.7")
    monkeypatch.setenv("JWT_SECRET", "k2")
    assert source_hash("203.0.113.7") != before  # 키 없이 IP 전체를 대입해 맞춰 볼 수 없다
    assert source_hash("unknown") is None
    monkeypatch.setenv("JWT_SECRET", "")
    assert source_hash("203.0.113.7") is None
