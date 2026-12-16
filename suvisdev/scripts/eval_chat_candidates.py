"""채팅 후보 평가 — 추천 모델에게 넘기는 후보 목록에 정답이 들어 있는가(2026-12-11).

`eval_movie_retrieval.py`는 벡터 검색 단계만 잰다. 채팅은 그 뒤에 태그 검색을 합치고 싫은 장르·이미 소개한
영화·시리즈를 거른 다음 앞 12편(`_PROMPT_CANDIDATES`)만 모델에게 보여 준다. 이 스크립트는 실제
`ChatInteractor._reply_recommend`를 생성 직전까지 돌려 그 12편을 잰다 — 합치기·거르기 규칙을 바꿀 때 본다.

지표:
  줄거리·배우 문항(`retrieval_eval_questions.jsonl`)  정답 영화가 후보에 있는 비율 Hit, 순위 MRR
  분위기 문항(`retrieval_eval_mood.jsonl`)            후보 중 관련 영화 비율 P(후보가 12편보다 적어도 12로 나눈다)
                                                    태그 검색이 하나도 못 넣은 문항은 따로도 집계한다(12-12)
  고전·최근 문항(`retrieval_eval_era.jsonl`)          같은 P — "고전"·"최근"을 연도 조건으로 바꾸는 기준값을 볼 때
  함정 문항(`retrieval_eval_traps.jsonl`, 12-15)      `no_actor` — "크리스마스"처럼 낱말 속 배우 이름이 배우로 잡혀
                                                    후보에 배우 매칭이 들어오면 걸림(분위기 s15도 같이 센다)
줄거리 문항의 `kind`("배경 연도" 등, 12-15)는 유형별 Hit를 따로 찍는다 — 오늘 찾은 실패 유형이 묻히지 않게.
기준이 장르뿐인 분위기 문항(`judge_genre`가 있는 m13·m14·m15)은 DB 장르 태그로 판정한다(12-12). 그 밖의 분위기 판정은 문항의 `relevant`에 `retrieval_eval_mood_judged.json`(12-11, 후보 단계에서 새로 올라온 영화 판정)을
더해 쓴다. 고전·최근 판정은 `retrieval_eval_era_judged.json`(연도 기준선을 주지 않고 한 명이 판정). `retrieval_eval_mood_judged.json`의 `_meta`에는 문항별 기준 식별값(criterion의 sha1 앞 8자)과 판정 근거(`why`: 영화 번호 → 한 줄)가 있다 — 기준을 고치면 그 문항이 "다시 판정 필요"로 나온다. 어느 쪽에도 없는 영화는 관련 없음으로 치고 "미판정"으로 센다 — 미판정이 많으면 판정을 더한 뒤 비교한다.

후보에서 영화를 뺀 규칙(연도 재검증·싫은 장르·이미 소개·봤어요·시리즈 1편)별 영화 수와, 그중 정답·관련 영화를 뺀 건을
찍는다(12-12, 채팅 본체의 "후보에서 뺀 규칙" 로그를 읽는다). 한 턴·비로그인 문항이라 이미 소개·봤어요는 0이다.

분위기 문항 후보 중 질문 낱말(2글자 이상, "영화" 제외)이 제목에 든 영화 수를 벡터·태그 경로로 갈라 찍는다(12-12,
`--title-words`면 문항별로) — 낱말이 제목에 걸려 들어온 후보가 얼마나 되는지 보는 값이다.

DB는 읽기 전용으로 연다(`MOVA_DATABASE_URL`). 질문 임베딩에 올라마 `bge-m3-cpu`가 필요하다.

Usage (suvisdev 폴더에서, 운영 이미지로):
  docker run --rm --memory=1g --memory-swap=1g --network host --add-host host.docker.internal:127.0.0.1 \\
    --env-file .env -v "$PWD":/app:ro -w /app -e PYTHONPATH=/app:/app/apps suvisdev-app:deps-test \\
    python scripts/eval_chat_candidates.py
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import logging
import os
import re
from collections import defaultdict
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from mova.adapter.inbound.api.schemas.market_chat_schema import MovaChatRequest
from mova.adapter.outbound.llm.intent_extraction import IntentExtractionService
from mova.adapter.outbound.pg.market_chat_pg_repository import ChatPgRepository
from mova.app.use_cases import market_chat_interactor as mci
from ontology.adapter.outbound.llm.ollama_embedding_adapter import OllamaEmbeddingAdapter
from ontology.adapter.outbound.repositories.hub_knowledge_repository import HubKnowledgeRepository
from ontology.app.use_cases.hub_rag_interactor import HubRagInteractor

_DOCS = Path(__file__).resolve().parents[1] / "apps" / "mova" / "_docs"
_QUESTIONS = (
    _DOCS / "retrieval_eval_questions.jsonl",
    _DOCS / "retrieval_eval_mood.jsonl",
    _DOCS / "retrieval_eval_era.jsonl",
    _DOCS / "retrieval_eval_traps.jsonl",
)
_JUDGED = (_DOCS / "retrieval_eval_mood_judged.json", _DOCS / "retrieval_eval_era_judged.json")


class _RemovedLog(logging.Handler):
    """채팅 본체가 남기는 "후보에서 뺀 규칙" 로그를 모은다 — 규칙별로 빠진 영화 번호."""

    def __init__(self) -> None:
        super().__init__()
        self.last: dict[str, list[str]] = {}

    def emit(self, record: logging.LogRecord) -> None:
        if "후보에서 뺀 규칙" in str(record.msg) and isinstance(record.args, tuple):
            self.last = record.args[1]  # type: ignore[assignment]


class _CapturedError(Exception):
    def __init__(self, catalog: list) -> None:
        self.catalog = catalog


class _StopBeforeGeneration:
    """의도 추출은 운영과 같은 것을 쓰고, 생성 호출이 오면 후보 목록만 들고 멈춘다."""

    def extract_intent(self, message: str, history: list | None = None) -> dict:
        return IntentExtractionService().extract(message, history=history)

    async def generate_recommendation(self, *, tag_catalog: list, **_: object) -> None:
        raise _CapturedError(tag_catalog)


async def _candidates(engine, embedding, question: str) -> list:
    async with AsyncSession(engine) as chat_session, AsyncSession(engine) as hub_session:
        hub = HubRagInteractor(
            repository=HubKnowledgeRepository(session=hub_session), embedding=embedding
        )
        interactor = mci.ChatInteractor(
            repository=ChatPgRepository(session=chat_session),
            recommender=_StopBeforeGeneration(),
            preferences=None,
            hub_rag=hub,
            classifier=None,
            general=None,
        )
        try:
            await interactor._reply_recommend(MovaChatRequest(message=question), "eval")
        except _CapturedError as captured:
            return captured.catalog[: mci._PROMPT_CANDIDATES]
    return []  # 후보가 없어 생성까지 가지 않았다


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument(
        "--title-words",
        action="store_true",
        help="분위기 문항마다 질문 낱말이 제목에 든 후보를 경로별로 찍는다",
    )
    parser.add_argument("--out", help="문항별 후보 목록을 JSON으로 저장(어느 검색이 넣었는지 포함)")
    args = parser.parse_args()

    questions = [
        json.loads(line)
        for path in _QUESTIONS
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    judged = {k: v for path in _JUDGED for k, v in json.loads(path.read_text("utf-8")).items()}
    # `_meta`(12-12): 문항별로 판정할 때 쓴 기준(criterion)의 식별값과 판정 근거. 기준을 고치면 식별값이 달라져
    # 그 문항만 "다시 판정 필요"로 나온다 — 옛 기준으로 한 판정을 새 기준의 점수로 읽지 않게.
    meta = judged.pop("_meta", {})
    stale = [
        q["id"]
        for q in questions
        if q["type"] != "era" and "criterion" in q and "judge_genre" not in q
        if meta.get(q["id"], {}).get("criterion")
        != hashlib.sha1(q["criterion"].encode()).hexdigest()[:8]
    ]
    engine = create_async_engine(
        os.environ["MOVA_DATABASE_URL"],
        connect_args={"options": "-c default_transaction_read_only=on"},
    )
    # 배우 문항의 정답은 지금 색인의 `출연:` 줄에서 구한다(eval_movie_retrieval.py와 같은 방식).
    by_actor: dict[str, set[str]] = defaultdict(set)
    async with AsyncSession(engine) as session:
        rows = await session.execute(
            text("select source_ref, content from hub_knowledge where source = 'mova_movie'")
        )
        for ref, content in rows:
            if m := re.search(r"^출연: (.+)$", content, re.M):
                for name in m.group(1).split(", "):
                    by_actor[name.strip()].add(ref.rsplit(":", 1)[-1])
        # 기준이 장르뿐인 분위기 문항(`judge_genre`)은 AI 판정 대신 DB 장르 태그로 판정한다(12-12).
        by_genre: dict[str, set[str]] = defaultdict(set)
        rows = await session.execute(
            text(
                "select movie_id, label from tags where tag_kind = 'genre' and movie_id is not null"
            )
        )
        for movie_id, label in rows:
            by_genre[label].add(str(movie_id))

    embedding = OllamaEmbeddingAdapter()
    cap = mci._PROMPT_CANDIDATES
    hits = reciprocal = n_answer = unjudged = 0
    # 유형별(`kind`, 12-15) 줄거리 Hit — 오늘 찾은 실패 유형이 따로 보이게
    kind_hits: dict[str, list[bool]] = defaultdict(list)
    # 배우 이름이 아닌 낱말에 배우 이름이 든 문항(`no_actor`): 배우 매칭으로 들어온 후보 수
    actor_traps: list[tuple[str, int]] = []
    precisions: dict[str, list[float]] = {"분위기": [], "고전·최근": []}
    # 태그 검색이 하나도 못 넣은 분위기 문항(id, P, 후보 수)
    no_tag: list[tuple[str, float, int]] = []
    with_tag: list[float] = []
    dump = {}
    removed_log = _RemovedLog()
    mci.logger.addHandler(removed_log)
    mci.logger.setLevel(logging.INFO)
    rule_hits: dict[str, int] = defaultdict(int)  # 규칙별로 후보에서 뺀 영화 수(127문항 합)
    answer_removed: list[str] = []  # 정답(관련) 영화를 뺀 규칙
    # 분위기 문항에서 질문 낱말(2글자 이상, "영화" 제외)이 제목에 든 후보: (문항, 질문, 후보 수, [(경로, 제목, 관련)])
    title_hits: list[tuple[str, str, int, list[tuple[str, str, bool]]]] = []
    for q in questions:
        removed_log.last = {}
        catalog = await _candidates(engine, embedding, q["q"])
        removed = removed_log.last
        for rule, gone in removed.items():
            rule_hits[rule] += len(gone)
        ids = [str(c.id) for c in catalog]
        dump[q["id"]] = [[str(c.id), c.title, c.year, c.match_type] for c in catalog]
        if q.get("no_actor"):
            actor_traps.append(
                (q["id"], sum(1 for c in catalog if c.match_type.startswith("actor")))
            )
        if q["type"] == "trap":
            continue
        if "answers" in q or "actor" in q:
            answers = by_actor[q["actor"]] if "actor" in q else set(q["answers"])
            rank = next((k + 1 for k, i in enumerate(ids) if i in answers), 0)
            n_answer += 1
            hits += rank > 0
            if kind := q.get("kind"):
                kind_hits[kind].append(rank > 0)
            reciprocal += 1 / rank if rank else 0
            answer_removed += [
                f"{q['id']} {rule} {i}"
                for rule, gone in removed.items()
                for i in gone
                if i in answers
            ]
            continue
        if genre := q.get("judge_genre"):
            relevant = by_genre[genre]
        else:
            known = judged.get(q["id"], {})
            listed = q.get("relevant", [])
            relevant = set(listed) | {m for m, v in known.items() if v}
            unjudged += sum(1 for i in ids if i not in listed and i not in known)
        group = "고전·최근" if q["type"] == "era" else "분위기"
        answer_removed += [
            f"{q['id']} {rule} {i}" for rule, gone in removed.items() for i in gone if i in relevant
        ]
        precision = sum(1 for i in ids if i in relevant) / cap
        precisions[group].append(precision)
        if group == "분위기":
            words = set(re.findall(r"[가-힣A-Za-z0-9]{2,}", q["q"])) - {"영화"}
            title_hits.append(
                (
                    q["id"],
                    q["q"],
                    len(catalog),
                    [
                        (c.match_type, c.title, str(c.id) in relevant)
                        for c in catalog
                        if any(w in c.title for w in words)
                    ],
                )
            )
            if any(c.match_type != "semantic" for c in catalog):
                with_tag.append(precision)
            else:
                no_tag.append((q["id"], precision, len(ids)))
    await engine.dispose()

    print(
        f"줄거리·배우 {n_answer}문항  Hit@{cap} {hits / n_answer:.3f}  MRR@{cap} {reciprocal / n_answer:.3f}"
    )
    for kind, found in kind_hits.items():
        print(f"  그중 {kind} {len(found)}문항  Hit@{cap} {sum(found) / len(found):.3f}")
    for group, values in precisions.items():
        print(f"{group} {len(values)}문항  P@{cap} {sum(values) / len(values):.3f}")
    if actor_traps:
        bad = [f"{i}({n}편)" for i, n in actor_traps if n]
        print(
            f"낱말 속 배우 이름 {len(actor_traps)}문항  배우 매칭 0편인 문항 {len(actor_traps) - len(bad)}"
            + (f"  걸림: {' '.join(bad)}" if bad else "")
        )
    # 태그가 못 넣으면 후보가 벡터 8편뿐이라 P@12는 0.667이 상한이다 — 후보 수를 같이 찍는다.
    if no_tag:
        print(
            f"  분위기 중 태그 0건 {len(no_tag)}문항  P@{cap} {sum(p for _, p, _ in no_tag) / len(no_tag):.3f}"
            f"  (후보 평균 {sum(n for _, _, n in no_tag) / len(no_tag):.1f}편)  "
            + " ".join(i for i, _, _ in no_tag)
        )
    if with_tag:
        print(
            f"  분위기 중 태그 있음 {len(with_tag)}문항  P@{cap} {sum(with_tag) / len(with_tag):.3f}"
        )
    print(f"미판정 {unjudged}쌍")
    print(
        "후보에서 뺀 규칙(영화 수): "
        + (", ".join(f"{r} {n}" for r, n in rule_hits.items()) or "없음")
    )
    print(
        f"정답·관련 영화를 뺀 규칙 {len(answer_removed)}건"
        + (": " + " / ".join(answer_removed) if answer_removed else "")
    )
    if stale:
        print(f"다시 판정 필요 {len(stale)}문항(기준이 바뀜): {' '.join(stale)}")
    by_path: dict[str, list[bool]] = defaultdict(list)
    for _, _, _, found in title_hits:
        for path, _, ok in found:
            by_path["벡터" if path == "semantic" else "태그"].append(ok)
    print(
        f"분위기 {len(title_hits)}문항 후보 {sum(n for _, _, n, _ in title_hits)}편 중 질문 낱말이 제목에 든 후보: "
        + ", ".join(f"{k} {len(v)}편(관련 {sum(v)})" for k, v in by_path.items())
    )
    if args.title_words:
        for qid, question, n, found in title_hits:
            listed = ", ".join(f"{t}[{p}{'' if ok else '·무관'}]" for p, t, ok in found)
            print(f"  {qid} {len(found)}/{n} {question} | {listed}")
    if args.out:
        Path(args.out).write_text(json.dumps(dump, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    asyncio.run(main())
