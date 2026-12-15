"""추천 근거 문장 — 고른 영화가 어느 검색으로 후보에 들어왔는지를 사실대로 적는다(2026-12-15 사용자).

추천 모델의 답은 반영하지 못한 조건도 반영한 것처럼 쓸 수 있다("아름다운 여자배우가 출연하는 액션 스릴러" —
외모 정보는 없고 장르 태그로만 골랐음). 근거는 모델이 아니라 후보의 `match_type`과 의도에서 만든다.
"""

from __future__ import annotations

from typing import Any


def _eun_neun(word: str) -> str:
    last = word.rstrip()[-1:]
    has_final = "가" <= last <= "힣" and (ord(last) - ord("가")) % 28 > 0
    return "은" if has_final else "는"


def looks_notice(gender: str | None) -> str:
    """외모를 물었을 때 첫 문장 — 기준을 정할 수 없어 인기도로 대신했다고 돌려 말한다(2026-12-15 사용자)."""
    who = {"female": "여배우", "male": "남배우"}.get(gender or "", "배우")
    return (
        f"외모의 기준은 보는 사람마다 달라서 제가 따질 수는 없어요. "
        f"대신 요즘 인기가 많은 {who}가 주연인 작품으로 골라 봤어요."
    )


def _reason(match_type: str, genres: list[str], actors: list[str], lead: str) -> str | None:
    genre = f"{'·'.join(genres)} 장르가 맞아서" if genres else "질문 낱말과 태그가 맞아서"
    actor = f"{'·'.join(actors)} 출연작" if actors else "찾은 배우의 출연작"
    return {
        "keyword": genre,
        "tag": genre,
        "actor": f"{actor}이라서",
        "actor+keyword": f"{actor}이면서 {genre}",
        "lead_popularity": f"{lead} 주연이라서"
        if lead
        else None,  # "요즘 인기"는 안내 문장이 한 번 말한다
        "semantic": "질문 내용과 줄거리·분위기가 비슷해서",
        "title": "제목이 맞아서",
        "fuzzy": "제목이 비슷해서",
        "hard_filter": "요청한 연도·나라 조건에 맞는 인기작이라서",
        "popular_fallback": "조건에 딱 맞는 영화가 없어 인기작 중에서",
    }.get(match_type)


def recommendation_basis(recs: list[Any], catalog: list[Any], intent: dict[str, Any]) -> str:
    """고른 영화마다 근거를 한 문장으로(예: 『A』는 액션 장르가 맞아서, 『B』는 … 골랐어요). 근거를 모르면 빈 문자열."""
    must = (intent.get("search_filters") or {}).get("must") or {}
    actors = [str(a) for a in must.get("actors") or []]
    by_id = {str(c.id): c for c in catalog}
    by_title = {c.title: c for c in catalog}
    parts = []
    for rec in recs:
        cand = by_id.get(str(rec.movie_id)) or by_title.get(rec.title)
        if cand is None:
            continue
        have = {g.strip() for g in (cand.genres or "").split(",")}
        genres = [str(g) for g in must.get("genres") or [] if g in have]
        reason = _reason(cand.match_type, genres, actors, getattr(cand, "lead", ""))
        if reason:
            parts.append(f"『{rec.title}』{_eun_neun(rec.title)} {reason}")
    return ", ".join(parts) + " 골랐어요." if parts else ""
