"""news 아침 메일 정답셋 평가 — 불필요한 기사와 틀린 풀이(2026-12-16, SPEC news).

정답셋 `apps/news/_docs/digest_gold.jsonl` 한 줄 = 기사 하나. 모델 입력(제목·한국어 요약·출처)을 줄에 담아 DB 없이 돈다.
  task "classify": 운영 분류기(7.8B)로 메일에 넣을지 본다 — 운영과 같은 규칙(label tech, 또는 focus bigtech·korea_global).
                   expect.send 와 같으면 맞음.
  task "explain":  운영 풀이기(7.8B)로 풀이를 쓰고 expect.must(꼭 있어야 할 말)가 다 있고 expect.must_not(나오면 틀린 말)이
                   없으면 맞음. 원문은 운영처럼 그때 받아 온다(--no-page 면 요약만) — 풀이는 temperature 0.2 라 돌릴 때마다 조금 다르다.
kind: unneeded(메일에 넣으면 안 되는 글) · wrong_explanation(틀린 풀이가 나왔던 글) · ok(지금 맞아야 하는 글 — 반대 방향 확인)
      send·skip(12-18: 12-16·17 메일 후보 전체를 Claude·Codex가 따로 판정 — 둘이 다르면 needs_review. 모델 오류를 골라 담은 게 아니라 하루치 그대로)
needs_review: true 인 줄은 사람이 라벨을 확인하기 전이라 점수에서 뺀다(--include-review 로 넣어 볼 수 있다).

Usage (suvisdev 폴더에서, 노트북 올라마 — 앱 이미지에 httpx·bs4 가 있다):
  docker run --rm --memory=3g --memory-swap=3g --network host -v "$PWD":/suvisdev -w /suvisdev \
    -e PYTHONPATH=/suvisdev:/suvisdev/apps suvisdev-app:latest python scripts/eval_news_gold.py [--task classify]
"""

from __future__ import annotations

import argparse
import asyncio
import json
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

from news.adapter.outbound.http.article_page_reader import HttpArticlePageReader
from news.adapter.outbound.llm.ollama_article_classifier import OllamaArticleClassifier
from news.adapter.outbound.llm.ollama_article_explainer import OllamaArticleExplainer
from news.app.dtos.news_dtos import ArticleDto
from news.app.use_cases.news_digest_interactor import _ALWAYS_SEND_FOCUS
from news.domain.digest import DigestItem, Explanation

_GOLD = Path(__file__).resolve().parents[1] / "apps/news/_docs/digest_gold.jsonl"


def _article(i: dict[str, Any]) -> ArticleDto:
    return ArticleDto(
        id=i["article_id"],
        title=i["title"],
        url=i["url"],
        summary=i.get("summary", ""),
        source_domain="",
        source_name=i["source"],
        published_at=None,
        badge="",
        reasons_ko=[],
        group=i["group"],
        title_ko=i.get("title_ko"),
        summary_ko=i.get("summary_ko"),
    )


def _text(ex: Explanation | None) -> str:
    return "" if ex is None else "\n".join((ex.easy, ex.why, *ex.pros, *ex.cons))


async def _classify(clf: OllamaArticleClassifier, i: dict[str, Any]) -> dict[str, Any]:
    j = await clf.classify(_article(i))
    send = j is not None and (j.label == "tech" or j.focus in _ALWAYS_SEND_FOCUS)
    got = None if j is None else {"label": j.label, "focus": j.focus, "value": j.value}
    return {"ok": send == i["expect"]["send"], "send": send, "got": got}


async def _explain(
    ex: OllamaArticleExplainer, reader: HttpArticlePageReader | None, i: dict[str, Any]
) -> dict[str, Any]:
    item = DigestItem(
        title=i.get("title_ko") or i["title"],
        url=i["url"],
        group=i["group"],
        source=i["source"],
        summary=i.get("summary_ko") or "",
    )
    page = await reader.read(i["url"]) if reader else ""
    text = _text(await ex.explain(item, page)).casefold()
    missing = [m for m in i["expect"].get("must", []) if m.casefold() not in text]
    found = [m for m in i["expect"].get("must_not", []) if m.casefold() in text]
    return {
        "ok": bool(text) and not missing and not found,
        "missing": missing,
        "found": found,
        "from_page": bool(page),
        "got": text,
    }


async def run(args: argparse.Namespace) -> None:
    items = [
        json.loads(line)
        for line in args.gold.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    items = [i for i in items if args.task in (None, i["task"])]
    skipped = sum(1 for i in items if i.get("needs_review"))
    if not args.include_review:
        items = [i for i in items if not i.get("needs_review")]
    clf, ex = OllamaArticleClassifier(), OllamaArticleExplainer(timeout=120.0)
    reader = None if args.no_page else HttpArticlePageReader()

    results: list[dict[str, Any]] = []
    t0 = time.perf_counter()
    for i in items:
        r = await (_classify(clf, i) if i["task"] == "classify" else _explain(ex, reader, i))
        r |= {"id": i["id"], "task": i["task"], "kind": i["kind"]}
        results.append(r)
        mark = "O" if r["ok"] else "X"
        detail = r.get("got") if i["task"] == "classify" else (r["missing"], r["found"])
        print(f"{mark} {i['id']:<8} {i['task']:<8} {i['kind']:<17} {detail}", flush=True)

    by: dict[tuple[str, str], list[bool]] = defaultdict(list)
    for r in results:
        by[(r["task"], r["kind"])].append(r["ok"])
    note = "포함" if args.include_review else "제외"
    print(f"\n{len(results)}건 {time.perf_counter() - t0:.0f}초 (needs_review {skipped}건 {note})")
    for (task, kind), oks in sorted(by.items()):
        print(f"  {task:<8} {kind:<17} {sum(oks)}/{len(oks)} = {sum(oks) / len(oks):.2f}")
    if args.json:
        args.json.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gold", type=Path, default=_GOLD)
    parser.add_argument("--task", choices=("classify", "explain"))
    parser.add_argument("--include-review", action="store_true")
    parser.add_argument("--no-page", action="store_true", help="원문을 받지 않고 요약만으로 풀이")
    parser.add_argument("--json", type=Path, help="기사별 결과(모델 출력 포함)를 저장할 경로")
    asyncio.run(run(parser.parse_args()))


if __name__ == "__main__":
    main()
