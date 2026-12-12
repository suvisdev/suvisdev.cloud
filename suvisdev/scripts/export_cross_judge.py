"""분위기 문항 교차 판정 — 다른 판정자에게 보낼 글을 만들고, 돌려받은 판정을 우리 판정과 비교한다(2026-12-12).

보낼 글에는 질문·판정 기준·후보("ID:제목(연도)", ID 순)만 넣는다. 우리 판정·검색 순위·어느 검색이 넣었는지는
넣지 않는다 — 보여 주면 판정이 따라온다. 한 묶음이 4,000자를 넘지 않게 나눈다(쪽지 길이 제한).

후보 목록은 `eval_chat_candidates.py --out`이 만든 파일이다. 돌려받는 형식은 문항마다 한 줄:
  s03: 1249, 5317        ← 관련 있다고 본 영화 ID(없으면 `s03:`만)

Usage (suvisdev 폴더에서):
  python scripts/export_cross_judge.py --candidates cand.json s03 s04 s15
  python scripts/export_cross_judge.py --candidates cand.json --compare returned.txt --judge-family gemini
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

_DOCS = Path(__file__).resolve().parents[1] / "apps" / "mova" / "_docs"
_LIMIT = 4000
_OUR_FAMILY = "claude"  # 지금 정답 파일을 만든 판정자 계열
_HEAD = (
    "영화 추천 질문마다 아래 후보 중 판정 기준에 맞는 영화를 골라 주세요. 애매하면 관련 없음으로 봅니다.\n"
    "답은 문항마다 한 줄: `문항ID: 영화ID, 영화ID` (없으면 `문항ID:`만)\n"
)


def _questions() -> dict[str, dict]:
    lines = (_DOCS / "retrieval_eval_mood.jsonl").read_text(encoding="utf-8").splitlines()
    return {q["id"]: q for q in map(json.loads, filter(None, lines))}


def _export(ids: list[str], candidates: dict[str, list]) -> list[str]:
    questions = _questions()
    blocks = []
    for qid in ids:
        rows = sorted(candidates[qid], key=lambda c: int(c[0]))
        listed = "\n".join(f"{c[0]}:{c[1]}({c[2]})" for c in rows)
        q = questions[qid]
        blocks.append(f"[{qid}] 질문: {q['q']}\n판정 기준: {q['criterion']}\n후보:\n{listed}\n")
    bundles, current = [], _HEAD
    for block in blocks:
        if len(current) + len(block) + 1 > _LIMIT and current != _HEAD:
            bundles.append(current)
            current = _HEAD
        current += "\n" + block
    return [*bundles, current]


def _compare(returned: str, candidates: dict[str, list], family: str) -> None:
    questions = _questions()
    judged = json.loads((_DOCS / "retrieval_eval_mood_judged.json").read_text(encoding="utf-8"))
    if family == _OUR_FAMILY:
        print(f"판정자가 우리와 같은 계열({family})이다 — 독립 검증이 아니다(참고용).")
    print("문항  우리 편수  상대 편수  차이  갈린 영화")
    for line in returned.splitlines():
        if not (m := re.match(r"\s*\[?(\w+)\]?\s*:(.*)", line)) or m.group(1) not in candidates:
            continue
        qid = m.group(1)
        theirs = set(re.findall(r"\d+", m.group(2)))
        titles = {c[0]: f"{c[1]}({c[2]})" for c in candidates[qid]}
        known = judged.get(qid, {})
        ours = {i for i in titles if i in questions[qid].get("relevant", []) or known.get(i) == 1}
        split = [
            f"{titles[i]}[{'우리만' if i in ours else '상대만'}]"
            for i in sorted(ours ^ (theirs & set(titles)), key=int)
        ]
        print(
            f"{qid:5} {len(ours):>4} {len(theirs & set(titles)):>9} {len(theirs & set(titles)) - len(ours):>+6}  {', '.join(split)}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("ids", nargs="*", help="보낼 문항 ID")
    parser.add_argument(
        "--candidates", required=True, type=Path, help="--out 으로 저장한 후보 파일"
    )
    parser.add_argument("--compare", type=Path, help="돌려받은 판정(문항마다 한 줄)")
    parser.add_argument(
        "--judge-family", default="", help="돌려준 판정자의 모델 계열(claude·gemini·qwen 등)"
    )
    args = parser.parse_args()
    candidates = json.loads(args.candidates.read_text(encoding="utf-8"))
    if args.compare:
        if not args.judge_family:
            parser.error(
                "--compare 에는 --judge-family 가 필요하다(같은 계열이면 독립 검증이 아니다)."
            )
        _compare(args.compare.read_text(encoding="utf-8"), candidates, args.judge_family.lower())
        return
    bundles = _export(args.ids, candidates)
    for n, bundle in enumerate(bundles, 1):
        print(f"===== 묶음 {n}/{len(bundles)} ({len(bundle)}자) =====\n{bundle}")


if __name__ == "__main__":
    main()
