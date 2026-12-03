"""영화 검색 평가셋 만들기 — 질문 → 정답 영화(2026-12-03).

`eval_embedding_models.py`의 정답은 장르 태그(한 장르에 수백 편)라 모델끼리의 순위만 가른다.
여기서는 정답이 영화 단위인 질문을 만든다.

- plot  : 줄거리를 보고 로컬 EXAONE 3.5 7.8B가 "제목이 기억 안 나는 사람의 질문"을 쓴다. 정답 1편.
          제목이 질문에 들어가면 버린다.
- actor : 문서의 `출연:` 줄에서 3편 이상 나온 배우 이름으로 만든 질문. 정답은 그 배우가 적힌 문서 전부이고,
          평가할 때의 코퍼스에서 다시 구한다.

코퍼스는 운영 DB에서 읽기 전용으로 내보낸다(임베딩 포함 약 48MB라 git에 넣지 않는다):
  docker exec suvisdev-db-1 psql -U suvisdev -d suvisdev -At -c "select json_build_object('ref',source_ref,'title',title,'content',content,'emb',embedding::text) from hub_knowledge where source='mova_movie' order by id" > corpus.jsonl

이 스크립트는 초안을 만든다. 저장소의 평가셋(`apps/mova/_docs/retrieval_eval_questions.jsonl`)은
초안을 사람이 읽고 여러 영화에 맞을 만큼 두루뭉술한 질문을 뺀 것이라, 다시 돌려도 같은 파일이 나오지 않는다
(뺀 문항은 `MOVA_RETRIEVAL_RUNLOG.md`).

Usage (suvisdev 폴더에서):
  python3 scripts/build_movie_retrieval_evalset.py --corpus corpus.jsonl --out draft.jsonl
"""

from __future__ import annotations

import argparse
import json
import random
import re
import urllib.request
from pathlib import Path

_PROMPT = """아래는 어떤 영화의 줄거리입니다. 이 영화를 봤지만 제목이 기억나지 않는 사람이 영화 추천 챗봇에게 \
물어볼 질문을 한 문장으로 쓰세요.
- 영화 제목은 쓰지 않습니다.
- 그 영화의 제목을 묻습니다. 비슷한 다른 영화를 추천해 달라고 하지 않습니다.
- 줄거리 문장을 그대로 옮기지 말고, 기억나는 내용을 자기 말로 짧게 설명하듯 씁니다.
- 질문만 출력합니다.

줄거리: {synopsis}"""


def _ask(model: str, prompt: str) -> str:
    req = urllib.request.Request(
        "http://localhost:11434/api/generate",
        data=json.dumps(
            {"model": model, "prompt": prompt, "stream": False, "options": {"temperature": 0.7}}
        ).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        lines = str(json.loads(r.read())["response"]).strip().strip('"').splitlines()
        return lines[0].strip() if lines else ""


def _synopsis(content: str) -> str:
    """배치 색인은 `줄거리: …` 줄, 임포트 훅(`_ingest_to_hub`)은 표지 없이 첫 줄에 줄거리를 둔다."""
    if m := re.search(r"줄거리: (.+)", content, re.S):
        return m.group(1).strip()
    # 표지 없는 줄거리는 여러 줄일 수 있다 — 첫 표지 줄(장르 등) 앞까지 전부.
    return re.split(r"^(?:개봉|장르|출연|감독): ", content, maxsplit=1, flags=re.M)[0].strip()


def _title_words(title: str) -> list[str]:
    return [w for w in re.split(r"[\s:·\-,!?.'\"]+", title.lower()) if len(w) >= 2 and w != "영화"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", required=True)
    ap.add_argument(
        "--out", type=Path, required=True, help="초안 파일. 읽고 고른 뒤 평가셋으로 쓴다"
    )
    ap.add_argument("--model", default="exaone3.5:7.8b")
    ap.add_argument("--plot", type=int, default=120)
    ap.add_argument("--actor", type=int, default=40)
    ap.add_argument("--seed", type=int, default=20261203)
    args = ap.parse_args()

    # 평가기(eval_movie_retrieval.py)와 같은 문서만 — 임베딩이 없는 문서는 운영 검색에도 안 나온다.
    docs = [d for line in open(args.corpus, encoding="utf-8") if (d := json.loads(line))["emb"]]
    rng = random.Random(args.seed)
    out: list[dict[str, object]] = []

    with_plot = [(d, syn) for d in docs if len(syn := _synopsis(d["content"])) >= 80]
    rng.shuffle(with_plot)
    for d, synopsis in with_plot:
        if len(out) >= args.plot:
            break
        q = _ask(args.model, _PROMPT.format(synopsis=synopsis[:600]))
        low = q.lower()
        title = re.sub(
            r"\s+", "", d["title"]
        ).lower()  # 대소문자만 다른 노출("JOKER"/"Joker")도 잡는다
        # 시리즈 제목도 노출이다: "모탈 컴뱃 2" → "모탈컴뱃", "듄: 파트 2" → "듄"(한 글자는 아래 따옴표 규칙).
        series = re.sub(r"\d+$", "", title.split(":")[0])
        # "비슷한 영화 추천해 줘"는 이 영화가 정답이 아니다 — 버린다.
        if (
            not 12 <= len(q) <= 90
            or re.search(r"비슷한|추천|다른 영화", q)
            or (len(series) >= 2 and series in re.sub(r"\s+", "", low))
            # 제목의 낱말("트리플 엑스 리턴즈"의 "트리플")도 노출로 본다. "영화"는 어느 질문에나 있어 뺀다.
            or any(w in low for w in _title_words(d["title"]))
            # 한 글자 제목·시리즈명("괴", "듄: 파트 2"의 "듄")은 본문 낱말과 겹치니 따옴표로 인용했을 때만
            # 노출로 본다.
            or (len(series) == 1 and re.search(f"['\"‘“]{re.escape(series)}['\"’”]", low))
        ):
            print(f"버림: {d['title']} → {q[:60]}")
            continue
        out.append({"type": "plot", "q": q, "answers": [d["ref"]]})
        print(f"plot {len(out)}: {d['title']} → {q}")

    by_actor: dict[
        str, set[str]
    ] = {}  # 한 영화에 같은 이름이 두 번 적힌 경우가 있어 편수는 집합으로 센다
    for d in docs:
        if m := re.search(r"^출연: (.+)$", d["content"], re.M):
            for name in m.group(1).split(", "):
                by_actor.setdefault(name.strip(), set()).add(d["ref"])
    actors = sorted(n for n, refs in by_actor.items() if len(refs) >= 3)
    for name in rng.sample(actors, min(args.actor, len(actors))):
        # 정답은 저장하지 않는다 — 평가기가 그때의 코퍼스 `출연:` 줄에서 다시 구한다(새 출연작 반영).
        out.append({"type": "actor", "q": f"{name} 나온 영화 추천해줘", "actor": name})

    # 코퍼스가 비었거나 모자라면 기존 평가셋을 덮어쓰지 않는다.
    if len(out) < args.plot + args.actor:
        raise SystemExit(f"{len(out)}문항뿐이라 저장하지 않는다(코퍼스 확인).")
    with open(args.out, "w", encoding="utf-8") as f:
        for i, q in enumerate(out, 1):
            f.write(json.dumps({"id": f"q{i:03d}", **q}, ensure_ascii=False) + "\n")
    print(f"{len(out)}문항 → {args.out}")


if __name__ == "__main__":
    main()
