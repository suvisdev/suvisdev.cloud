"""한국어 제목·요약 검사 규칙 (외부 의존 없음).

영어 글(논문·연구소 블로그·릴리스·해설·커뮤니티)은 노트북 올라마 EXAONE 7.8B 로 제목을 옮기고 2~3문장으로 요약한다.
한국어 글은 요약만 한다 — 제목은 원문 그대로 둔다(11-05 시험에서 모델이 한국어 제목의 표현을 바꿨다).
모델 출력이 형식에 안 맞으면 저장하지 않는다(실패 횟수만 센다).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

MAX_TITLE = 200
MAX_SUMMARY = 600
MIN_SUMMARY = 20
_HANGUL = re.compile(r"[가-힣]")
_LETTER = re.compile(r"[A-Za-z가-힣]")
_JSON_OBJECT = re.compile(r"\{.*\}", re.S)


@dataclass(frozen=True)
class KoSummary:
    title_ko: str
    summary_ko: str


def is_korean(text: str) -> bool:
    """글자 중 한글이 30% 이상이면 한국어로 본다(영문 고유명사가 섞인 국내 기사 제목을 위해)."""
    letters = _LETTER.findall(text)
    if not letters:
        return False
    return sum(1 for ch in letters if _HANGUL.match(ch)) / len(letters) >= 0.3


def parse_title_only(raw: str, original_title: str) -> KoSummary | None:
    """내용 없는 글의 제목 번역 응답. 요약은 비워 둔다(빈 문자열 = '요약할 내용 없음', 다시 시도하지 않는다)."""
    match = _JSON_OBJECT.search(raw or "")
    if not match:
        return None
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError:
        return None
    title = data.get("title_ko") if isinstance(data, dict) else None
    if not isinstance(title, str) or not title.strip():
        return None
    # 한글이 없으면 원제를 둔다 — 이름뿐인 제목('Kimi K3')은 옮길 게 없고, 다른 영어로 바꿔 쓴 답은 믿을 수 없다
    kept = title if _HANGUL.search(title) else original_title
    return KoSummary(title_ko=" ".join(kept.split())[:MAX_TITLE], summary_ko="")


def parse_ko_summary(raw: str, original_title: str) -> KoSummary | None:
    """모델 출력(JSON) → KoSummary. 형식이 틀리거나 요약에 한글이 없으면 None."""
    match = _JSON_OBJECT.search(raw or "")
    if not match:
        return None
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict):
        return None
    title = data.get("title_ko")
    summary = data.get("summary_ko")
    if not isinstance(summary, str):
        return None
    summary = " ".join(summary.split())
    if not (MIN_SUMMARY <= len(summary) <= MAX_SUMMARY) or not _HANGUL.search(summary):
        return None
    if is_korean(original_title) or not isinstance(title, str) or not title.strip():
        title = original_title
    title = " ".join(title.split())[:MAX_TITLE]
    return KoSummary(title_ko=title, summary_ko=summary)


# ── 영상 자막 인사이트(12-17) ─────────────────────────────────
# 자막은 요약에만 쓰고 저장·노출하지 않는다. 긴 자막은 조각마다 메모를 받고 한 번 더 불러 인사이트로 합친다.
CHUNK_WORDS = 2500  # 7.8B 컨텍스트(8192) 안에 지시문·출력과 함께 들어가는 크기
# ponytail: 앞 6조각(약 15,000단어)까지만 읽는다 — 그보다 긴 에피소드는 뒷부분이 인사이트에 안 들어간다
MAX_CHUNKS = 6
MIN_INSIGHTS, MAX_INSIGHTS = 3, 5
MAX_INSIGHT = 200


def transcript_chunks(text: str) -> list[str]:
    words = text.split()[: CHUNK_WORDS * MAX_CHUNKS]
    return [" ".join(words[i : i + CHUNK_WORDS]) for i in range(0, len(words), CHUNK_WORDS)]


def _json_dict(raw: str) -> dict[str, object]:
    match = _JSON_OBJECT.search(raw or "")
    if not match:
        return {}
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def _korean_lines(items: object) -> list[str]:
    """모델이 준 문장 목록 → 한글이 든 한 줄 문장들(앞 글머리표는 뗀다). 목록이 아니면 빈 목록."""
    if not isinstance(items, list):
        return []
    lines = [" ".join(s.split()).lstrip("·•- ") for s in items if isinstance(s, str)]
    return [line[:MAX_INSIGHT] for line in lines if _HANGUL.search(line)]


def parse_notes(raw: str) -> list[str]:
    """긴 자막 한 조각의 메모."""
    return _korean_lines(_json_dict(raw).get("notes"))


def parse_insights(raw: str, original_title: str) -> KoSummary | None:
    """모델 출력 → 제목과 인사이트 줄('· ' 로 시작, 줄바꿈으로 잇는다). 3개 미만이면 None."""
    data = _json_dict(raw)
    insights = _korean_lines(data.get("insights"))[:MAX_INSIGHTS]
    if len(insights) < MIN_INSIGHTS:
        return None
    title = data.get("title_ko")
    if is_korean(original_title) or not isinstance(title, str) or not title.strip():
        title = original_title
    return KoSummary(
        title_ko=" ".join(title.split())[:MAX_TITLE],
        summary_ko="\n".join(f"· {line}" for line in insights),
    )
