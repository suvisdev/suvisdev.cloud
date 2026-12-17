"""영상·팟캐스트 인사이트(12-17) — 쇼츠 건너뛰기, 자막 어댑터, 자막 → 인사이트, 아침 메일 영상 칸."""

import json
import time
from datetime import UTC, date, datetime, timedelta

import httpx
import pytest
from news_fakes import FakeRepo, FakeSummarizer
from youtube_transcript_api import IpBlocked, TranscriptsDisabled

from news.adapter.outbound.http.rss_feed_reader import load_latest_feeds, parse_feed
from news.adapter.outbound.http.youtube_transcript import YoutubeTranscriptReader, video_id
from news.adapter.outbound.llm.ollama_ko_summarizer import OllamaKoSummarizer
from news.app.dtos.news_dtos import ArticleDto, FeedSource, SummaryTarget
from news.app.ports.output.news_digest_ports import (
    ArticleClassifierPort,
    ArticleJudgement,
    DigestDayStatus,
    DigestLedgerPort,
    DigestMailerPort,
)
from news.app.ports.output.news_source_ports import TranscriptPort, TranscriptUnavailableError
from news.app.use_cases.news_digest_interactor import NewsDigestInteractor
from news.app.use_cases.news_summarize_interactor import NewsSummarizeInteractor
from news.domain.digest import DigestItem, render_digest
from news.domain.ko_summary import CHUNK_WORDS, MAX_CHUNKS, parse_insights, transcript_chunks
from news.domain.sections import GROUPS

# ── 피드 ─────────────────────────────────────────────────
_YT = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns:yt="http://www.youtube.com/xml/schemas/2015" xmlns:media="http://search.yahoo.com/mrss/" xmlns="http://www.w3.org/2005/Atom">
<title>채널</title>
<entry><id>yt:video:aaaaaaaaaaa</id><title>RAG 실전 발표</title>
<link rel="alternate" href="https://www.youtube.com/watch?v=aaaaaaaaaaa"/>
<published>2026-12-16T09:00:00+00:00</published>
<media:group><media:title>RAG 실전 발표</media:title>
<media:description>RAG 파이프라인을 실제 서비스에 붙인 경험을 나눈 발표입니다.</media:description></media:group></entry>
<entry><id>yt:video:bbbbbbbbbbb</id><title>1분 요약 #shorts</title>
<link rel="alternate" href="https://www.youtube.com/shorts/bbbbbbbbbbb"/>
<published>2026-12-16T10:00:00+00:00</published>
<media:group><media:description>짧은 영상</media:description></media:group></entry>
</feed>"""


def test_youtube_feed_skips_shorts_and_reads_description():
    feed = FeedSource(name="테디노트", url="https://www.youtube.com/feeds/x", group="video")
    (a,) = parse_feed(_YT.encode(), feed)
    assert a.url == "https://www.youtube.com/watch?v=aaaaaaaaaaa"
    assert a.summary.startswith("RAG 파이프라인") and a.published_at is not None
    assert a.section == "ai" and a.group == "video"


def test_video_group_is_in_ai_section_with_feeds():
    assert GROUPS["video"] == ("ai", "영상·팟캐스트")
    videos = [f for f in load_latest_feeds() if f.group == "video"]
    assert len(videos) == 12 and all("youtube.com/feeds/videos.xml" in f.url for f in videos)


# ── 자막 어댑터 (가짜 라이브러리) ─────────────────────────────
class _Snippet:
    def __init__(self, text: str) -> None:
        self.text = text


class _FakeApi:
    calls: list[tuple[str, list[str]]] = []
    error: Exception | None = None
    delay = 0.0

    def fetch(self, vid: str, languages: list[str]):
        _FakeApi.calls.append((vid, languages))
        if _FakeApi.delay:
            time.sleep(_FakeApi.delay)
        if _FakeApi.error:
            raise _FakeApi.error
        return [_Snippet("안녕하세요\n오늘은"), _Snippet(" RAG 이야기 ")]


@pytest.fixture
def fake_api():
    _FakeApi.calls, _FakeApi.error, _FakeApi.delay = [], None, 0.0
    return _FakeApi


@pytest.mark.parametrize(
    ("url", "vid"),
    [
        ("https://www.youtube.com/watch?v=dQw4w9WgXcQ", "dQw4w9WgXcQ"),
        ("https://www.youtube.com/watch?feature=x&v=dQw4w9WgXcQ", "dQw4w9WgXcQ"),
        ("https://youtu.be/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
        ("https://example.com/post", None),
    ],
)
def test_video_id_from_link(url, vid):
    assert video_id(url) == vid


@pytest.mark.asyncio
async def test_transcript_joins_snippets_with_korean_then_english(fake_api):
    reader = YoutubeTranscriptReader(api_factory=fake_api)
    text = await reader.fetch("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
    assert text == "안녕하세요 오늘은 RAG 이야기"
    assert fake_api.calls == [("dQw4w9WgXcQ", ["ko", "en"])]


@pytest.mark.asyncio
async def test_no_transcript_is_none(fake_api):
    reader = YoutubeTranscriptReader(api_factory=fake_api)
    assert await reader.fetch("https://example.com/post") is None and fake_api.calls == []
    fake_api.error = TranscriptsDisabled("dQw4w9WgXcQ")
    assert await reader.fetch("https://youtu.be/dQw4w9WgXcQ") is None


@pytest.mark.asyncio
async def test_blocked_or_timeout_raises_to_retry_later(fake_api):
    # 12-17 운영: 28건을 한꺼번에 요청해 IpBlocked — 설명글로 넘어가지 않고 다음에 다시
    reader = YoutubeTranscriptReader(api_factory=fake_api)
    fake_api.error = IpBlocked("dQw4w9WgXcQ")
    with pytest.raises(TranscriptUnavailableError):
        await reader.fetch("https://youtu.be/dQw4w9WgXcQ")
    fake_api.error, fake_api.delay = None, 0.3
    slow = YoutubeTranscriptReader(timeout=0.05, api_factory=fake_api)
    with pytest.raises(TranscriptUnavailableError):
        await slow.fetch("https://youtu.be/dQw4w9WgXcQ")


# ── 자막 → 인사이트 ────────────────────────────────────────
def test_chunks_cap_long_transcripts():
    assert transcript_chunks("") == []
    assert transcript_chunks("a b c") == ["a b c"]
    chunks = transcript_chunks("w " * (CHUNK_WORDS * (MAX_CHUNKS + 3)))
    assert len(chunks) == MAX_CHUNKS and all(len(c.split()) == CHUNK_WORDS for c in chunks)


def test_parse_insights_makes_bullet_lines_and_rejects_too_few():
    raw = json.dumps(
        {
            "title_ko": "RAG 실전 발표",
            "insights": [
                "· 문서 파싱이 검색 품질을 좌우한다",
                "- 표는 VLM으로 읽는다",
                "답변 정확도 12% 향상",
                "x",
            ],
        },
        ensure_ascii=False,
    )
    out = parse_insights(raw, "RAG in practice")
    assert out is not None and out.title_ko == "RAG 실전 발표"
    assert out.summary_ko.split("\n") == [
        "· 문서 파싱이 검색 품질을 좌우한다",
        "· 표는 VLM으로 읽는다",
        "· 답변 정확도 12% 향상",
    ]  # 글머리표는 하나로, 한글 없는 줄은 뺀다
    assert parse_insights('{"title_ko": "t", "insights": ["하나", "둘"]}', "t") is None
    assert parse_insights("not json", "t") is None


def _video_target(
    i: int = 1, url: str = "https://youtu.be/dQw4w9WgXcQ", fetched_at: datetime | None = None
) -> SummaryTarget:
    return SummaryTarget(
        id=i,
        title="RAG in practice",
        summary="A talk about RAG pipelines in production services.",
        body="",
        source_name="테디노트",
        section="ai",
        url=url,
        group="video",
        fetched_at=fetched_at,
    )


def _ollama(replies: list[dict]) -> tuple[OllamaKoSummarizer, list[dict]]:
    seen: list[dict] = []

    def handler(req: httpx.Request) -> httpx.Response:
        seen.append(json.loads(req.content))
        content = json.dumps(replies[min(len(seen), len(replies)) - 1], ensure_ascii=False)
        return httpx.Response(200, json={"message": {"content": content}})

    summarizer = OllamaKoSummarizer(
        base_url="http://o.test", transport=httpx.MockTransport(handler)
    )
    return summarizer, seen


_INSIGHTS = {"title_ko": "RAG 실전", "insights": ["첫째 주장", "둘째 기법", "셋째 숫자 3배"]}


@pytest.mark.asyncio
async def test_short_transcript_is_one_call():
    s, seen = _ollama([_INSIGHTS])
    out = await s.summarize_video(_video_target(), "짧은 자막 " * 100)
    assert out is not None and out.summary_ko.startswith("· 첫째 주장\n")
    assert len(seen) == 1 and "자막: 짧은 자막" in seen[0]["messages"][1]["content"]


@pytest.mark.asyncio
async def test_long_transcript_notes_each_capped_chunk_then_merges():
    s, seen = _ollama([{"notes": ["조각 메모"]}] * MAX_CHUNKS + [_INSIGHTS])
    out = await s.summarize_video(_video_target(), "w " * (CHUNK_WORDS * 20))
    assert out is not None
    assert len(seen) == MAX_CHUNKS + 1  # 앞 6조각 메모 + 합치기 1번
    last = seen[-1]["messages"][1]["content"]
    assert "부분 메모:" in last and last.count("- 조각 메모") == MAX_CHUNKS


@pytest.mark.asyncio
async def test_bad_chunk_notes_fail_without_merging():
    s, seen = _ollama([{"notes": []}])
    assert await s.summarize_video(_video_target(), "w " * (CHUNK_WORDS * 2)) is None
    assert len(seen) == 1


class _Transcripts(TranscriptPort):
    def __init__(self, text: str | None, *, blocked: bool = False) -> None:
        self.text, self.urls, self.blocked = text, [], blocked

    async def fetch(self, url: str) -> str | None:
        self.urls.append(url)
        if self.blocked:
            raise TranscriptUnavailableError("IpBlocked")
        return self.text


def _plain(i: int) -> SummaryTarget:
    return SummaryTarget(id=i, title="Paper", summary="x", body="", source_name="a", section="ai")


@pytest.mark.asyncio
async def test_interactor_uses_transcript_for_video_only():
    repo = FakeRepo()
    repo.summary_queue = [_video_target(1), _plain(2)]
    transcripts = _Transcripts("자막 내용")
    use_case = NewsSummarizeInteractor(repo, FakeSummarizer(), transcripts)
    report = await use_case.summarize_pending(10)
    assert report.done == 2 and transcripts.urls == ["https://youtu.be/dQw4w9WgXcQ"]
    assert repo.summaries[1][0].summary_ko == "· 자막: 자막 내용"
    assert repo.summaries[2][0].summary_ko == "요약: Paper"


@pytest.mark.asyncio
async def test_interactor_falls_back_to_description_without_transcript():
    repo = FakeRepo()
    repo.summary_queue = [_video_target(1)]
    await NewsSummarizeInteractor(repo, FakeSummarizer(), _Transcripts(None)).summarize_pending(10)
    assert repo.summaries[1][0].summary_ko == "요약: RAG in practice"


@pytest.mark.asyncio
async def test_interactor_paces_transcripts_per_run():
    repo = FakeRepo()
    repo.summary_queue = [_video_target(i) for i in range(1, 6)] + [_plain(9)]
    transcripts = _Transcripts("자막 내용")
    report = await NewsSummarizeInteractor(repo, FakeSummarizer(), transcripts).summarize_pending(
        10
    )
    # 한 주기에 자막 3건만, 나머지 영상은 실패로 세지 않고 다음 주기로
    assert len(transcripts.urls) == 3 and report.done == 4 and report.failed == 0
    assert sorted(repo.summaries) == [1, 2, 3, 9]


@pytest.mark.asyncio
async def test_interactor_blocked_skips_new_videos_and_stops_asking():
    repo = FakeRepo()
    fresh = datetime.now(UTC)
    old = fresh - timedelta(days=2)
    repo.summary_queue = [
        _video_target(1, fetched_at=fresh),
        _video_target(2, fetched_at=fresh),
        _video_target(3, fetched_at=old),
        _plain(9),
    ]
    transcripts = _Transcripts(None, blocked=True)
    report = await NewsSummarizeInteractor(repo, FakeSummarizer(), transcripts).summarize_pending(
        10
    )
    # 막히면 같은 주기에 다시 두드리지 않는다. 새 영상은 다음에, 하루 넘게 기다린 영상은 설명글로
    assert len(transcripts.urls) == 1 and report.failed == 0
    assert sorted(repo.summaries) == [3, 9]
    assert repo.summaries[3][0].summary_ko == "요약: RAG in practice"


# ── 아침 메일 영상 칸 ──────────────────────────────────────
NOW = datetime(2026, 12, 17, 0, 30, tzinfo=UTC)  # 한국 시각 09:30


def _video(n: int, summary_ko: str | None = "· 핵심 하나\n· 핵심 둘\n· 핵심 셋") -> ArticleDto:
    return ArticleDto(
        id=n,
        title=f"Video {n}",
        url=f"https://www.youtube.com/watch?v=vid{n:08d}",
        summary="",
        source_domain="youtube.com",
        source_name=f"채널{n}",
        published_at=None,
        badge="none",
        reasons_ko=[],
        group="video",
        sort_at=datetime(2026, 12, 16, 3, tzinfo=UTC) + timedelta(minutes=n),
        title_ko=f"영상 {n}",
        summary_ko=summary_ko,
    )


def _lab(n: int) -> ArticleDto:
    return ArticleDto(
        id=n,
        title=f"Lab {n}",
        url=f"https://a.example/{n}",
        summary="",
        source_domain="a.example",
        source_name="출처",
        published_at=None,
        badge="none",
        reasons_ko=[],
        group="lab",
        sort_at=datetime(2026, 12, 16, 3, tzinfo=UTC),
    )


class _Classifier(ArticleClassifierPort):
    def __init__(self, label: str = "tech") -> None:
        self.label, self.seen = label, []

    async def classify(self, article: ArticleDto) -> ArticleJudgement | None:
        self.seen.append(article.id)
        return ArticleJudgement(self.label, 3, "none")


class _Mailer(DigestMailerPort):
    def __init__(self) -> None:
        self.sent: list[tuple[str, str, str]] = []

    def send(self, *, subject: str, text: str, html: str) -> None:
        self.sent.append((subject, text, html))


class _Ledger(DigestLedgerPort):
    def begin(self, day: date) -> bool:
        return True

    def record_failure(self, day: date) -> None:
        pass

    def keep(self, day: date) -> bool:
        return True

    def release(self, day: date) -> None:
        pass

    def mark_sending(self, day: date) -> None:
        pass

    def unmark_sending(self, day: date) -> None:
        pass

    def finish(self, day: date) -> None:
        pass

    def day_status(self, day: date) -> DigestDayStatus:
        return DigestDayStatus(state=None, failures=0, gave_up=False)


def _digest(articles: list[ArticleDto], label: str = "tech"):
    repo = FakeRepo()
    repo.digest_candidates = articles
    classifier, mailer = _Classifier(label), _Mailer()
    return NewsDigestInteractor(repo, classifier, mailer, _Ledger()), classifier, mailer


@pytest.mark.asyncio
async def test_digest_puts_newest_five_videos_in_own_box_without_classifying():
    videos = [_video(n) for n in range(1, 8)] + [_video(9, summary_ko=None), _video(10, "")]
    use_case, classifier, mailer = _digest([_lab(100), *videos])
    report = await use_case.send_if_due(NOW)
    assert (report.status, report.candidates, report.sent) == ("sent", 1, 1)
    assert classifier.seen == [100]  # 영상은 분류하지 않는다
    subject, text, html = mailer.sent[0]
    assert "영상 5건" in subject
    assert text.index("Lab 100") < text.index("영상·팟캐스트")  # 기술 소식 뒤
    box = text[text.index("영상·팟캐스트") :]
    for n, v in enumerate((7, 6, 5, 4, 3), 1):  # 최신순 5건
        assert f"{n}. 영상 {v}\n" in box
    assert "영상 2\n" not in box and "영상 9" not in box and "영상 10" not in box
    assert "   · 핵심 하나" in box and "채널7" in box
    assert "<li>핵심 둘</li>" in html and "https://www.youtube.com/watch?v=vid00000007" in html


@pytest.mark.asyncio
async def test_digest_sends_videos_even_without_tech_news():
    use_case, _, mailer = _digest([_lab(100), _video(1)], label="other")
    assert (await use_case.send_if_due(NOW)).status == "sent"
    subject, text, _ = mailer.sent[0]
    assert "소식 없음 · 영상 1건" in subject and "1. 영상 1" in text


@pytest.mark.asyncio
async def test_digest_without_insight_videos_and_tech_sends_nothing():
    use_case, _, mailer = _digest([_video(1, summary_ko=None)], label="other")
    assert (await use_case.send_if_due(NOW)).status == "no_items" and mailer.sent == []


def test_render_without_videos_has_no_box():
    item = DigestItem(title="글", url="https://a.example/1", group="lab", source="출처")
    subject, text, html = render_digest(date(2026, 12, 16), [item])
    assert subject == "[AI 소식] 12월 16일 AI 기술 소식 1건"
    assert "영상·팟캐스트" not in text and "영상·팟캐스트" not in html
