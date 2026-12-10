"""줄임말·유행어 사전 — 발화에 나온 사전 낱말을 찾아 이해 모델에 뜻풀이를 근거로 건넨다 (2026-12-10, ADR-0047).

모델은 모르는 유행어를 "모름"이라 하지 않고 짐작한다(12-10 실측: EXAONE 7.8B "스불재 → 스트레스와 불안",
Gemma 4 E4B "야르한 영화 → 성인용 영화"). 뜻은 추론할 수 없는 지식이라 검수한 사전(term_glossary.json)에서 준다.
여기서는 글자 일치로 후보만 올린다 — "사이다 마시는 장면"처럼 원뜻으로 쓰였는지는 문맥 판단이라 모델 몫이고,
그래서 원뜻이 따로 있는 낱말은 literal 을 함께 건넨다. 한글은 조사·어미가 붙으므로 포함되면 잡는다.
사전 항목의 뜻은 출처(source)가 있는 것만 넣는다(우리말샘·위키백과는 CC BY-SA, 그 밖은 직접 쓴 뜻 + 근거 주소).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

MAX_TERMS_PER_MESSAGE = 4
_PATH = Path(__file__).resolve().parent / "term_glossary.json"


@dataclass(frozen=True)
class GlossaryTerm:
    term: str
    meaning: str
    literal: str | None = None


@lru_cache(maxsize=1)
def _entries() -> tuple[tuple[GlossaryTerm, tuple[str, ...], tuple[str, ...]], ...]:
    raw: list[dict[str, Any]] = json.loads(_PATH.read_text(encoding="utf-8"))
    out = []
    for item in raw:
        match = item["match"]
        if not isinstance(match, list) or not match:
            raise ValueError(
                f"term_glossary.json: {item['term']} 의 match 가 빈 목록이거나 목록이 아님"
            )
        literal = item.get("literal")
        out.append(
            (
                GlossaryTerm(
                    term=str(item["term"]),
                    meaning=str(item["meaning"]),
                    literal=str(literal) if literal else None,
                ),
                tuple(str(m).lower() for m in match),
                # 이 말의 일부로 나온 것은 다른 낱말이다("스포츠"의 "스포")
                tuple(str(x).lower() for x in item.get("except", [])),
            )
        )
    return tuple(out)


def _word_start(scan: str, alias: str) -> int:
    """alias 가 낱말 첫머리에 나오는 첫 위치, 없으면 -1. 낱말 가운데 든 것은 다른 말이다 —
    12-10 운영 영화 제목 3,947편에서 "트랜스포머"·"사우스포"의 "스포", "홀로코스트"의 "로코"가 잡혔고
    "모로코 배경 영화"는 "로맨틱 코미디"로 풀렸다. 앞에 말이 붙은 꼴("노스포")은 사전 match 에 따로 적는다."""
    i = scan.find(alias)
    while i > 0 and scan[i - 1].isalnum():
        i = scan.find(alias, i + 1)
    return i


def find_terms(
    text: str,
    limit: int = MAX_TERMS_PER_MESSAGE,
    *,
    approved: tuple[GlossaryTerm, ...] = (),
) -> tuple[GlossaryTerm, ...]:
    """발화(text)에 나오는 사전 낱말을 먼저 나온 순서로 limit 개까지.
    approved 는 어드민이 승인해 DB 에 있는 낱말(ADR-0049) — 파일 사전과 같은 낱말이면 파일 쪽을 쓴다."""
    lowered = text.lower()
    found: list[tuple[int, int, GlossaryTerm]] = []
    in_file = {term.term for term, _, _ in _entries()}
    extra = tuple((t, (t.term.lower(),), ()) for t in approved if t.term not in in_file)
    for term, aliases, excepts in (*_entries(), *extra):
        scan = lowered
        for x in excepts:
            scan = scan.replace(x, " " * len(x))
        hits = [(i, -len(a)) for a in aliases if (i := _word_start(scan, a)) >= 0]
        if hits:
            found.append((*min(hits), term))
    found.sort(key=lambda f: (f[0], f[1]))
    kept: list[tuple[int, int, GlossaryTerm]] = []
    for start, neg_len, term in found:
        # 더 긴 낱말 안에 든 것은 뺀다("쿠키 영상" 안의 "쿠키")
        if not any(s <= start and start - neg_len <= s - n for s, n, _ in kept):
            kept.append((start, neg_len, term))
    return tuple(t for _, _, t in kept[:limit])


def render_terms(terms: tuple[GlossaryTerm, ...]) -> str:
    """이해 모델 프롬프트에 넣을 사전 블록. 원뜻이 있으면 함께 적어 모델이 고르게 한다."""
    lines = []
    for t in terms:
        literal = f" / (원뜻) {t.literal}" if t.literal else ""
        lines.append(f"- {t.term}: (유행어) {t.meaning}{literal}")
    return "\n".join(lines)
