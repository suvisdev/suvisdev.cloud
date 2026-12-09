"""scripts/ingest_portfolio_docs.py — 주석 안 보안 세부가 색인 청크에 들어가지 않는지."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT, ROOT / "apps"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import pytest  # noqa: E402
import scripts.ingest_portfolio_docs as ingest  # noqa: E402
from scripts.ingest_portfolio_docs import chunk_markdown  # noqa: E402


def test_comment_is_not_indexed() -> None:
    doc = (
        "# 쿠모니지\n\n## 문제와 해결\n"
        "- 로그인이 몰리면 정산이 멈출 위험: 해시를 트랜잭션 밖으로 뺐다."
        "<!-- 해시 설정 SECRET-A, 연결 풀 SECRET-B -->\n"
        "<!--\n여러 줄 비공개\n-->\n" + "설명 " * 60
    )
    text = "\n".join(f"{t}\n{b}" for t, b in chunk_markdown(doc, fallback_title="x"))
    assert "트랜잭션 밖" in text
    assert "SECRET" not in text and "비공개" not in text


def test_comment_in_front_matter_title_is_not_indexed() -> None:
    doc = "---\ntitle: 쿠모니지<!-- 내부 코드명 -->\n---\n## 소개\n" + "설명 " * 60
    titles = [t for t, _ in chunk_markdown(doc, fallback_title="x")]
    assert titles and all("코드명" not in t and "<!--" not in t for t in titles)


def test_title_emptied_by_comment_does_not_take_next_field() -> None:
    doc = (
        "---\ntitle: <!-- 내부 코드명 -->\nsecret: SECRET-D\n---\n# 쿠모니지\n## 소개\n"
        + "설명 " * 60
    )
    titles = [t for t, _ in chunk_markdown(doc, fallback_title="x")]
    assert titles and all("SECRET" not in t for t in titles)


def test_code_block_is_not_indexed() -> None:
    doc = (
        "# 문서\n\n## 구조\n해시는 트랜잭션 밖에서 한다.\n```python\ndef SECRET_E():\n    pass\n```\n"
        + "설명 " * 60
        + "\n~~~\n닫지 않은 SECRET_F\n"
    )
    text = "\n".join(f"{t}\n{b}" for t, b in chunk_markdown(doc, fallback_title="x"))
    assert "트랜잭션 밖" in text and "설명" in text
    assert "SECRET" not in text


def test_indented_and_longer_closing_fence() -> None:
    doc = (
        "# 문서\n\n## 구조\n- 목록\n  ```\n  SECRET_G\n  ```\n- ```python\n  SECRET_I\n  ```\n"
        "1. ```\n   SECRET_J\n   ```\n> ```\n> SECRET_K\n> ```\n"
        + "```\nSECRET_H\n`````\n공개 뒤 설명 "
        + "설명 " * 60
    )
    text = "\n".join(f"{t}\n{b}" for t, b in chunk_markdown(doc, fallback_title="x"))
    assert "SECRET" not in text and "공개 뒤 설명" in text


def test_indented_code_is_dropped_and_comment_marker_in_code_still_counts() -> None:
    doc = "# 문서\n\n## 구조\n앞 설명.\n\n    SECRET_L = 1\n\n공개 뒤 설명 " + "설명 " * 60
    text = "\n".join(f"{t}\n{b}" for t, b in chunk_markdown(doc, fallback_title="x"))
    assert "SECRET" not in text and "공개 뒤 설명" in text and "앞 설명" in text
    # 코드 안 `<!--`도 주석 — 닫지 않았으면 그 문서를 멈춘다(코드 경계를 맞히다 주석을 놓치지 않게)
    with pytest.raises(ingest.UnclosedCommentError):
        chunk_markdown(doc + "\n```html\n<!-- 예제 주석\n```\n", fallback_title="x")


def test_comment_after_unclosed_quoted_fence_is_not_indexed() -> None:
    doc = (
        "# 문서\n## 소개\n" + "설명 " * 60 + "\n\n> ```\n> 예제\n\n<details>\n<!-- 비공개\n```\n\n"
        "SECRET_AA\n-->\n</details>\n\n## 다음\n" + "본문 " * 60
    )
    text = "\n".join(f"{t}\n{b}" for t, b in chunk_markdown(doc, fallback_title="x"))
    assert "SECRET" not in text


def test_line_separator_and_details_do_not_leak_code() -> None:
    doc = (
        "# 문서\n\n## 구조\n앞\u2028설명\u2028계속.\n\n```\nSECRET_N\n```\n\n"
        "<details>\n<summary>접기</summary>\n```\nSECRET_O\n```\n</details>\n\n공개 뒤 설명 "
        + "설명 "
        * 60
    )
    text = "\n".join(f"{t}\n{b}" for t, b in chunk_markdown(doc, fallback_title="x"))
    assert "SECRET" not in text and "공개 뒤 설명" in text and "계속" in text


def test_comment_opened_in_html_block_runs_to_its_close() -> None:
    doc = (
        "# 문서\n\n## 구조\n앞 설명.\n\n<details>\n<!--\n\n비공개 설정 SECRET_P\n-->\n</details>\n\n공개 뒤 설명 "
        + "설명 " * 60
    )
    text = "\n".join(f"{t}\n{b}" for t, b in chunk_markdown(doc, fallback_title="x"))
    assert "SECRET" not in text and "공개 뒤 설명" in text and "앞 설명" in text


def test_unclosed_comment_in_front_matter_also_stops() -> None:
    doc = (
        "---\nsecret: SECRET_Q\ntitle: 쿠모니지 <!-- 메모\n---\n# 쿠모니지\n## 소개\n"
        + "설명 " * 60
    )
    with pytest.raises(ingest.UnclosedCommentError):
        chunk_markdown(doc, fallback_title="x")


def test_unclosed_marker_in_inline_code_also_stops() -> None:
    doc = "# 문서\n\n## 주석 문법\n주석은 `<!--`로 연다. 공개 뒤 설명 " + "설명 " * 60
    with pytest.raises(ingest.UnclosedCommentError):
        chunk_markdown(doc, fallback_title="x")


def test_escaped_backtick_does_not_hide_a_comment() -> None:
    doc = (
        "# 문서\n\n## 설정\n이스케이프 \\` 문자. <!-- `KEY` SECRET_S --> 공개 뒤 설명 "
        + "설명 " * 60
    )
    text = "\n".join(f"{t}\n{b}" for t, b in chunk_markdown(doc, fallback_title="x"))
    assert "SECRET" not in text and "공개 뒤 설명" in text


def test_inline_code_is_dropped_from_titles() -> None:
    doc = "# 문서 `TOKEN=SECRET_T`\n\n## 설정 `KEY=SECRET_U` 정리\n" + "설명 " * 60
    titles = [t for t, _ in chunk_markdown(doc, fallback_title="x")]
    assert titles and all("SECRET" not in t for t in titles)
    assert ingest._title_text("설정 `KEY=SECRET_U` 정리") == "설정"
    assert ingest._title_text("설정 ``KEY=SECRET_V`` 정리") == "설정"
    assert ingest._title_text("설정 ``a ` SECRET_W`` 정리") == "설정"
    assert ingest._title_text("설정 \\` 그리고 `SECRET_X` 정리") == "설정 \\"


def test_html_code_tag_is_dropped_from_titles() -> None:
    assert ingest._title_text("설정 <code>KEY=SECRET_AB</code> 정리") == "설정"


def test_quoted_fence_ends_with_the_quote() -> None:
    doc = (
        "# 문서\n## 소개\n"
        + "설명 " * 60
        + "\n\n> ```\n> SECRET_AC\n## 다음\n공개 설명 "
        + "본문 " * 60
    )
    text = "\n".join(f"{t}\n{b}" for t, b in chunk_markdown(doc, fallback_title="x"))
    assert "SECRET" not in text and "공개 설명" in text


def test_fence_inside_details_without_blank_line_is_not_indexed() -> None:
    doc = (
        "# 문서\n## 소개\n"
        + "설명 " * 60
        + "\n\n<details>\n```\nSECRET_Y=1\n\nSECRET_Z=2\n```\n</details>\n\n"
        "## 다음\n" + "본문 " * 60
    )
    # 파서는 빈 줄에서 HTML 블록을 끝내 뒤 코드를 본문으로 읽는다 — 경계를 추측하지 않고 문서를 멈춘다
    with pytest.raises(ingest.AmbiguousCodeError):
        chunk_markdown(doc, fallback_title="x")
    # 인용 예시가 든 펜스로 짝을 속여도 같다
    quoted = doc.replace("SECRET_Y=1\n", "s = (\n> ```\n> 예시\n> ```\n)\n")
    with pytest.raises(ingest.AmbiguousCodeError):
        chunk_markdown(quoted, fallback_title="x")


def test_fence_marker_inside_closed_comment_does_not_stop_or_cut() -> None:
    doc = (
        "# 문서\n## 소개\n" + "설명 " * 60 + "\n\n<!-- 문법 메모: ```python 으로 연다\n```\n-->\n\n"
        "## 다음\n공개 설명 " + "본문 " * 60
    )
    text = "\n".join(f"{t}\n{b}" for t, b in chunk_markdown(doc, fallback_title="x"))
    assert "문법 메모" not in text and "공개 설명" in text


def test_unclosed_comment_stops_instead_of_guessing() -> None:
    doc = "# 문서\n\n## 공개\n" + "공개 설명 " * 40 + "\n<!-- 닫지 않은 주석\n비밀 값 SECRET-C\n"
    with pytest.raises(ingest.UnclosedCommentError):
        chunk_markdown(doc, fallback_title="x")


def test_discover_refuses_name_longer_than_source_ref(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "kumoniji.md").write_text("x")
    monkeypatch.setattr(ingest, "INBOX", tmp_path)
    assert [n for n, _ in ingest.discover_project_docs()] == ["kumoniji"]
    (tmp_path / f"{'a' * 101}.md").write_text("x")
    with pytest.raises(SystemExit):
        ingest.discover_project_docs()
    assert len(f"portfolio:project/{'a' * 100}#9999999") <= 128


def test_fence_marker_in_trailing_comment_stops_instead_of_guessing() -> None:
    doc = (
        "# 문서\n## 소개\n"
        + "설명 " * 60
        + "끝 <!-- 메모\n```\n-->\n\n```\nSECRET_AD=1\n```\n\n## 다음\n공개 설명 "
        + "본문 " * 60
    )
    # 주석을 빼고 읽은 코드 경계가 원문과 다르다 — 어느 쪽이 맞는지 추측하지 않고 문서를 멈춘다
    with pytest.raises(ingest.AmbiguousCodeError):
        chunk_markdown(doc, fallback_title="x")


def test_comment_inside_quoted_code_keeps_the_quote() -> None:
    doc = (
        "# 문서\n## 소개\n"
        + "설명 " * 60
        + "\n\n> ```\n> a <!-- 메모\n> 계속 -->\n> SECRET_AE=1\n> ```\n\n## 다음\n공개 설명 "
        + "본문 " * 60
    )
    text = "\n".join(f"{t}\n{b}" for t, b in chunk_markdown(doc, fallback_title="x"))
    assert "SECRET" not in text and "공개 설명" in text


def test_comment_on_fence_line_stops_instead_of_guessing() -> None:
    doc = (
        "# 문서\n## 소개\n"
        + "설명 " * 60
        + "\n\n```\n``` <!-- 메모 -->\nSECRET_AF=1\n```\n\n## 다음\n공개 설명 "
        + "본문 " * 60
    )
    with pytest.raises(ingest.AmbiguousCodeError):
        chunk_markdown(doc, fallback_title="x")


def test_indented_comment_line_alone_does_not_stop() -> None:
    doc = (
        "# 문서\n## 소개\n공개 설명 "
        + "설명 " * 60
        + "\n\n    <!-- 편집 메모 -->\n\n"
        + "본문 " * 60
    )
    text = "\n".join(f"{t}\n{b}" for t, b in chunk_markdown(doc, fallback_title="x"))
    assert "편집 메모" not in text and "공개 설명" in text
