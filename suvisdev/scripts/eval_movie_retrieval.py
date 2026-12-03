"""영화 검색 평가 — 질문 → 정답 영화, Hit@1·Hit@8·MRR@8(2026-12-03).

평가셋은 `apps/mova/_docs/retrieval_eval_questions.jsonl`(만드는 법과 코퍼스 내보내기는
`build_movie_retrieval_evalset.py`). 운영 검색(`HubRagInteractor.search_movies`)과 같은 조건으로 잰다:
저장된 문서 임베딩, 질문 임베딩은 올라마 `bge-m3-cpu`, 상위 8편.

방식(`--mode`):
  vector  코사인 정확 정렬 상위 8(HNSW 근사가 없을 때의 상한)
  db      운영 검색 단계 그대로: 운영 DB에 같은 SQL(출처 필터, HNSW 근사, LIMIT 8)을 읽기 전용으로 던진다.
          질문 원문을 임베딩한다 — 채팅은 이해 단계가 다듬은 `refined_query`를 넣으므로(없으면 원문)
          채팅 전체의 기준선이 아니라 검색 단계만의 기준선이다.
          `--ef-search N`을 주면 같은 스냅샷에서 기본값(40)과 N 두 가지를 재서 표 두 개를 낸다.
          노트북의 `suvisdev-db-1` 필요.
  bm25    kiwi 형태소(명사·동사·형용사·외국어·숫자) BM25
  hybrid  두 순위를 RRF(k=60)로 합침, 각 상위 50

Usage (suvisdev 폴더에서, 운영 의존성과 분리해 uv로):
  uv run --no-project --with numpy --with kiwipiepy --with rank-bm25 \\
    python scripts/eval_movie_retrieval.py --corpus corpus.jsonl --mode hybrid
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import urllib.request
from collections import defaultdict
from pathlib import Path

import numpy as np

_QUESTIONS = (
    Path(__file__).resolve().parents[1]
    / "apps"
    / "mova"
    / "_docs"
    / "retrieval_eval_questions.jsonl"
)
_K = 8
_POOL = 50
_MIN_SCORE = 0.15  # hub_rag_interactor._MIN_HIT_SCORE와 같은 값
_RRF_K = 60
_TAGS = ("NNG", "NNP", "VV", "VA", "SL", "SN", "XR")


def _embed(texts: list[str], model: str) -> np.ndarray:
    req = urllib.request.Request(
        "http://localhost:11434/api/embed",
        data=json.dumps({"model": model, "input": texts}).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=600) as r:
        return np.array(json.loads(r.read())["embeddings"], dtype=np.float32)


def _psql(sql: str) -> list[list[str]]:
    """운영 DB 컨테이너에 읽기 전용 질의, 행마다 열 목록. SQL 오류는 0건이 아니라 실패로 멈춘다.

    행을 돌려받는 질의는 `copy (...) to stdout`으로 쓴다 — 본문의 줄바꿈이 \\n으로 이스케이프되고 열은 탭으로
    나뉜다. 안의 질의는 최상위 질의와 똑같이 계획된다."""
    cmd = ["docker", "exec", "-i", "suvisdev-db-1", "psql", "-q", "-v", "ON_ERROR_STOP=1"]
    cmd += ["-U", "suvisdev", "-d", "suvisdev", "-At"]
    out = subprocess.run(cmd, input=sql, capture_output=True, text=True, check=True).stdout
    # splitlines()는 U+2028 같은 유니코드 줄 구분자에서도 끊는다 — COPY의 행 구분자인 \n으로만 나눈다
    return [line.split("\t") for line in out.split("\n")]


def _rrf(rankings: list[list[str]]) -> list[str]:
    score: dict[str, float] = defaultdict(float)
    for ranking in rankings:
        for rank, doc in enumerate(ranking):
            score[doc] += 1.0 / (_RRF_K + rank + 1)
    return sorted(score, key=lambda d: -score[d])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--mode", choices=("vector", "db", "bm25", "hybrid"), default="vector")
    ap.add_argument("--embed-model", default="bge-m3-cpu")
    ap.add_argument("--ef-search", type=int, help="db 방식에서만: hnsw.ef_search")
    ap.add_argument("--misses", action="store_true", help="1위가 틀린 문항을 찍는다")
    args = ap.parse_args()

    # 운영 검색처럼 임베딩이 없는 문서는 뺀다(`embedding IS NOT NULL`).
    docs = [d for line in open(args.corpus, encoding="utf-8") if (d := json.loads(line))["emb"]]
    questions = [json.loads(line) for line in open(_QUESTIONS, encoding="utf-8")]
    refs = [d["ref"] for d in docs]
    if args.mode != "bm25":
        # 질문 임베딩 모델이 저장된 문서 벡터와 같은 공간인지: 문서를 색인 때처럼(제목\n본문) 다시
        # 임베딩해 저장 벡터와 거의 같아야 한다(bge-m3-cpu는 0.9999). 다른 모델이면 점수가 무의미하다.
        # 줄거리 문항의 정답 문서 전부 + 나머지에서 고르게 뽑은 문서를 본다.
        # ponytail: 전부 보면 CPU로 18분(3,493편). 부분 재색인으로 모델이 섞였다고 의심되면 코퍼스를
        # 다시 색인한 뒤 잰다.
        answer_refs = {r for q in questions if q["type"] == "plot" for r in q["answers"]}
        sample = [d for d in docs if d["ref"] in answer_refs] + docs[:: max(1, len(docs) // 40)]
        again = _embed([f"{d['title']}\n{d['content']}" for d in sample], args.embed_model)
        stored = np.array([json.loads(d["emb"]) for d in sample], dtype=np.float32)
        if again.shape != stored.shape:
            sys.exit(f"{args.embed_model}의 차원이 저장된 문서 벡터와 다르다.")
        sims = (
            (again * stored).sum(1) / np.linalg.norm(again, axis=1) / np.linalg.norm(stored, axis=1)
        )
        if not (sims >= 0.99).all():  # NaN(영벡터)도 실패로
            sys.exit(f"{args.embed_model}이 문서를 색인한 모델과 다르다(유사도 {sims.min():.3f}).")
    # actor 문항의 정답은 지금 코퍼스의 `출연:` 줄에서 구한다 — 나중에 색인된 출연작도 정답이다.
    by_actor: dict[str, list[str]] = defaultdict(list)
    for d in docs:
        if m := re.search(r"^출연: (.+)$", d["content"], re.M):
            for name in m.group(1).split(", "):
                by_actor[name.strip()].append(d["ref"])
    for q in questions:
        if "actor" in q:
            q["answers"] = by_actor[q["actor"]]
    # 코퍼스를 다시 내보냈는데 정답 영화가 빠졌으면 검색 탓이 아니다 — 재지 않고 멈춘다.
    if empty := [q["id"] for q in questions if not q["answers"]]:
        sys.exit(f"정답이 없는 문항: {empty[:10]} — 코퍼스에서 그 배우의 출연 표기가 사라졌다.")
    if gone := sorted({a for q in questions for a in q["answers"]} - set(refs)):
        sys.exit(f"정답 영화 {len(gone)}편이 코퍼스에 없다(삭제됐거나 임베딩 없음): {gone[:10]}")

    rankings: list[list[list[str]]] = [[] for _ in questions]  # 질문마다 방식별 문서 ref 순위
    runs = {args.mode: rankings}  # 표 하나에 순위 묶음 하나. db + --ef-search면 표가 둘
    if args.mode == "db":
        # 대조와 검색을 한 스냅샷(REPEATABLE READ)에서 한다 — 재는 도중 들어온 행은 결과에 안 보인다.
        # ponytail: 스냅샷은 HNSW 그래프의 탐색 경로까지 고정하진 못한다. 재는 동안 색인(영화 임포트·
        # 포트폴리오 재색인)이 돌면 근사 검색 결과가 흔들릴 수 있으니 그런 작업이 없을 때 돌린다.
        # 정답(특히 actor)은 코퍼스에서 구했으므로 운영 DB의 문서·임베딩이 코퍼스와 다르면 다시 내보낸다.
        # 탐색 폭 비교도 같은 스냅샷에서: 기본값으로 한 바퀴, `--ef-search`가 있으면 넓혀서 한 바퀴 더.
        # (HNSW 색인에는 portfolio_doc도 같이 들어 있어, 따로 재면 그 사이 재색인이 차이로 섞인다.)
        sql = [
            "begin isolation level repeatable read read only;",
            "copy (select source_ref, md5(title || content || embedding::text) from hub_knowledge "
            "where source='mova_movie' and embedding is not null) to stdout;",
        ]
        vectors = [
            str(vec.tolist()) for vec in _embed([q["q"] for q in questions], args.embed_model)
        ]
        for ef in (None, args.ef_search) if args.ef_search else (None,):
            if ef:
                sql.append(f"set local hnsw.ef_search={ef};")
            for n, v in enumerate(vectors):
                # hub_knowledge_repository.search가 내는 SQL 그대로(행 전체 + 거리를 최상위에서 정렬)
                # — 고르는 열이 다르면 플래너가 다른 실행 계획을 고를 수 있다. 하한(0.15)은 운영처럼
                # 받은 뒤에 거른다.
                query = (
                    f"select source_ref, embedding <=> '{v}' as distance, * from hub_knowledge "
                    f"where embedding is not null and source='mova_movie' "
                    f"order by embedding <=> '{v}' limit {_K}"
                )
                if n == 0:  # 탐색 폭마다 실행 계획 한 번 — HNSW를 안 타면 근사 검색 점수가 아니다
                    sql.append(f"select '#';explain {query};")
                sql.append(f"select '#';copy ({query}) to stdout;")
        blocks: list[list[list[str]]] = [[]]
        for row in _psql("\n".join(sql)):
            if row == ["#"]:
                blocks.append([])
            elif row != [""]:
                blocks[-1].append(row)
        live, *results = blocks
        local = {
            (d["ref"], hashlib.md5((d["title"] + d["content"] + d["emb"]).encode()).hexdigest())
            for d in docs
        }
        if {tuple(r) for r in live} != local:
            sys.exit("운영 DB와 코퍼스가 다르다(문서나 임베딩이 바뀜). 코퍼스를 다시 내보낸다.")
        if args.ef_search:
            runs[f"db ef_search={args.ef_search}"] = [[] for _ in questions]
        per_run = len(questions) + 1  # 실행 계획 + 문항
        labels = list(runs)
        for i, block in enumerate(results):
            label = labels[i // per_run]
            if i % per_run == 0:
                # 탐색 폭에 따라 플래너가 순차 스캔(정확 정렬)을 고를 수 있으니, 어느 쪽이었는지 찍어
                # 점수를 잘못 읽지 않게 한다.
                scans = [r[0].strip().lstrip("-> ") for r in block if " Scan " in f" {r[0]} "]
                print(f"{label}: {' / '.join(s.split('  (')[0] for s in scans)}")
                continue
            runs[label][i % per_run - 1].append(
                [r[0] for r in block if 1 - float(r[1]) >= _MIN_SCORE]
            )
    if args.mode in ("vector", "hybrid"):
        emb = np.array([json.loads(d["emb"]) for d in docs], dtype=np.float32)
        emb /= np.linalg.norm(emb, axis=1, keepdims=True)
        q_emb = _embed([q["q"] for q in questions], args.embed_model)
        q_emb /= np.linalg.norm(q_emb, axis=1, keepdims=True)
        for i, row in enumerate(q_emb @ emb.T):
            rankings[i].append([refs[j] for j in np.argsort(-row)[:_POOL] if row[j] >= _MIN_SCORE])
    if args.mode in ("bm25", "hybrid"):
        from kiwipiepy import Kiwi
        from rank_bm25 import BM25Okapi

        kiwi = Kiwi()

        def words(text: str) -> list[str]:
            return [t.form for t in kiwi.tokenize(text) if t.tag in _TAGS]

        bm25 = BM25Okapi([words(f"{d['title']}\n{d['content']}") for d in docs])
        for i, q in enumerate(questions):
            scores = bm25.get_scores(words(q["q"]))
            rankings[i].append([refs[j] for j in np.argsort(-scores)[:_POOL] if scores[j] > 0])

    for label, ranked in runs.items():
        stats: dict[str, list[tuple[float, float, float]]] = defaultdict(list)
        for q, ranks in zip(questions, ranked, strict=True):
            top = (ranks[0] if len(ranks) == 1 else _rrf(ranks))[:_K]
            answers = set(q["answers"])
            first = next((r for r, ref in enumerate(top) if ref in answers), None)
            row = (
                float(first == 0),
                float(first is not None),
                0.0 if first is None else 1 / (first + 1),
            )
            stats[q["type"]].append(row)
            stats["전체"].append(row)
            if args.misses and first != 0:
                title = next((d["title"] for d in docs if top and d["ref"] == top[0]), "(없음)")
                print(
                    f"  {q['id']} 정답 순위 {None if first is None else first + 1} | 1위 {title} | {q['q']}"
                )

        print(f"mode={label} 문서 {len(docs)}편")
        print(f"{'유형':8} {'문항':>4} {'Hit@1':>7} {'Hit@8':>7} {'MRR@8':>7}")
        for name, rows in stats.items():
            h1, h8, mrr = (sum(col) / len(rows) for col in zip(*rows, strict=True))
            print(f"{name:8} {len(rows):>4} {h1:>7.3f} {h8:>7.3f} {mrr:>7.3f}")


if __name__ == "__main__":
    assert _rrf([["1", "2", "3"], ["3", "1", "4"]])[:2] == [
        "1",
        "3",
    ]  # 두 순위 모두 앞쪽인 문서가 먼저
    main()
