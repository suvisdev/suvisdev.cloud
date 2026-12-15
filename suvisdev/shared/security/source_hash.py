"""요청 출처(IP)의 지문 — 원 IP는 저장하지 않고 같은 출처인지만 맞춰 본다(2026-12-10).

방문 기록이 출처별로 묶어 보기·빼고 보기에 쓰고, 나중에 출처 차단도 이 함수로 같은 값을 만들어 비교한다.
키는 JWT_SECRET에서 용도 이름으로 파생한 HMAC이라 지문에서 IP를 되살릴 수 없다(키 없는 해시는 IPv4 전체
대입으로 되살아난다). JWT_SECRET을 바꾸면 지문도 바뀐다 — 기록은 90일이면 지워져 잃는 것이 작다.
IPv6는 /64로 묶는다 — 한 가입자가 그 안에서 주소를 바꿔 쓰므로 묶어 보기·차단 모두 그 단위가 맞다.
"""

from __future__ import annotations

import hashlib
import hmac
import ipaddress
import os


def source_hash(ip: str) -> str | None:
    """IP의 지문(16진수 32자). IP로 읽히지 않거나(unknown 등) 키가 없으면 None."""
    secret = os.getenv("JWT_SECRET", "")
    try:
        addr = ipaddress.ip_address(ip.strip())
    except ValueError:
        return None
    if not secret:
        return None
    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped is not None:
        addr = addr.ipv4_mapped
    unit = (
        str(ipaddress.ip_network(f"{addr}/64", strict=False))
        if isinstance(addr, ipaddress.IPv6Address)
        else str(addr)
    )
    key = hmac.new(secret.encode(), b"request-source-v1", hashlib.sha256).digest()
    return hmac.new(key, unit.encode(), hashlib.sha256).hexdigest()[:32]
