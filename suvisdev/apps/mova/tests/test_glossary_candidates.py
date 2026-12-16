"""용어 사전 후보 — 수집(모르는 말 찾기·근거 찾기)과 어드민 승인(ADR-0049)."""

from __future__ import annotations

import asyncio
import importlib.util
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from mova.adapter.inbound.api.v1.glossary_router import glossary_router
from mova.app.dtos.glossary_candidates_dto import GlossaryCandidateDto, GlossarySourceDto
from mova.app.use_cases.glossary_candidates_interactor import GlossaryCandidatesInteractor
from mova.dependencies.glossary_provider import get_glossary_candidates_use_case
from mova.domain.services.term_glossary import GlossaryTerm, find_terms

_CLI = Path(__file__).resolve().parents[3] / "scripts" / "collect_glossary_candidates_cli.py"
_spec = importlib.util.spec_from_file_location("collect_glossary_candidates_cli", _CLI)
assert _spec is not None and _spec.loader is not None
cli = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cli)


def _candidate(sources: tuple[GlossarySourceDto, ...]) -> GlossaryCandidateDto:
    return GlossaryCandidateDto(
        id=1,
        term="존잼",
        status="pending",
        meaning=None,
        sources=sources,
        example="존잼 영화 추천",
        created_at=datetime(2026, 12, 10, tzinfo=UTC),
    )


class _Repo:
    def __init__(self, candidate: GlossaryCandidateDto | None) -> None:
        self.candidate = candidate
        self.decided: tuple[int, str, str | None] | None = None

    async def get(self, candidate_id: int) -> GlossaryCandidateDto | None:
        return self.candidate

    async def decide(
        self, candidate_id: int, status: str, meaning: str | None
    ) -> GlossaryCandidateDto | None:
        self.decided = (candidate_id, status, meaning)
        return self.candidate


_SOURCE = GlossarySourceDto(source="우리말샘", meaning="매우 재미있음")


def test_approve_stores_the_admin_meaning() -> None:
    repo = _Repo(_candidate((_SOURCE,)))
    asyncio.run(GlossaryCandidatesInteractor(repo).approve(1, "  매우   재미있음 "))  # type: ignore[arg-type]
    assert repo.decided == (1, "approved", "매우 재미있음")


def test_term_without_public_source_cannot_be_approved() -> None:
    repo = _Repo(_candidate(()))
    with pytest.raises(ValueError, match="근거"):
        asyncio.run(GlossaryCandidatesInteractor(repo).approve(1, "아무 뜻"))  # type: ignore[arg-type]
    assert repo.decided is None


def test_empty_meaning_is_refused() -> None:
    repo = _Repo(_candidate((_SOURCE,)))
    with pytest.raises(ValueError):
        asyncio.run(GlossaryCandidatesInteractor(repo).approve(1, "  "))  # type: ignore[arg-type]
    assert repo.decided is None


def test_endpoints_reject_anonymous() -> None:
    app = FastAPI()
    app.include_router(glossary_router, prefix="/mova")
    app.dependency_overrides[get_glossary_candidates_use_case] = lambda: MagicMock()
    client = TestClient(app)
    assert client.get("/mova/glossary/candidates").status_code == 401
    assert (
        client.post("/mova/glossary/candidates/1/approve", json={"meaning": "뜻"}).status_code
        == 401
    )
    assert client.post("/mova/glossary/candidates/1/reject").status_code == 401


def test_approved_term_is_found_and_file_entry_wins() -> None:
    approved = (
        GlossaryTerm(term="존잼", meaning="매우 재미있음"),
        GlossaryTerm(term="사이다", meaning="덮어쓰면 안 되는 뜻"),
    )
    found = find_terms("존잼 사이다 영화", approved=approved)
    assert [t.term for t in found] == ["존잼", "사이다"]
    assert found[1].meaning != "덮어쓰면 안 되는 뜻"
    assert find_terms("존잼 영화") == ()


def test_unknown_tokens_keeps_only_words_with_no_known_head() -> None:
    tokens = cli.tokens_by_message([(7, 1, "야르한 영화를 추천해줘"), (8, 2, "스불재 주인공")])
    assert tokens["야르한"] == (7, {1})
    known = {"영화", "추천", "주인공"}
    assert cli.unknown_tokens(tokens, known) == ["야르한", "스불재"]


def test_resolve_shortens_until_a_source_is_found() -> None:
    offline = {"야르": [{"source": "자료", "meaning": "신날 때 쓰는 말", "url": None}]}
    assert cli.resolve("야르한", offline, None) == ("야르", offline["야르"])
    assert cli.resolve("뷁뷁뷁", offline, None) == ("뷁뷁뷁", [])
    asked: list[str] = []

    def web(term: str) -> dict[str, str | None] | None:
        asked.append(term)
        if term != "럭키":
            return None
        return {"source": "사이트", "meaning": "뜻", "url": "https://example.test"}

    assert cli.resolve("럭키비키", {}, web)[0] == "럭키"
    # 근거가 나오면 더 묻지 않는다(남의 사이트)
    assert asked == ["럭키비키", "럭키비", "럭키"]


def test_words_in_file_reads_only_wanted(tmp_path: Path) -> None:
    path = tmp_path / "words.txt"
    path.write_text("영화\n추천\n주인공\n", encoding="utf-8")
    assert cli.words_in_file(path, {"영화", "야르"}) == {"영화"}


def test_tokens_by_message_counts_distinct_users() -> None:
    # 풀이 사이트(밖)에는 회원 2명 이상이 쓴 말만 묻는다 — 한 회원이 여러 번(여러 대화에서) 써도 1명
    tokens = cli.tokens_by_message(
        [(1, 10, "김철수 야르"), (2, 10, "김철수 또"), (3, 11, "야르 영화")]
    )
    assert tokens["김철수"] == (1, {10})
    assert tokens["야르"] == (1, {10, 11})
    assert len(tokens["김철수"][1]) < cli.WEB_MIN_USERS <= len(tokens["야르"][1])


def test_fetch_failure_is_not_no_source(monkeypatch: pytest.MonkeyPatch) -> None:
    # 시간 초과는 "근거 없음"으로 굳으면 안 된다(다음 밤에 다시 묻는다), 404는 근거 없음
    import urllib.error

    def timeout(*_a: object, **_k: object) -> None:
        raise TimeoutError("timed out")

    monkeypatch.setattr(cli.urllib.request, "urlopen", timeout)
    with pytest.raises(cli.LookupUnavailableError):
        cli.fetch_yugawiki("야르")

    def not_found(*_a: object, **_k: object) -> None:
        raise urllib.error.HTTPError("u", 404, "nf", None, None)  # type: ignore[arg-type]

    monkeypatch.setattr(cli.urllib.request, "urlopen", not_found)
    assert cli.fetch_yugawiki("야르") is None
