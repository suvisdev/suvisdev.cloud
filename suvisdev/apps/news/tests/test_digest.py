"""아침 메일 — 어제 범위, 고르는 순서, 실패 때 안 보내고 기록도 안 남기는지."""

import json
import ssl
from datetime import UTC, date, datetime, timedelta

import httpx
import pytest
from news_fakes import FakeRepo

from news.adapter.outbound.http.ops_agent_night_jobs import failed_jobs
from news.adapter.outbound.kvstore.redis_digest_ledger import (
    _KEEP_IF_MINE,
    MAX_TRIES,
    RedisDigestLedger,
)
from news.adapter.outbound.llm.ollama_article_classifier import OllamaArticleClassifier
from news.adapter.outbound.mail import smtp_digest_mailer
from news.adapter.outbound.mail.smtp_digest_mailer import SmtpDigestMailer
from news.app.dtos.news_dtos import ArticleDto
from news.app.ports.output.news_digest_ports import (
    ArticleClassifierPort,
    ArticleJudgement,
    ClassifierUnavailableError,
    DigestDayStatus,
    DigestLedgerPort,
    DigestMailerPort,
    NightJobsPort,
    NightJobsUnavailableError,
)
from news.app.use_cases.news_digest_interactor import NewsDigestInteractor
from news.domain.digest import (
    MAX_ITEMS,
    DigestItem,
    digest_day,
    digest_window,
    is_due,
    render_digest,
    select_items,
)

NOW = datetime(2026, 11, 9, 0, 30, tzinfo=UTC)  # 한국 시각 09:30


def _article(n: int, title: str = "글", group: str = "lab") -> ArticleDto:
    return ArticleDto(
        id=n,
        title=title,
        url=f"https://a.example/{n}",
        summary="",
        source_domain="a.example",
        source_name="출처",
        published_at=None,
        badge="none",
        reasons_ko=[],
        group=group,
        sort_at=datetime(2026, 11, 8, 3, tzinfo=UTC) + timedelta(minutes=n),
    )


class _Classifier(ArticleClassifierPort):
    def __init__(
        self,
        labels: dict[int, str | None] | None = None,
        down: bool = False,
        focus: dict[int, str] | None = None,
    ) -> None:
        self.labels, self.down, self.focus = labels or {}, down, focus or {}

    async def classify(self, article: ArticleDto) -> ArticleJudgement | None:
        if self.down:
            raise ClassifierUnavailableError("꺼짐")
        label = self.labels.get(article.id, "tech")
        return (
            None
            if label is None
            else ArticleJudgement(label, 3, self.focus.get(article.id, "none"))
        )


class _Mailer(DigestMailerPort):
    def __init__(self, fail: bool = False) -> None:
        self.sent: list[tuple[str, str, str]] = []
        self.fail = fail

    def send(self, *, subject: str, text: str, html: str) -> None:
        if self.fail:
            raise OSError("smtp")
        self.sent.append((subject, text, html))


class _Ledger(DigestLedgerPort):
    def __init__(self, allow: bool = True, holding: bool = True) -> None:
        self.allow, self.holding = allow, holding
        self.finished: list[date] = []
        self.released: list[date] = []
        self.failures = 0

    def begin(self, day: date) -> bool:
        return self.allow

    def record_failure(self, day: date) -> None:
        self.failures += 1

    def keep(self, day: date) -> bool:
        return self.holding

    def release(self, day: date) -> None:
        self.released.append(day)

    def mark_sending(self, day: date) -> None:
        pass

    def unmark_sending(self, day: date) -> None:
        pass

    def finish(self, day: date) -> None:
        self.finished.append(day)

    def day_status(self, day: date) -> DigestDayStatus:
        return DigestDayStatus(state=None, failures=self.failures, gave_up=False)


def _interactor(articles, classifier=None, mailer=None, ledger=None):
    repo = FakeRepo()
    repo.digest_candidates = articles
    mailer, ledger = mailer or _Mailer(), ledger or _Ledger()
    use_case = NewsDigestInteractor(repo, classifier or _Classifier(), mailer, ledger)
    return use_case, mailer, ledger


def test_yesterday_uses_korean_midnight():
    # UTC 11-08 15:30 은 한국 11-09 00:30 — 어제는 11-08 이다
    assert digest_day(datetime(2026, 11, 8, 15, 30, tzinfo=UTC)) == date(2026, 11, 8)
    since, until = digest_window(date(2026, 11, 8))
    assert since == datetime(2026, 11, 7, 15, tzinfo=UTC)
    assert until == datetime(2026, 11, 8, 15, tzinfo=UTC)


def test_due_from_seven_korean_time():
    assert not is_due(datetime(2026, 11, 8, 21, 59, tzinfo=UTC))
    assert is_due(datetime(2026, 11, 8, 22, 0, tzinfo=UTC))


def _item(
    n: int, group: str, hot: str | None = None, value: int = 1, focus: str = "none"
) -> DigestItem:
    return DigestItem(
        title=f"글{n}",
        url=f"https://a/{n}",
        group=group,
        source="s",
        hot_label=hot,
        value=value,
        focus=focus,
    )


def test_select_orders_by_user_focus_before_value():
    picked = select_items(
        [
            _item(1, "lab", value=5),
            _item(2, "ko_media", value=1, focus="korea_global"),
            _item(3, "community", value=1, focus="bigtech"),
            _item(4, "paper", value=1, focus="new_tech"),
        ]
    )
    assert [i.title for i in picked] == ["글4", "글3", "글2", "글1"]


def test_render_shows_focus_tag():
    _, text, html = render_digest(date(2026, 11, 8), [_item(1, "lab", focus="bigtech")])
    assert "대기업 적용 · s" in text and "대기업 적용 · s" in html


def test_select_prefers_study_value_over_source_and_hot():
    picked = select_items([_item(1, "lab", hot="1,000점", value=2), _item(2, "community", value=5)])
    assert [i.title for i in picked] == ["글2", "글1"]


def test_select_caps_total_and_group_then_fills_remaining():
    community = [_item(n, "community") for n in range(20)]
    labs = [_item(100 + n, "lab") for n in range(2)]
    picked = select_items(community + labs)
    assert len(picked) == MAX_ITEMS
    assert [i.group for i in picked[:2]] == ["lab", "lab"]
    # 다른 묶음이 없으면 상한 4를 넘어 채운다
    assert sum(i.group == "community" for i in picked) == MAX_ITEMS - 2


def test_select_puts_hot_first_and_limits_group_when_others_exist():
    groups = [_item(n, "community") for n in range(6)] + [_item(10 + n, "lab") for n in range(6)]
    groups.append(_item(99, "community", hot="1,000점"))
    picked = select_items(groups)
    assert picked[0].hot_label == "1,000점"
    assert sum(i.group == "lab" for i in picked) >= 4


def test_render_escapes_feed_text_and_drops_unsafe_link():
    bad = DigestItem(
        title="<script>x</script>",
        url="javascript:alert(1)",
        group="lab",
        source="<b>출처</b>",
        summary="a&b",
    )
    subject, text, html = render_digest(date(2026, 11, 8), [bad])
    assert subject == "[AI 소식] 11월 8일 AI 기술 소식 1건"
    assert "<script>" not in html and "&lt;script&gt;" in html
    assert "href=" not in html and "<b>출처" not in html and "a&amp;b" in html
    assert "<script>x</script>" in text


@pytest.mark.asyncio
async def test_sends_only_tech_and_records():
    arts = [_article(1, "기술 글"), _article(2, "투자 글"), _article(3, "모름")]
    labels = {2: "industry", 3: None}
    use_case, mailer, ledger = _interactor(arts, _Classifier(labels))
    report = await use_case.send_if_due(NOW)
    assert (report.status, report.candidates, report.tech, report.sent) == ("sent", 3, 1, 1)
    assert "기술 글" in mailer.sent[0][1] and "투자 글" not in mailer.sent[0][1]
    assert ledger.finished == [date(2026, 11, 8)]


@pytest.mark.asyncio
async def test_sends_industry_when_bigtech_or_korea_global():
    arts = [_article(1, "삼성 적용"), _article(2, "국내외 차이"), _article(3, "인수")]
    labels = {1: "industry", 2: "industry", 3: "industry"}
    focus = {1: "bigtech", 2: "korea_global"}
    use_case, mailer, _ = _interactor(arts, _Classifier(labels, focus=focus))
    report = await use_case.send_if_due(NOW)
    assert report.sent == 2 and "인수" not in mailer.sent[0][1]


@pytest.mark.asyncio
async def test_not_due_or_already_sent_does_nothing():
    early = datetime(2026, 11, 8, 21, 0, tzinfo=UTC)
    use_case, mailer, _ = _interactor([_article(1)])
    assert (await use_case.send_if_due(early)).status == "not_due"
    use_case, mailer2, _ = _interactor([_article(1)], ledger=_Ledger(allow=False))
    assert (await use_case.send_if_due(NOW)).status == "skipped"
    assert mailer.sent == [] and mailer2.sent == []


@pytest.mark.asyncio
async def test_model_down_sends_nothing_and_stays_retryable():
    use_case, mailer, ledger = _interactor([_article(1)], _Classifier(down=True))
    assert (await use_case.send_if_due(NOW)).status == "model_unavailable"
    assert mailer.sent == [] and ledger.finished == [] and ledger.failures == 0
    assert len(ledger.released) == 1  # 진행 중 표시를 풀어 다음 주기가 바로 다시 한다


@pytest.mark.asyncio
async def test_lost_lock_before_sending_sends_nothing():
    # 분류·풀이 도중 잠금이 만료되고 다른 실행이 잡았으면 보내지 않는다(같은 메일 두 번 방지)
    use_case, mailer, ledger = _interactor([_article(1)], ledger=_Ledger(holding=False))
    assert (await use_case.send_if_due(NOW)).status == "skipped"
    assert mailer.sent == [] and ledger.finished == []


@pytest.mark.asyncio
async def test_lost_lock_with_no_items_does_not_mark_day_done():
    # 잠금을 잃었으면 '보낼 기사 없음'으로 그날을 끝내지 않는다 — 넘겨받은 실행이 물러나도 다음 주기가 다시 한다
    ledger = _Ledger()
    calls = iter([True, False])  # 분류 전엔 내 잠금, 끝낼 때는 잃음
    ledger.keep = lambda day: next(calls)
    use_case, mailer, _ = _interactor([_article(1)], _Classifier({1: "other"}), ledger=ledger)
    assert (await use_case.send_if_due(NOW)).status == "skipped"
    assert mailer.sent == [] and ledger.finished == []


@pytest.mark.asyncio
async def test_lock_is_kept_for_each_article():
    # 후보가 많아 분류가 15분을 넘겨도 잠금이 만료되지 않게 기사마다 연장한다
    ledger = _Ledger()
    ledger.kept = 0
    original = ledger.keep

    def counting_keep(day):
        ledger.kept += 1
        return original(day)

    ledger.keep = counting_keep
    use_case, _, _ = _interactor([_article(n) for n in range(1, 6)], ledger=ledger)
    assert (await use_case.send_if_due(NOW)).status == "sent"
    assert ledger.kept >= 5


def test_ledger_keep_only_while_holding():
    day = date(2026, 11, 8)
    client = _Redis()
    slow, other = RedisDigestLedger(client), RedisDigestLedger(client)
    assert slow.begin(day) is True and slow.keep(day) is True
    del client.data[f"news:digest:{day}:lock"]  # 15분이 지나 만료
    assert other.begin(day) is True
    assert slow.keep(day) is False and other.keep(day) is True


@pytest.mark.asyncio
async def test_mail_failure_stays_retryable():
    use_case, _, ledger = _interactor([_article(1)], mailer=_Mailer(fail=True))
    assert (await use_case.send_if_due(NOW)).status == "mail_failed"
    assert ledger.finished == [] and ledger.failures == 1
    assert len(ledger.released) == 1  # 잠금을 풀어 다음 주기가 바로 다시 한다


@pytest.mark.asyncio
async def test_no_tech_sends_no_empty_mail():
    use_case, mailer, ledger = _interactor([_article(1)], _Classifier({1: "other"}))
    assert (await use_case.send_if_due(NOW)).status == "no_items"
    assert mailer.sent == [] and len(ledger.finished) == 1


class _Redis:
    def __init__(self) -> None:
        self.data: dict[str, object] = {}

    def get(self, key):
        return self.data.get(key)

    def set(self, key, value, nx=False, ex=None):
        if nx and key in self.data:
            return None
        self.data[key] = value
        return True

    def eval(
        self, script, numkeys, *args
    ):  # 장부의 두 스크립트(_BEGIN·_RELEASE_IF_MINE)를 흉내 낸다
        if numkeys == 3:
            sent, failures, lock, limit, token, _ttl = args
            if sent in self.data or int(self.data.get(failures, 0)) >= limit or lock in self.data:
                return 0
            self.data[lock] = token
            return 1
        if script == _KEEP_IF_MINE:
            key, token, _ttl = args
            return int(self.data.get(key) == token)
        key, token = args
        if self.data.get(key) == token:
            del self.data[key]
            return 1
        return 0

    def delete(self, key):
        return int(self.data.pop(key, None) is not None)

    def incr(self, key):
        self.data[key] = int(self.data.get(key, 0)) + 1
        return self.data[key]

    def expire(self, key, seconds):
        return True


def test_ledger_blocks_concurrent_and_after_send():
    day = date(2026, 11, 8)
    client = _Redis()
    ledger = RedisDigestLedger(client)
    assert ledger.begin(day) is True
    assert ledger.begin(day) is False  # 다른 파드가 진행 중
    del client.data[f"news:digest:{day}:lock"]
    ledger.finish(day)
    assert ledger.begin(day) is False  # 이미 보냄


@pytest.mark.asyncio
async def test_ledger_write_failure_after_send_never_sends_twice():
    # 보낸 뒤 '보냄' 기록이 실패해도(Redis 끊김) 잠금이 풀린 다음 주기가 같은 메일을 다시 보내지 않는다
    client, mailer = _Redis(), _Mailer()
    first = RedisDigestLedger(client)

    def redis_down(day):
        raise ConnectionError("redis")

    first.finish = redis_down
    use_case, _, _ = _interactor([_article(1)], mailer=mailer, ledger=first)
    with pytest.raises(ConnectionError):
        await use_case.send_if_due(NOW)
    client.data.pop(f"news:digest:{digest_day(NOW)}:lock", None)  # 15분이 지나 잠금 만료
    again, _, _ = _interactor([_article(1)], mailer=mailer, ledger=RedisDigestLedger(client))
    assert (await again.send_if_due(NOW)).status == "skipped"
    assert len(mailer.sent) == 1


@pytest.mark.asyncio
async def test_mail_failure_with_redis_ledger_retries_next_cycle():
    # 발송 실패는 '보내는 중' 표시를 지워 다음 주기가 다시 보낸다(한도 안에서)
    client = _Redis()
    use_case, _, _ = _interactor(
        [_article(1)], mailer=_Mailer(fail=True), ledger=RedisDigestLedger(client)
    )
    assert (await use_case.send_if_due(NOW)).status == "mail_failed"
    again, mailer, _ = _interactor([_article(1)], ledger=RedisDigestLedger(client))
    assert (await again.send_if_due(NOW)).status == "sent" and len(mailer.sent) == 1


def test_ledger_release_lets_next_cycle_retry_at_once():
    # 모델을 못 써 물러나면 잠금(15분)을 기다리지 않고 다음 주기가 바로 다시 한다(실패로 세지 않음)
    day = date(2026, 11, 8)
    ledger = RedisDigestLedger(_Redis())
    assert ledger.begin(day) is True
    ledger.release(day)
    assert ledger.begin(day) is True


def test_ledger_release_does_not_drop_someone_elses_lock():
    # 내 잠금이 만료된 뒤 다른 실행이 잡았으면, 늦게 물러나는 내가 그 잠금을 지우지 않는다(중복 발송 방지)
    day = date(2026, 11, 8)
    client = _Redis()
    slow, other = RedisDigestLedger(client), RedisDigestLedger(client)
    assert slow.begin(day) is True
    del client.data[f"news:digest:{day}:lock"]  # 15분이 지나 만료
    assert other.begin(day) is True
    slow.release(day)
    assert RedisDigestLedger(client).begin(day) is False  # other 가 아직 진행 중


def test_ledger_stops_only_after_mail_failures_not_model_outage():
    day = date(2026, 11, 8)
    client = _Redis()
    ledger = RedisDigestLedger(client)
    for _ in range(MAX_TRIES + 2):  # 모델 장애: 발송 실패를 기록하지 않고 주기만 지난다
        assert ledger.begin(day) is True
        del client.data[f"news:digest:{day}:lock"]
    for _ in range(MAX_TRIES):
        assert ledger.begin(day) is True
        del client.data[f"news:digest:{day}:lock"]
        ledger.record_failure(day)
    assert ledger.begin(day) is False


def _classifier(handler) -> OllamaArticleClassifier:
    return OllamaArticleClassifier(
        base_url="http://o", model="m", transport=httpx.MockTransport(handler)
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("content", "expected"),
    [
        ('{"label":"tech","value":5}', ArticleJudgement("tech", 5)),
        ('{"label":"tech","focus":"bigtech","value":4}', ArticleJudgement("tech", 4, "bigtech")),
        ('{"label":"tech","focus":"모름","value":4}', ArticleJudgement("tech", 4)),
        ("[1]", None),
        ('{"label":"tech","value":9}', ArticleJudgement("tech", 5)),
        ('{"label":"tech"}', None),
        ('{"label":"뉴스","value":3}', None),
        ("깨진 출력", None),
    ],
)
async def test_classifier_accepts_only_known_labels(content, expected):
    def handler(_):
        return httpx.Response(200, json={"message": {"content": content}})

    assert await _classifier(handler).classify(_article(1)) == expected


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [400, 404, 422, 500])
async def test_classifier_http_error_is_unavailable(status):
    with pytest.raises(ClassifierUnavailableError):
        await _classifier(lambda _: httpx.Response(status)).classify(_article(1))


@pytest.mark.asyncio
async def test_ollama_client_error_does_not_end_the_day_as_no_items():
    # 올라마가 4xx 를 주면 '형식 틀린 출력'이 아니라 장애다 — 그날을 '기사 없음'으로 끝내지 않고 다음 주기에 다시 한다
    classifier = _classifier(lambda _: httpx.Response(400, json={"error": "bad request"}))
    use_case, mailer, ledger = _interactor([_article(1), _article(2)], classifier)
    assert (await use_case.send_if_due(NOW)).status == "model_unavailable"
    assert mailer.sent == [] and ledger.finished == []


def test_classifier_prompt_contains_article():
    seen = {}

    def handler(request):
        seen.update(json.loads(request.content))
        return httpx.Response(200, json={"message": {"content": '{"label":"other","value":1}'}})

    import asyncio

    asyncio.run(_classifier(handler).classify(_article(1, "제목X")))
    assert "제목X" in seen["messages"][1]["content"] and seen["options"]["temperature"] == 0


def test_smtp_mailer_logs_in_and_sends_html(monkeypatch):
    calls = {}

    class _Smtp:
        def __init__(self, host, port, timeout, context):
            calls["addr"] = (host, port)
            calls["context"] = context

        def __enter__(self):
            return self

        def ehlo(self):
            self.esmtp_features = {"auth": "LOGIN PLAIN XOAUTH2"}

        def __exit__(self, *_):
            return False

        def login(self, user, password):
            calls["login"] = (user, password)
            calls["auth"] = self.esmtp_features["auth"]

        def send_message(self, message):
            calls["message"] = message

    monkeypatch.setattr(smtp_digest_mailer.smtplib, "SMTP_SSL", _Smtp)
    SmtpDigestMailer(user="me@x", password="pw", to="you@x").send(
        subject="제목", text="본문", html="<p>본문</p>"
    )
    assert calls["addr"] == ("smtp.gmail.com", 465) and calls["login"] == ("me@x", "pw")
    assert calls["auth"] == "PLAIN"
    assert calls["context"].verify_mode == ssl.CERT_REQUIRED and calls["context"].check_hostname
    message = calls["message"]
    assert message["To"] == "you@x" and message["Subject"] == "제목"
    assert message.get_body(("html",)).get_content().strip() == "<p>본문</p>"


def test_ledger_day_status_reads_without_locking():
    client = _Redis()
    ledger = RedisDigestLedger(client)
    day = date(2026, 12, 16)
    assert ledger.day_status(day) == DigestDayStatus(state=None, failures=0, gave_up=False)
    for _ in range(MAX_TRIES):
        ledger.record_failure(day)
    assert ledger.day_status(day).gave_up is True
    ledger.finish(day)
    assert ledger.day_status(day).state == "sent"
    assert not any(k.endswith(":lock") for k in client.data)  # 읽기만 한다


class _NightJobs(NightJobsPort):
    def __init__(self, failed: list[str] | None = None, down: bool = False) -> None:
        self.failed, self.down = failed or [], down

    async def failed_jobs(self) -> list[str]:
        if self.down:
            raise NightJobsUnavailableError("ConnectError")
        return self.failed


def _with_night_jobs(articles, classifier, night_jobs):
    mailer, ledger = _Mailer(), _Ledger()
    use_case = NewsDigestInteractor(FakeRepo(), classifier, mailer, ledger, night_jobs=night_jobs)
    use_case._repository.digest_candidates = articles
    return use_case, mailer, ledger


@pytest.mark.asyncio
async def test_night_job_failure_goes_on_top_of_mail():
    use_case, mailer, _ = _with_night_jobs([_article(1)], _Classifier(), _NightJobs(["DB 백업"]))
    assert (await use_case.send_if_due(NOW)).status == "sent"
    _, text, html = mailer.sent[0]
    assert text.index("DB 백업: 마지막 실행 실패") < text.index("1. ")
    assert "확인할 것" in html


@pytest.mark.asyncio
async def test_night_job_failure_is_mailed_even_without_news():
    use_case, mailer, ledger = _with_night_jobs(
        [_article(1)], _Classifier({1: "other"}), _NightJobs(down=True)
    )
    assert (await use_case.send_if_due(NOW)).status == "sent"
    subject, text, _ = mailer.sent[0]
    assert "소식 없음" in subject and "밤 작업 결과를 읽지 못함" in text
    assert len(ledger.finished) == 1


@pytest.mark.asyncio
async def test_no_news_and_no_failures_sends_nothing():
    use_case, mailer, _ = _with_night_jobs([_article(1)], _Classifier({1: "other"}), _NightJobs())
    assert (await use_case.send_if_due(NOW)).status == "no_items"
    assert mailer.sent == []


def test_failed_jobs_reads_agent_timers():
    timers = [
        {
            "unit": "db-backup",
            "label": "DB 백업",
            "loaded": True,
            "result": "exit-code",
            "exit_status": 2,
        },
        {"unit": "docs-sync", "loaded": True, "result": "success", "exit_status": 0},
        {"unit": "nightly-backfill", "loaded": True, "running": True, "result": "success"},
        {"unit": "kumoniji-vm-backup", "loaded": True, "error": "systemctl 시간 초과(5s)"},
        {"unit": "kumoniji-security-check", "loaded": False, "result": "exit-code"},  # 이 PC에 없음
    ]
    assert failed_jobs(timers) == ["DB 백업", "kumoniji-vm-backup"]  # label 없으면 유닛 이름
