"""공개 문서(마크다운)를 hub_knowledge(source='portfolio_doc')에 색인 — 홈 포트폴리오 AI 채팅 근거.

Usage (suvisdev 폴더에서):
  # 파드 안(datasets/는 hostPath). 지킬 사본은 datasets/{suvisjk,arda}_jekyll(gitignore)에 복사해 둔다.
  # 프로필 원본은 git의 datasets/portfolio_corpus, 운영 색인은 배포가 맞춘 사본 datasets/portfolio_profile을 읽는다.
  python scripts/ingest_portfolio_docs.py datasets/portfolio_profile datasets/suvisjk_jekyll --sync
  python scripts/ingest_portfolio_docs.py datasets/arda_jekyll --ref-prefix arda
  --reset                   시작 전 기존 source='portfolio_doc' 로우 전부 삭제(재색인 시 권장 — 청크 수가
                            줄어든 파일의 잔여 청크가 남지 않게).
  --dry-run                 DB에 쓰지 않고 파일별 청크 수·제목만 출력.
  --ref-prefix NAME         청크 ID를 portfolio:NAME/<파일명>#n으로 만든다. 다른 지킬 사이트처럼
                            파일명이 겹치는 문서 묶음에 쓴다(2026-09-28: ARDA의 index·overview가
                            suvisjk 같은 이름 청크를 덮어쓴 사고). 예: --ref-prefix arda
  --embedding-backend       ollama|gemini. 미지정 시 EMBEDDING_BACKEND(기본 ollama). 저장된 벡터와
                            같은 백엔드여야 한다(의미 공간 불일치 사고 2026-08-07).
  --discover                프로젝트 소개 문서를 찾아 색인한다(경로 인자 없이, 2026-12-08). 찾는 곳:
                            이 저장소 `_docs/PORTFOLIO.md`(사이트 전체)·`apps/<앱>/_docs/PORTFOLIO.md`와, 다른 저장소의 PORTFOLIO.md를 야간 백필이
                            모아 두는 `datasets/portfolio_docs/<프로젝트>.md`. 청크 ID는 portfolio:project/<이름>#n.
                            매번 project/ 청크를 전부 지우고 다시 넣는다(한 트랜잭션) — 문서가 사라진 프로젝트는
                            색인에서도 빠진다. 새 프로젝트는 그 자리에 PORTFOLIO.md만 두면 된다(설정 없음).
경로 인자는 파일 또는 디렉터리(*.md, *.markdown 재귀). **공개해도 되는 문서만** 넘길 것 — 여기 넣은
내용은 익명 방문자의 질문에 그대로 답변 근거로 쓰인다(연락처·내부 인프라 문서 금지).
문서에 남기되 색인하지 않을 내용(보안 구현 세부 — 비밀번호 저장 방식·수치, 설정 값 등)은 `<!-- -->` 주석 안에
쓴다. 주석은 청크로 자르기 전에 지워져 모델에 아예 넘어가지 않는다(답변 지시만으로는 새어 나갈 수 있다, 12-08).
"""

from __future__ import annotations

import argparse
import asyncio
import bisect
import fcntl
import logging
import os
import re
import sys
from pathlib import Path

_BACKEND = Path(__file__).resolve().parents[1]
_APPS = _BACKEND / "apps"
for _p in (_BACKEND, _APPS):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

logging.basicConfig(level=logging.WARNING, format="%(levelname)s:\t%(message)s")

SOURCE = "portfolio_doc"
MAX_CHARS = 1500
MIN_CHARS = 200
_FRONT_MATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.S)
_TITLE_LINE = re.compile(
    r"^title:[ \t]*(.+)$", re.M
)  # \s*는 빈 제목에서 다음 줄(다른 필드)까지 넘어간다
_H1 = re.compile(r"^#\s+(.+)$", re.M)


# 원문에서 줄 단위로 찾는 코드 펜스(목록·인용 안 포함) — 파서가 코드로 읽었는지 대조한다
_FENCE_LINE = re.compile(r"^[^\S\n]*(?:(?:>|[*+-]|\d+[.)])[^\S\n]*)*(`{3,}|~{3,})")


_QUOTE_PREFIX = re.compile(r"[ \t>]*")


class UnclosedCommentError(ValueError):
    """닫지 않은 `<!--` — 어디까지 비공개인지 모르니 문서를 고칠 때까지 그 문서의 색인을 내린다."""


class AmbiguousCodeError(UnclosedCommentError):
    """파서가 코드로 읽지 않은 펜스 줄 — 어디까지 코드인지 모르니 닫지 않은 주석처럼 그 문서의 색인을 내린다."""


def _drop_private(text: str) -> str:
    """색인하지 않을 부분을 뺀다.

    - `<!-- -->` 주석: 문서에 남기되 색인하지 않을 내용(보안 세부 등). 닫는 `-->`가 빠지면 UnclosedCommentError —
      어디까지 비공개인지 추측하지 않는다. 코드 블록·인라인 코드 안 `<!--`도 주석으로 본다(코드 경계를 맞히다 주석을
      놓치지 않게) — 닫는 `-->`가 없으면 그 문서만 멈춘다.
    - 코드 블록(펜스·네 칸 들여쓰기, 목록·인용 안, 닫지 않은 블록)과 HTML 블록: 실제 코드는 답에 쓰지 않는다(답변
      규칙 6) — 프롬프트만 믿지 않는다. 마크다운 파서가 읽은 줄을 빼고, 주석 밖 펜스 줄을 파서가 코드로 읽지 않았으면
      (HTML 블록 안 펜스 등) AmbiguousCodeError로 그 문서만 멈춘다.
    주석 범위는 원문에서 잡는다(HTML 블록이 빈 줄에서 끝나도 주석은 `-->`까지).
    - 본문의 인라인 코드(`money.py`, `chorong/` 같은 파일·폴더·설정 이름)는 남긴다 — 구조 설명에 쓰는 이름이고(답변 규칙 6이
      막는 것은 코드 본문·설정 내용), 실제 문서 사본의 인라인 코드 대부분이 이런 이름이다(12-09 확인, ADR-0037).
      다만 제목은 모델을 거치지 않고 출처로 나가므로 제목에서는 뺀다(_title_text).
    """
    from markdown_it import MarkdownIt

    # 줄 위치는 파서와 같은 기준(\n)으로 센다 — splitlines()는 U+2028 등도 줄로 쳐서 어긋난다
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    offsets = [0]
    for line in text.split("\n"):
        offsets.append(offsets[-1] + len(line) + 1)
    cuts: list[tuple[int, int]] = []
    # 주석부터 잡는다 — `<!--`는 코드 안이든 밖이든 주석으로 본다(코드 경계를 맞히다 주석을 놓치지 않게, 넘치게 빼는 쪽)
    pos = 0
    while (start := text.find("<!--", pos)) >= 0:
        close = text.find("-->", start + 4)
        if (
            close < 0
        ):  # 편집 실수인지 `<!--`를 글로 쓴 것인지 알 수 없다 — 추측하지 않고 그 실행을 멈춘다
            line = bisect.bisect_right(offsets, start)
            raise UnclosedCommentError(f"{line}번째 줄의 <!-- 를 닫는 --> 가 없다")
        pos = close + 3
        cuts.append((start, pos))
    # 파서에는 주석을 지운 글을 준다 — 주석 안 펜스 표시가 코드 경계를 흔들지 않게. 줄바꿈과 각 줄 앞 인용 표식·들여쓰기는
    # 남겨 줄 번호와 블록 구조(인용문·목록 안 코드 블록)를 그대로 둔다
    masked, last = [], 0
    for start, end in cuts:
        rest = text[start:end].split("\n")[1:]
        masked.append(
            text[last:start] + "".join("\n" + _QUOTE_PREFIX.match(x).group(0) for x in rest)
        )
        last = end
    plain = "".join(masked) + text[last:]
    code_lines: set[int] = set()
    html_blocks: list[tuple[int, int]] = []
    for token in MarkdownIt("commonmark").parse(plain):
        if token.type in ("fence", "code_block", "html_block") and token.map:
            first, end = token.map
            cuts.append((offsets[first], offsets[end]))
            if token.type == "html_block":
                html_blocks.append((first, end))
            else:
                code_lines.update(range(first, end))
    # 원문으로 읽어도 코드 줄이 같아야 한다 — 다르면(주석이 펜스 줄에 붙은 경우 등) 주석을 지운 쪽이 맞는지 알 수 없다
    raw_code = {
        n
        for token in MarkdownIt("commonmark").parse(text)
        if token.type in ("fence", "code_block") and token.map
        for n in range(*token.map)
    }
    # 주석을 빼면 아무것도 안 남는 줄(공백·인용 표식뿐)은 색인될 내용이 없어 경계가 달라도 상관없다
    plain_lines = plain.split("\n")
    differ = [n for n in raw_code ^ code_lines if plain_lines[n].strip(" \t>")]
    if differ:
        raise AmbiguousCodeError(
            f"{min(differ) + 1}번째 줄 근처: 주석을 빼면 코드 블록 경계가 달라진다"
        )
    # 펜스처럼 보이는 줄을 파서가 코드로 읽지 않았으면 어디까지가 코드인지 파서와 눈이 다르다 — 경계를
    # 추측하지 않고 그 문서를 멈춘다(닫지 않은 주석과 같게). 예외: HTML 블록(<details> 등) 안에서 같은 모양으로 열고
    # 닫혀 짝이 다 맞는 펜스 — 블록째 빠진다
    fences: dict[int, tuple[str, str, int, bool]] = {}  # 줄 → (앞부분, 문자, 길이, 뒤가 비었나)
    for i, line in enumerate(plain.split("\n")):
        m = _FENCE_LINE.match(line)
        if i in code_lines or not m:
            continue
        run = m.group(1)
        fences[i] = (line[: m.start(1)], run[0], len(run), not line[m.end() :].strip())
    for first, end in html_blocks:
        opened: tuple[str, str, int, bool] | None = None
        for i in range(first, end):
            f = fences.pop(i, None)
            if f is None:
                continue
            if opened is None:
                opened = f
            elif f[0] == opened[0] and f[1] == opened[1] and f[2] >= opened[2] and f[3]:
                opened = None
        if opened is not None:
            fences[first] = opened  # 블록 안에서 닫히지 않음
    if fences:
        raise AmbiguousCodeError(
            f"{min(fences) + 1}번째 줄 근처의 코드 펜스를 파서가 코드로 읽지 않는다(HTML 블록 안 등)"
        )
    out, last = [], 0
    for start, end in sorted(cuts):
        out.append(text[last:start] if start > last else "")
        last = max(last, end)
    return "".join(out) + text[last:]


def _title_text(title: str) -> str:
    """제목은 답의 출처(sources)로 모델을 거치지 않고 나간다 — 첫 백틱이나 `<`부터 끝까지 뺀다.

    인라인 코드(백틱·`<code>` 태그, 설정값·코드 조각일 수 있음)의 경계를 맞히려 하지 않는다(이스케이프·여러 백틱).
    제목은 짧고 넘치게 빼는 쪽이 안전하다.
    """
    return " ".join(re.split(r"[`<]", title, maxsplit=1)[0].split())


def _doc_title(front: str, body: str, fallback: str) -> str:
    m = _TITLE_LINE.search(front)
    if m:
        return _title_text(m.group(1).strip().strip("'\""))
    h = _H1.search(body)
    return _title_text(h.group(1)) if h else fallback


def _split_long(text: str) -> list[str]:
    if len(text) <= MAX_CHARS:
        return [text]
    out: list[str] = []
    buf = ""
    for para in re.split(r"\n\s*\n", text):
        if buf and len(buf) + len(para) + 2 > MAX_CHARS:
            out.append(buf)
            buf = para
        else:
            buf = f"{buf}\n\n{para}" if buf else para
    if buf:
        out.append(buf)
    return out


def chunk_markdown(text: str, *, fallback_title: str) -> list[tuple[str, str]]:
    """(제목, 본문) 청크 목록. front matter 제거 → `## ` 헤딩 단위 → 1500자 초과 재분할 → 200자 미만 병합."""
    # front matter와 본문을 나눈 뒤 각각 거른다 — front matter 안의 닫지 않은 주석이 끝 구분자까지 지워 앞 필드가
    # 본문으로 새지 않게. 제목도 거른 front matter에서 읽는다(답의 출처 sources로 그대로 나간다)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    front = ""
    m = _FRONT_MATTER.match(text)
    if m:
        front, text = _drop_private(m.group(1)), text[m.end() :]
    text = _drop_private(text)
    doc_title = _doc_title(front, text, fallback_title)
    sections: list[tuple[str, str]] = []
    heading = doc_title
    buf: list[str] = []
    for line in text.splitlines():
        if line.startswith("## "):
            if buf:
                sections.append((heading, "\n".join(buf).strip()))
            heading = f"{doc_title} — {_title_text(line[3:])}"
            buf = []
        else:
            buf.append(line)
    if buf:
        sections.append((heading, "\n".join(buf).strip()))

    chunks: list[tuple[str, str]] = []
    for title, body in sections:
        body = re.sub(r"^#\s+.+\n", "", body).strip()
        if not body:
            continue
        for piece in _split_long(body):
            if len(piece.strip()) < 20:  # 헤딩만 남은 빈 절
                continue
            if chunks and len(piece) < MIN_CHARS:
                prev_title, prev_body = chunks[-1]
                chunks[-1] = (prev_title, f"{prev_body}\n\n{piece}")
            else:
                chunks.append((title, piece))
    return chunks


def collect_files(paths: list[str], *, strict: bool = False) -> list[Path]:
    files: list[Path] = []
    for raw in paths:
        p = Path(raw).expanduser()
        if p.is_dir():
            files.extend(sorted(q for q in p.rglob("*") if q.suffix in (".md", ".markdown")))
        elif p.is_file():
            files.append(p)
        elif (
            strict
        ):  # --sync는 빠진 문서를 지우므로 경로가 없으면(마운트 누락 등) 지우기 전에 멈춘다
            raise SystemExit(f"없는 경로: {p} — 지우지 않고 끝낸다")
        else:
            print(f"[skip] 없는 경로: {p}")
    return files


PROJECT_PREFIX = "project"
# `portfolio:project/<이름>#<번호>`가 hub_knowledge.source_ref(128자)에 들어가게 — 앞 18자, 뒤 #번호 여유 10자
MAX_PROJECT_NAME = 100
INBOX = _BACKEND / "datasets" / "portfolio_docs"
INDEX_LOCK = _BACKEND / "datasets" / ".portfolio_index.lock"  # 색인을 고치는 실행끼리 잠금(main)
COMPLETE_MARK = ".complete"  # 야간 백필이 모든 문서를 문제없이 모았을 때만 남기는 표시


def discover_project_docs() -> list[tuple[str, Path]]:
    """(프로젝트 이름, 문서) — 야간 백필이 모아 둔 datasets/portfolio_docs/<이름>.md.

    PORTFOLIO.md는 git에 올리지 않아(상세 문서, 12-08 사용자) 이미지에 없다. 호스트 스크립트가 메인 폴더의
    사이트·앱 문서와 다른 저장소 문서를 이 폴더로 복사한다(`k8s/backfill/nightly_backfill.sh`).
    """
    named = [(p.stem, p) for p in sorted(INBOX.glob("*.md"))]
    long = [name for name, _ in named if len(name) > MAX_PROJECT_NAME]
    if long:  # source_ref VARCHAR(128)을 넘으면 트랜잭션 전체가 롤백된다 — 지우기 전에 멈춘다
        raise SystemExit(
            f"프로젝트 이름이 {MAX_PROJECT_NAME}자를 넘음: {long} — 지우지 않고 끝낸다"
        )
    return named


async def _embedding_changed(session, embedding, keep: set[str], wanted: dict) -> bool | None:
    """남길 청크 하나를 지금 백엔드로 다시 임베딩해 저장된 벡터와 비교한다(EMBEDDING_BACKEND를 바꾸면 옛 벡터가
    섞여 검색 하한에서 떨어진다). 임베딩이 실패하면 None — 판단할 수 없다."""
    from sqlalchemy import select

    from ontology.adapter.outbound.orm.hub_knowledge_orm import HubKnowledgeOrm
    from ontology.app.ports.output.hub_rag_errors import HubRagError

    ref = min(keep)
    stored = (
        await session.execute(
            select(HubKnowledgeOrm.embedding).where(HubKnowledgeOrm.source_ref == ref)
        )
    ).scalar_one()
    title, body = wanted[ref]
    try:
        fresh = await embedding.embed(
            f"{title}\n{body}".strip()
        )  # HubRagInteractor.ingest_movie와 같은 글
    except HubRagError:
        return None
    dot = sum(float(a) * float(b) for a, b in zip(stored, fresh, strict=False))
    norm = sum(float(a) ** 2 for a in stored) ** 0.5 * sum(float(b) ** 2 for b in fresh) ** 0.5
    return len(stored) != len(fresh) or not norm or dot / norm < 0.99


async def main(args: argparse.Namespace) -> None:
    if not args.dry_run:
        # 배포와 야간 백필의 색인이 겹치면 먼저 읽은 쪽이 옛 본문을 늦게 써서 남긴다 — 색인을 고치는 실행은 하나씩.
        # 잠금은 프로세스가 끝날 때 풀린다
        lock_fd = os.open(INDEX_LOCK, os.O_RDWR | os.O_CREAT, 0o644)
        fcntl.flock(lock_fd, fcntl.LOCK_EX)
    if args.discover:
        # 수집 완료 표시가 없으면(마운트 누락·복사 실패) 지우지 않는다. 표시가 있는데 문서가 0개면 정말로 모두 내린
        # 것이라 프로젝트 청크를 전부 지운다 — 공개를 철회한 문서가 답변 근거로 남지 않게.
        # 야간 백필이 사본을 지우고 다시 모으는 동안, 또 다른 --discover가 색인을 고치는 동안 기다린다(둘이 겹치면
        # 늦은 쪽이 먼저 계산한 지울 목록으로 방금 넣은 청크를 지운다). 잠금은 프로세스가 끝날 때 풀린다
        try:
            inbox_fd = os.open(INBOX, os.O_RDONLY)
        except FileNotFoundError:
            raise SystemExit(f"{INBOX} 없음(수집이 끝나지 않음) — 지우지 않고 끝낸다") from None
        fcntl.flock(inbox_fd, fcntl.LOCK_EX)
        if not (INBOX / COMPLETE_MARK).exists():
            raise SystemExit(
                f"{INBOX}/{COMPLETE_MARK} 없음(수집이 끝나지 않음) — 지우지 않고 끝낸다"
            )
        named = discover_project_docs()
        files = [p for _, p in named]
        stems = {p: f"{PROJECT_PREFIX}/{name}" for name, p in named}
    else:
        files = collect_files(args.paths, strict=args.sync)
        stems = {
            f: (f"{args.ref_prefix}/{f.stem}" if args.ref_prefix else f.stem)[:100] for f in files
        }
    plan: list[tuple[Path, list[tuple[str, str]]]] = []
    frozen: set[str] = set()  # 닫지 않은 주석·모호한 코드 펜스로 내린 문서(청크 이름 앞부분)
    for f in files:
        try:
            chunks = chunk_markdown(f.read_text(encoding="utf-8"), fallback_title=f.stem)
        # 그 문서의 청크는 지우고(옛 청크에 비공개로 돌리려던 내용이 있을 수 있다) 나머지는 진행
        except UnclosedCommentError as error:
            print(f"[내림] {f}: {error} — 문서를 고칠 때까지 이 문서의 색인을 내린다")
            frozen.add(f"portfolio:{stems[f]}")
            continue
        plan.append((f, chunks))
        print(f"{stems[f]}: {len(chunks)}청크" + ("" if chunks else " (본문 없음 — 건너뜀)"))
        if args.dry_run:
            for i, (t, b) in enumerate(chunks):
                print(f"   #{i} {t} ({len(b)}자)")
    total = sum(len(c) for _, c in plan)
    print(f"파일 {len(files)}개, 청크 {total}개")
    if args.dry_run:
        return

    from sqlalchemy import delete, select

    from core.matrix.grid_oracle_database_manager import get_mova_session_factory
    from core.matrix.vauly_keymaker_secret_manager import get_keymaker
    from ontology.adapter.outbound.llm.gemini_embedding_adapter import GeminiEmbeddingAdapter
    from ontology.adapter.outbound.llm.ollama_embedding_adapter import OllamaEmbeddingAdapter
    from ontology.adapter.outbound.orm.hub_knowledge_orm import HubKnowledgeOrm
    from ontology.adapter.outbound.repositories.hub_knowledge_repository import (
        HubKnowledgeRepository,
    )
    from ontology.app.dtos.hub_knowledge_dto import HubKnowledgeUpsertCommand
    from ontology.app.use_cases.hub_rag_interactor import HubRagInteractor

    get_keymaker()  # .env 로드 부작용 — MOVA_DATABASE_URL·GEMINI 키(ingest_hub_knowledge.py와 동일)
    backend = args.embedding_backend or os.getenv("EMBEDDING_BACKEND", "ollama").strip().lower()
    embedding = GeminiEmbeddingAdapter() if backend == "gemini" else OllamaEmbeddingAdapter()

    async with get_mova_session_factory()() as session:
        # 이름은 ingest_movie지만 source/source_ref가 자유인 범용 upsert(임베딩 실패는 False).
        hub = HubRagInteractor(repository=HubKnowledgeRepository(session), embedding=embedding)
        if args.reset:
            result = await session.execute(
                delete(HubKnowledgeOrm).where(
                    HubKnowledgeOrm.source == SOURCE,
                    # 프로젝트 청크는 야간 백필(--discover)이 맡는다 — 프로필·개발일지 재색인이 지우지 않게
                    HubKnowledgeOrm.source_ref.not_like(f"portfolio:{PROJECT_PREFIX}/%"),
                )
            )
            await session.commit()
            print(f"[reset] 기존 {SOURCE} 로우 {result.rowcount}건 삭제")

        # 이번 실행이 맡은 청크를 문서와 맞춘다 — --discover는 프로젝트 청크 전체, 경로를 주면 그 파일들의 청크.
        # 본문이 그대로인 청크는 건드리지 않는다(임베딩 서버 장애·한도 때도 근거가 남고 남은 청크만 채운다).
        # 내리거나 고친 청크는 먼저 지우고 커밋한다 — 다시 넣다 멈추거나 실패해도 옛 본문(거르기 전 코드 블록 등)이
        # 익명 채팅 근거로 남지 않게. 다시 넣기는 파일마다 커밋하고, 빠진 청크는 다음 백필이 채운다.
        # --embedding-backend를 직접 주면 벡터 종류가 바뀔 수 있어 모두 다시 넣는다
        wanted = {
            f"portfolio:{stems[f]}#{i}": (t, b)
            for f, chunks in plan
            for i, (t, b) in enumerate(chunks)
        }
        project = f"portfolio:{PROJECT_PREFIX}/"
        mine = {f"portfolio:{stems[f]}" for f in files}

        def owned(ref: str) -> bool:
            stem = ref.rsplit("#", 1)[0]
            if args.discover:
                return ref.startswith(project)
            if args.sync:  # 접두사 전체(없으면 접두사 없는 청크 전체)를 맡는다 — 지우거나 이름을 바꾼 글도 빠진다
                if args.ref_prefix:
                    return ref.startswith(f"portfolio:{args.ref_prefix}/")
                return "/" not in stem
            return not ref.startswith(project) and stem in mine

        rows = await session.execute(
            select(
                HubKnowledgeOrm.source_ref,
                HubKnowledgeOrm.title,
                HubKnowledgeOrm.content,
                HubKnowledgeOrm.embedding.is_not(None),
            ).where(HubKnowledgeOrm.source == SOURCE)
        )
        keep: set[str] = set()  # 이미 같은 본문으로 색인된 청크 — 다시 임베딩하지 않는다
        stale: list[str] = []
        for ref, title, content, embedded in rows:
            if not owned(ref):
                continue
            if embedded and not args.embedding_backend and wanted.get(ref) == (title, content):
                keep.add(ref)
            else:
                stale.append(ref)
        # 내리거나 고친 청크는 임베딩 서버를 기다리기 전에 지우고 커밋한다 — 확인 중 끊겨도 철회한 내용이 남지 않게
        if stale:
            await session.execute(
                delete(HubKnowledgeOrm).where(HubKnowledgeOrm.source_ref.in_(stale))
            )
            await session.commit()
        # 임베딩 모델이 바뀌었나(None: 확인 실패)
        changed = await _embedding_changed(session, embedding, keep, wanted) if keep else False
        if changed:
            print("[sync] 임베딩 모델이 바뀌어 모든 청크를 다시 넣음")
            await session.execute(
                delete(HubKnowledgeOrm).where(HubKnowledgeOrm.source_ref.in_(keep))
            )
            await session.commit()
            stale += keep
            keep.clear()
        total = len(wanted) - len(keep)
        # 임베딩 서버를 못 쓰면 지우기만 반영하고 넣지 않는다 — 다른 모델 벡터가 섞이지 않게
        if changed is None:
            print("[sync] 임베딩 확인 실패 — 넣기는 다음 백필로")
            plan, total = [], 0
        print(f"[sync] 바뀌거나 내린 청크 {len(stale)}건 지움, 다시 넣을 청크 {total}개")

        succeeded, failed = 0, []
        for f, chunks in plan:
            stem = stems[f]
            for i, (title, body) in enumerate(chunks):
                command = HubKnowledgeUpsertCommand(
                    source=SOURCE, source_ref=f"portfolio:{stem}#{i}", title=title, content=body
                )
                if command.source_ref in keep:
                    continue
                ok = False
                for attempt in range(4):
                    ok = await hub.ingest_movie(command)
                    if ok:
                        break
                    await asyncio.sleep(2 * (2**attempt))
                if ok:
                    succeeded += 1
                else:
                    failed.append(command.source_ref)
            await session.commit()
            print(f"  완료: {stem}")
        print(f"전체 완료 succeeded={succeeded} failed={len(failed)} / {total}")
        for ref in failed:
            print(f"  실패: {ref}")
        if frozen:  # 백필 로그에 실패로 남긴다
            raise SystemExit(
                f"닫지 않은 주석·모호한 코드 펜스로 색인을 내린 문서 {len(frozen)}개: {sorted(frozen)}"
            )
        if changed is None:  # 백필 로그에 실패로 남긴다
            raise SystemExit("임베딩 확인 실패 — 지우기만 반영함")
        if failed:
            raise SystemExit(f"임베딩 실패 {len(failed)}건 — 그 청크만 빠진 채 반영함")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("paths", nargs="*", help="마크다운 파일 또는 디렉터리")
    parser.add_argument("--discover", action="store_true", help="PORTFOLIO.md 자동 수집")
    parser.add_argument("--reset", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--ref-prefix", default="", help="청크 ID 접두사(파일명 충돌 방지)")
    parser.add_argument("--embedding-backend", choices=["ollama", "gemini"], default=None)
    parser.add_argument(
        "--sync",
        action="store_true",
        help="--ref-prefix 범위(없으면 접두사 없는 청크 전체)를 주어진 경로와 맞춘다 — 없어진 글의 청크도 지움",
    )
    parsed = parser.parse_args()
    if bool(parsed.paths) == parsed.discover:
        parser.error("경로를 주거나 --discover 중 하나만")
    if parsed.sync and (parsed.discover or parsed.reset):
        parser.error("--sync는 경로와 함께, --reset 없이 쓴다")
    if parsed.ref_prefix == PROJECT_PREFIX:
        parser.error(f"--ref-prefix {PROJECT_PREFIX}는 --discover 몫이다")
    if parsed.discover and parsed.reset:  # --reset은 프로필·개발일지까지 먼저 커밋해 지운다
        parser.error("--discover는 --reset과 함께 쓰지 않는다(프로젝트 청크는 알아서 다시 넣음)")
    asyncio.run(main(parsed))
