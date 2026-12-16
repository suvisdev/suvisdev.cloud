"""영화 검색 평가 — 질문 → 정답 영화, Hit@1·Hit@8·MRR@8(2026-12-03).

평가셋은 `apps/mova/_docs/retrieval_eval_questions.jsonl`(만드는 법과 코퍼스 내보내기는
`build_movie_retrieval_evalset.py`). 운영 검색(`HubRagInteractor.search_movies`)과 같은 조건으로 잰다:
저장된 문서 임베딩, 질문 임베딩은 올라마 `bge-m3-cpu`, 상위 8편.

방식(`--mode`):
  vector  코사인 정확 정렬 상위 8(HNSW 근사가 없을 때의 상한)
  db      운영 검색 단계 그대로: 운영 DB에 같은 SQL(출처 필터, 정확 정렬, LIMIT 8)을 읽기 전용으로 던진다.
          질문 원문을 임베딩한다 — 채팅은 이해 단계가 다듬은 `refined_query`를 넣으므로(없으면 원문)
          채팅 전체의 기준선이 아니라 검색 단계만의 기준선이다.
          노트북의 `suvisdev-db-1` 필요.
  bm25    kiwi 형태소(명사·동사·형용사·외국어·숫자) BM25
  hybrid  두 순위를 RRF(k=60)로 합침, 각 상위 50

리랭커(`--rerank 모델`, vector 방식만, 12-09): 벡터 상위 `--pool`편을 크로스 인코더(sentence-transformers,
CPU 8스레드 또는 `--device cuda` fp16)가 질문과 "제목\n문서" 한 쌍씩 다시 채점해 순서를 바꾼다. 질문당 지연도 찍는다.
  uv run --no-project --with numpy --with sentence-transformers --with torch \\
    --index https://download.pytorch.org/whl/cpu --index-strategy unsafe-best-match \\
    python scripts/eval_movie_retrieval.py --corpus corpus.jsonl --set mood --rerank BAAI/bge-reranker-v2-m3

평가셋(`--set`):
  plot  기본. 줄거리·배우 문항(정답 영화 단위) — Hit@1·Hit@8·MRR@8
  mood  `retrieval_eval_mood.jsonl`(12-06): 운영 대화 기록의 분위기·장르 질문. 정답이 여러 편이라 세 방식(vector·
        bm25·hybrid) 상위 8편을 모아 한 명이 판정한 목록(`relevant`)으로 P@8을 본다. 판정하지 않은 영화는 관련 없음으로
        친다 — 다른 방식(예: 색인 문장 바꾼 뒤)을 잴 때 새로 올라온 영화는 판정을 더해야 공정하다.

Usage (suvisdev 폴더에서, 운영 의존성과 분리해 uv로):
  uv run --no-project --with numpy --with kiwipiepy --with rank-bm25 \\
    python scripts/eval_movie_retrieval.py --corpus corpus.jsonl --mode hybrid
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.request
from collections import defaultdict
from pathlib import Path

import numpy as np

_DOCS = Path(__file__).resolve().parents[1] / "apps" / "mova" / "_docs"
_SETS = {
    "plot": _DOCS / "retrieval_eval_questions.jsonl",
    "mood": _DOCS / "retrieval_eval_mood.jsonl",
    "holdout": _DOCS / "retrieval_eval_holdout.jsonl",
    "holdout_mood": _DOCS / "retrieval_eval_holdout_mood.jsonl",  # 판정 전 — --dump로 후보 뽑기용
}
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
    ap.add_argument("--set", choices=tuple(_SETS), default="plot")
    ap.add_argument("--misses", action="store_true", help="1위가 틀린 문항을 찍는다")
    ap.add_argument(
        "--rerank",
        help="벡터 상위 --pool편을 다시 채점할 크로스 인코더(Hugging Face 이름) 또는 llama-server 주소"
        "(http..., 키는 RERANKER_API_KEY)",
    )
    ap.add_argument(
        "--pool",
        type=int,
        default=30,  # 운영 HubRagInteractor._RERANK_POOL과 같게
        help="리랭커에 넘길 벡터 후보 수",
    )
    ap.add_argument("--device", default="cpu", help="리랭커 장치(cpu·cuda) — cuda면 fp16")
    ap.add_argument(
        "--dump", help="문항별 상위 8편(ref)을 이 jsonl에 쓴다 — 새로 올라온 영화 판정용"
    )
    args = ap.parse_args()
    if args.rerank and args.mode != "vector":
        ap.error("--rerank는 --mode vector에서만 쓴다")

    # 운영 검색처럼 임베딩이 없는 문서는 뺀다(`embedding IS NOT NULL`).
    docs = [d for line in open(args.corpus, encoding="utf-8") if (d := json.loads(line))["emb"]]
    questions = [json.loads(line) for line in open(_SETS[args.set], encoding="utf-8")]
    for q in questions:
        if "relevant" in q:  # mood 셋: 판정한 관련 영화 목록이 곧 정답
            q["answers"] = q["relevant"]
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
    # 기준이 장르뿐인 분위기 문항(`judge_genre`)은 판정 목록 대신 색인의 `장르:` 줄로 판정한다(12-12,
    # 색인 장르 줄은 tags 테이블과 3,499편 모두 같다).
    by_genre: dict[str, list[str]] = defaultdict(list)
    for d in docs:
        if m := re.search(r"^장르: (.+)$", d["content"], re.M):
            for name in m.group(1).split(", "):
                by_genre[name.strip()].append(d["ref"])
    for q in questions:
        if "actor" in q:
            q["answers"] = by_actor[q["actor"]]
        if "judge_genre" in q:
            q["answers"] = by_genre[q["judge_genre"]]
    # 코퍼스를 다시 내보냈는데 정답 영화가 빠졌으면 검색 탓이 아니다 — 재지 않고 멈춘다.
    # 판정 전 셋(relevant가 빈 분위기 문항)은 --dump로 판정할 후보를 뽑는 데 쓴다 — 멈추지 않는다
    unjudged_ids = {
        q["id"] for q in questions if "relevant" in q and not q["relevant"] and not q.get("judged")
    }
    if unjudged := [
        q["id"] for q in questions if "relevant" in q and not q["relevant"] and not q.get("judged")
    ]:
        if not args.dump:  # 판정 전 문항의 0점은 검색 실패가 아니다 — 점수표를 내지 않는다
            sys.exit(
                f"판정 전 문항 {len(unjudged)}개({unjudged[:5]}) — 후보를 뽑으려면 --dump 를 붙인다."
            )
    if empty := [q["id"] for q in questions if not q["answers"] and "relevant" not in q]:
        sys.exit(f"정답이 없는 문항: {empty[:10]} — 코퍼스에서 그 배우의 출연 표기가 사라졌다.")
    if gone := sorted({a for q in questions for a in q["answers"]} - set(refs)):
        sys.exit(f"정답 영화 {len(gone)}편이 코퍼스에 없다(삭제됐거나 임베딩 없음): {gone[:10]}")

    rankings: list[list[list[str]]] = [[] for _ in questions]  # 질문마다 방식별 문서 ref 순위
    best_chunk: list[dict[str, int]] = [
        {} for _ in questions
    ]  # 질문마다 영화 ref → 가장 가까운 청크 번호
    runs = {args.mode: rankings}
    if args.mode == "db":
        # 대조와 검색을 한 스냅샷(REPEATABLE READ)에서 한다 — 재는 도중 들어온 행은 결과에 안 보인다.
        # 정답(특히 actor)은 코퍼스에서 구했으므로 운영 DB의 문서·임베딩이 코퍼스와 다르면 다시 내보낸다.
        sql = [
            "begin isolation level repeatable read read only;",
            "copy (select source_ref, md5(title || content || embedding::text) from hub_knowledge "
            "where source='mova_movie' and embedding is not null) to stdout;",
        ]
        vectors = [
            str(vec.tolist()) for vec in _embed([q["q"] for q in questions], args.embed_model)
        ]
        for n, v in enumerate(vectors):
            # hub_knowledge_repository.search가 내는 SQL 그대로(행 전체 + 거리, `+ 0`으로 정확 정렬).
            # 하한(0.15)은 운영처럼 받은 뒤에 거른다.
            query = (
                f"select source_ref, embedding <=> '{v}' as distance, * from hub_knowledge "
                f"where embedding is not null and source='mova_movie' "
                f"order by (embedding <=> '{v}') + 0 limit {_K}"
            )
            if n == 0:  # 실행 계획 한 번 — 운영 SQL이 실제로 어떤 스캔을 타는지 찍는다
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
        per_run = len(questions) + 1  # 실행 계획 + 문항
        labels = list(runs)
        for i, block in enumerate(results):
            label = labels[i // per_run]
            if i % per_run == 0:
                scans = [r[0].strip().lstrip("-> ") for r in block if " Scan " in f" {r[0]} "]
                print(f"{label}: {' / '.join(s.split('  (')[0] for s in scans)}")
                continue
            runs[label][i % per_run - 1].append(
                [r[0] for r in block if 1 - float(r[1]) >= _MIN_SCORE]
            )
    pool = max(_POOL, args.pool)  # 리랭커에 넘길 후보보다 적게 자르지 않는다
    if args.mode in ("vector", "hybrid"):
        emb = np.array([json.loads(d["emb"]) for d in docs], dtype=np.float32)
        emb /= np.linalg.norm(emb, axis=1, keepdims=True)
        q_emb = _embed([q["q"] for q in questions], args.embed_model)
        q_emb /= np.linalg.norm(q_emb, axis=1, keepdims=True)
        for i, row in enumerate(q_emb @ emb.T):
            # 한 영화에 청크가 여럿이면(기사 청크 실험) 가장 높은 청크 하나로 친다
            for j in np.argsort(-row):  # 영화 수가 찰 때까지(청크가 많은 영화가 자리를 먹지 않게)
                if row[j] < _MIN_SCORE or len(best_chunk[i]) >= pool:
                    break
                best_chunk[i].setdefault(refs[j], j)  # 리랭커에도 그 청크를 읽힌다
            rankings[i].append(list(best_chunk[i])[:pool])
    if args.rerank:
        import time

        def text(i: int, ref: str) -> str:
            d = (
                docs[best_chunk[i][ref]]
                if ref in best_chunk[i]
                else next(d for d in docs if d["ref"] == ref)
            )
            return f"{d['title']}\n{d['content']}"

        if args.rerank.startswith("http"):  # 운영처럼 llama-server(--reranking)의 /v1/rerank로

            def score(query: str, texts: list[str]) -> np.ndarray:
                req = urllib.request.Request(
                    f"{args.rerank.rstrip('/')}/v1/rerank",
                    data=json.dumps({"query": query, "documents": texts}).encode(),
                    headers={"Content-Type": "application/json"}
                    | (
                        {"Authorization": f"Bearer {key}"}
                        if (key := os.getenv("RERANKER_API_KEY"))
                        else {}
                    ),
                )
                with urllib.request.urlopen(req, timeout=60) as r:
                    out = np.zeros(len(texts))
                    for item in json.loads(r.read())["results"]:
                        out[item["index"]] = item["relevance_score"]
                    return out
        else:
            import torch
            from sentence_transformers import CrossEncoder

            torch.set_num_threads(8)  # 운영 파드와 CPU를 나눠 쓴다(16코어)
            model = CrossEncoder(args.rerank, max_length=512, device=args.device)
            if args.device == "cuda":
                model.model.half()

            def score(query: str, texts: list[str]) -> np.ndarray:
                return model.predict([(query, t) for t in texts], batch_size=16)

        took = []
        for i, q in enumerate(questions):
            cand = rankings[i][0][: args.pool]
            if not cand:  # 하한을 넘는 후보가 없으면 빈 결과 그대로(서버는 빈 목록에 400)
                continue
            start = time.perf_counter()
            scores = score(q["q"], [text(i, r) for r in cand])
            took.append(time.perf_counter() - start)
            rankings[i][0] = [cand[j] for j in np.argsort(-scores)]
        if took:
            print(
                f"rerank {args.rerank} pool {args.pool}: 질문당 중앙 {np.median(took):.2f}초, 최대 {max(took):.2f}초"
            )
    if args.mode in ("bm25", "hybrid"):
        from kiwipiepy import Kiwi
        from rank_bm25 import BM25Okapi

        kiwi = Kiwi()

        def words(text: str) -> list[str]:
            return [t.form for t in kiwi.tokenize(text) if t.tag in _TAGS]

        bm25 = BM25Okapi([words(f"{d['title']}\n{d['content']}") for d in docs])
        for i, q in enumerate(questions):
            scores = bm25.get_scores(words(q["q"]))
            hits = (refs[j] for j in np.argsort(-scores) if scores[j] > 0)
            rankings[i].append(list(dict.fromkeys(hits))[:_POOL])  # 청크 여럿인 영화는 한 번만

    dumped: list[dict] = []
    for label, ranked in runs.items():
        stats: dict[str, list[tuple[float, ...]]] = defaultdict(list)
        for q, ranks in zip(questions, ranked, strict=True):
            top = (ranks[0] if len(ranks) == 1 else _rrf(ranks))[:_K]
            answers = set(q["answers"])
            first = next((r for r, ref in enumerate(top) if ref in answers), None)
            row = (
                float(first == 0),
                float(first is not None),
                0.0 if first is None else 1 / (first + 1),
                sum(ref in answers for ref in top) / _K,  # P@8 — 정답이 여러 편인 mood 셋에서 본다
            )
            # judged: 판정한 영화 전부(관련·무관) — 판정 비율과, 판정 안 된 영화를 빼고 본 P@8
            if "judged" in q:
                judged = [ref for ref in top if ref in set(q["judged"]) | answers]
                row += (
                    len(judged) / _K,
                    sum(ref in answers for ref in judged) / max(1, len(judged)),
                )
            if args.dump:
                dumped.append({"id": q["id"], "top": top})
            if q["id"] in unjudged_ids:  # 판정 전 문항은 후보만 뽑고 점수에 넣지 않는다
                continue
            stats[q["type"]].append(row)
            stats["전체"].append(row)
            if args.misses and first != 0:
                title = next((d["title"] for d in docs if top and d["ref"] == top[0]), "(없음)")
                print(
                    f"  {q['id']} 정답 순위 {None if first is None else first + 1} | 1위 {title} | {q['q']}"
                )

        print(f"mode={label} 문서 {len(docs)}편")
        print(
            f"{'유형':10} {'문항':>4} {'Hit@1':>7} {'Hit@8':>7} {'MRR@8':>7} {'P@8':>7}"
            f" {'판정@8':>7} {'판정P@8':>7}"
        )
        if unjudged_ids:
            print(f"판정 전 {len(unjudged_ids)}문항은 점수에서 뺐다(--dump에만 들어감)")
        for name, rows in stats.items():
            if len({len(r) for r in rows}) > 1:  # 판정 칸이 문항마다 다르면 앞 네 칸만
                rows = [r[:4] for r in rows]
            cols = [sum(col) / len(rows) for col in zip(*rows, strict=True)]
            print(f"{name:10} {len(rows):>4} " + " ".join(f"{c:>7.3f}" for c in cols))
    if args.dump:
        with open(args.dump, "w", encoding="utf-8") as f:
            f.writelines(json.dumps(d, ensure_ascii=False) + "\n" for d in dumped)


if __name__ == "__main__":
    assert _rrf([["1", "2", "3"], ["3", "1", "4"]])[:2] == [
        "1",
        "3",
    ]  # 두 순위 모두 앞쪽인 문서가 먼저
    main()
