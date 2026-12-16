"""용어 사전 후보 수집 — 최근 채팅 발화에서 모르는 말을 찾아 공개 자료 근거와 함께 기록한다(ADR-0049).

사전에 들어가는 것은 어드민(/admin/glossary)이 승인한 말뿐이다. 여기서는 후보만 쌓는다.
1. 최근 N일 사용자 발화에서 한글 낱말을 뽑는다.
2. 표준 낱말 목록(우리말샘에서 속어·줄임말을 뺀 것)·영화 제목·배우 이름·기존 사전·이미 기록한 후보에 있으면 아는 말.
3. 모르는 말은 공개 자료(내려받아 둔 사전 자료 → 풀이 사이트)에서 뜻풀이를 찾는다. 활용 꼴("야르한")은
   뒤에서부터 한 글자씩 줄여 가며 찾고, 근거가 나온 꼴을 낱말로 삼는다. 풀이 사이트까지 물어 근거가 없으면 발화에 나온 꼴
   그대로 기록만 한다(근거 없음 — 다시 묻지 않는다).
   풀이 사이트(밖)에는 서로 다른 회원 2명 이상이 쓴 말만 묻는다 — 한 사람만 쓴 말(사람 이름 등)은 밖에 보내지 않고,
   내려받은 자료에도 없으면 기록하지 않는다(나중에 다른 회원도 쓰면 그때 묻게).
   사이트가 응답하지 않으면 그 말은 기록하지 않고 다음 밤에 다시 묻는다(근거 없음으로 굳지 않게).
4. 후보에는 발화 원문을 옮기지 않고 그 메시지 번호만 둔다. 대화·계정을 지우면 메시지가 지워지며 연결도 끊긴다.

자료 파일(파드의 datasets 는 노트북 `suvisdev/datasets` 마운트 — 만드는 법 `_docs/SCRIPTS_EXECUTION_GUIDE.md`):
  datasets/mova_glossary/words.txt      한 줄에 낱말 하나
  datasets/mova_glossary/sources.jsonl  {"term", "source", "meaning", "url"}

Usage (suvisdev 폴더에서):
  kubectl -n suvisdev exec deploy/backend -- python scripts/collect_glossary_candidates_cli.py
  --days N     최근 N일 발화(기본 2 — 하루 건너뛰어도 놓치지 않게. 이미 기록한 낱말은 다시 넣지 않는다)
  --limit N    한 번에 찾아볼 모르는 말 수(기본 50 — 풀이 사이트에 1초 간격으로 묻는다)
  --no-web     풀이 사이트에 묻지 않는다
  --dry-run    DB 에 넣지 않고 찾은 것만 출력
"""

from __future__ import annotations

import argparse
import asyncio
import html
import http.client
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Iterable
from pathlib import Path

_BACKEND = Path(__file__).resolve().parents[1]
_APPS = _BACKEND / "apps"
for _p in (_BACKEND, _APPS):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

_DATA = _BACKEND / "datasets" / "mova_glossary"
_WORD = re.compile(r"[가-힣]{2,}")
MAX_TOKEN_CHARS = 8  # 더 긴 한글 덩어리는 띄어쓰기 없는 문장이다
WEB_MIN_USERS = 2  # 이보다 적은 회원만 쓴 말은 풀이 사이트에 묻지 않는다
Source = dict[str, str | None]


class LookupUnavailableError(Exception):
    """풀이 사이트가 응답하지 않음 — "근거 없음"과 다르다."""


def tokens_by_message(rows: Iterable[tuple[int, int, str]]) -> dict[str, tuple[int, set[int]]]:
    """(메시지 번호, 회원 번호, 발화)들 → {한글 낱말: (처음 나온 메시지 번호, 쓴 회원 번호들)}."""
    out: dict[str, tuple[int, set[int]]] = {}
    for message_id, user_id, content in rows:
        for token in _WORD.findall(content):
            if len(token) <= MAX_TOKEN_CHARS:
                out.setdefault(token, (message_id, set()))[1].add(user_id)
    return out


def prefixes(token: str) -> list[str]:
    """긴 것부터 두 글자까지 — 조사·어미가 붙은 꼴에서 낱말을 찾는 순서."""
    return [token[:n] for n in range(len(token), 1, -1)]


def unknown_tokens(tokens: Iterable[str], known: set[str]) -> list[str]:
    """앞머리(두 글자 이상)가 아는 말에 하나도 없는 낱말. 조사·어미를 떼는 대신 앞머리로 본다 —
    아는 말에 뒤가 붙은 꼴("영화를")을 걸러 내고, 앞머리부터 낯선 말("야르한")만 남긴다."""
    # ponytail: 앞머리가 우연히 아는 말인 유행어("발연기"의 "발연")는 놓친다. 12-10 실제 발화 96건에서 오탐 15/191
    # (활용 꼴 "가볍게"·"뭐였지" — 근거가 없어 no_source 로만 남는다). 놓침이 문제가 되면 형태소 분석기로 바꾼다.
    return [t for t in tokens if not any(p in known for p in prefixes(t))]


def words_in_file(path: Path, wanted: set[str]) -> set[str]:
    """낱말 목록 파일에서 wanted 에 있는 것만. 100만 줄을 메모리에 올리지 않고 훑는다."""
    with path.open(encoding="utf-8") as f:
        return {w for line in f if (w := line.rstrip("\n")) in wanted}


def load_sources(path: Path) -> dict[str, list[Source]]:
    out: dict[str, list[Source]] = {}
    with path.open(encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            out.setdefault(row["term"], []).append(
                {"source": row["source"], "meaning": row["meaning"], "url": row.get("url")}
            )
    return out


def fetch_yugawiki(term: str) -> Source | None:
    """풀이 사이트(육아크루 육아위키)의 낱말 페이지 요약 한 줄. 없으면 None.
    저작권이 있는 글이라 어드민이 근거로 읽기만 하고, 사전에 넣는 뜻은 어드민이 직접 쓴다."""
    url = "https://www.yugacrew.com/yugawiki/" + urllib.parse.quote(term)
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 glossary-check"})
    try:
        with urllib.request.urlopen(request, timeout=5) as response:  # noqa: S310 — 고정된 https 주소
            page = response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise LookupUnavailableError(str(e)) from e
    except (OSError, http.client.HTTPException) as e:  # 끊김·시간 초과 — 다음 밤에 다시 묻는다
        raise LookupUnavailableError(str(e)) from e
    match = re.search(r'<meta name="description" content="([^"]*)"', page)
    meaning = html.unescape(match.group(1)).split(" 육아위키에서")[0].strip() if match else ""
    # 없는 낱말도 200 으로 안내 문구를 주고, 낱말이 본문에 없으면 다른 글의 요약이다
    if not meaning or "찾을 수 없" in meaning or term not in page:
        return None
    return {"source": "육아크루 육아위키", "meaning": meaning, "url": url}


def resolve(
    token: str,
    offline: dict[str, list[Source]],
    web: Callable[[str], Source | None] | None,
) -> tuple[str, list[Source]]:
    """모르는 낱말 → (사전에 올릴 꼴, 근거들). 근거가 없으면 (발화에 나온 꼴, [])."""
    for form in prefixes(token):
        found = list(offline.get(form, []))
        if web and (hit := web(form)):
            found.append(hit)
        if found:
            return form, found
    return token, []


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=2)
    parser.add_argument("--limit", type=int, default=50)
    parser.add_argument("--no-web", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args(argv)


async def _run(args: argparse.Namespace) -> int:
    from sqlalchemy import text

    from core.matrix.grid_oracle_database_manager import get_mova_session_factory
    from mova.adapter.outbound.pg.glossary_candidates_pg_repository import (
        GlossaryCandidatesPgRepository,
    )
    from mova.app.dtos.glossary_candidates_dto import GlossarySourceDto, NewGlossaryCandidate
    from mova.domain.services.term_glossary import find_terms

    words_path, sources_path = _DATA / "words.txt", _DATA / "sources.jsonl"
    if not words_path.is_file() or not sources_path.is_file():
        # 낱말 목록 없이 돌면 모든 말이 "모르는 말"이 된다
        print(f"[glossary_candidates] 자료 파일 없음: {words_path} · {sources_path}")
        return 1

    factory = get_mova_session_factory()
    async with factory() as session:
        messages = [
            (row.id, row.user_id, row.content)
            for row in await session.execute(
                text(
                    "SELECT m.id, c.user_id, m.content FROM chat_messages m "
                    "JOIN chat_conversations c ON c.id = m.conversation_id "
                    "WHERE m.role = 'user' "
                    "AND m.created_at >= now() - make_interval(days => :days) ORDER BY m.id"
                ),
                {"days": args.days},
            )
        ]
        names = (
            await session.scalars(
                text("SELECT title FROM movies UNION ALL SELECT name FROM actors")
            )
        ).all()
        recorded = await GlossaryCandidatesPgRepository(session).known_terms()

    # 여기부터는 DB 를 잡지 않는다 — 풀이 사이트에 묻는 동안(1초 간격) 트랜잭션을 열어 두지 않게
    tokens = tokens_by_message(messages)
    candidates = [t for t in tokens if not find_terms(t)]
    wanted = {p for t in candidates for p in prefixes(t)}
    known = words_in_file(words_path, wanted) | recorded
    known |= {w for name in names if name for w in _WORD.findall(name)}
    # 밖에 물을 수 있는 말(회원 2명 이상)부터 — 한 사람만 쓴 말이 매일 자리를 차지해 밀리지 않게
    unknown = sorted(
        unknown_tokens(candidates, known), key=lambda t: len(tokens[t][1]) < WEB_MIN_USERS
    )[: args.limit]

    offline = load_sources(sources_path)

    def web(term: str) -> Source | None:
        time.sleep(1.0)  # 남의 사이트다 — 1초에 한 번만
        return fetch_yugawiki(term)

    new: dict[str, NewGlossaryCandidate] = {}
    retry = 0
    for token in unknown:
        asked_web = len(tokens[token][1]) >= WEB_MIN_USERS and not args.no_web
        try:
            term, found = resolve(token, offline, web if asked_web else None)
        except LookupUnavailableError as e:
            retry += 1
            print(f"  (다음에 다시) 풀이 사이트 응답 없음: {e}")
            continue
        if not found and not asked_web:
            continue  # 근거 없음으로 굳히면 known_terms 에 걸려 다시 묻지 않는다 — 밖에 물어본 말만 기록
        if term in recorded or term in new or find_terms(term):
            continue
        new[term] = NewGlossaryCandidate(
            term=term,
            example_message_id=tokens[token][0],
            sources=tuple(
                GlossarySourceDto(
                    source=str(s["source"]), meaning=str(s["meaning"]), url=s.get("url")
                )
                for s in found
            ),
        )
    for c in new.values():
        print(f"  {c.term} | 근거 {len(c.sources)}")
    added = 0
    if not args.dry_run:
        async with factory() as session:
            added = await GlossaryCandidatesPgRepository(session).add_many(list(new.values()))

    with_source = sum(1 for c in new.values() if c.sources)
    print(
        f"[glossary_candidates] 완료 messages={len(messages)} tokens={len(tokens)} "
        f"unknown={len(unknown)} with_source={with_source} added={added} retry={retry} failed=0"
    )
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(_run(_parse_args())))
