import asyncio
import json
from datetime import UTC, datetime, timedelta

import httpx
import pytest

from news.adapter.outbound.llm import host_memory
from news.adapter.outbound.llm.ollama_article_classifier import OllamaArticleClassifier
from news.adapter.outbound.llm.ollama_ko_summarizer import OllamaKoSummarizer
from news.app.dtos.news_dtos import ArticleDto, SummaryTarget
from news.app.ports.output.news_digest_ports import ClassifierUnavailableError, ModelMemoryLowError
from news.app.ports.output.news_summarizer_port import SummarizerUnavailableError

MODEL = "exaone3.5:7.8b"
NUM_CTX = host_memory.NUM_CTX
MODEL_MB = 4544  # /api/tags 의 7.8B 크기(가짜)
# 7.8B 구조(실측 exaone3.5:7.8b /api/show) — 8192 토큰 KV 캐시 1,024MB(4096이면 512)
SHAPE_78B = {
    "general.architecture": "exaone",
    "exaone.block_count": 32,
    "exaone.embedding_length": 4096,
    "exaone.attention.head_count": 32,
    "exaone.attention.head_count_kv": 8,
    "exaone.context_length": 32768,
}
EXTRA = 1024 + host_memory.RUNTIME_MB  # 파일 크기 위에 더 필요한 양
OK = MODEL_MB + EXTRA
LOW = OK - 1
BUDGET = host_memory.WAIT_BUDGET.total_seconds()
_REAL_HOST_AVAILABLE_MB = host_memory.host_available_mb
_REAL_LOADED = host_memory._loaded  # conftest 가 덮기 전(수집 시점)의 원래 함수
_REAL_INSTALLED = host_memory._installed
_REAL_MODEL_INFO = host_memory._model_info


class Clock:
    """가짜 시계 — sleep 이 시간을 앞으로 돌린다. 기다린 초를 모은다."""

    def __init__(self) -> None:
        self.now = datetime.now(UTC)
        self.waits: list[float] = []

    def advance(self, seconds: float) -> None:
        self.now += timedelta(seconds=seconds)


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    monkeypatch.setattr(host_memory, "_loaded", _REAL_LOADED)
    monkeypatch.setattr(host_memory, "_installed", _REAL_INSTALLED)

    async def shape(*_a, **_k):  # 가짜 핸들러마다 /api/show 를 넣지 않게 — 구조 계산은 따로 시험
        return dict(SHAPE_78B)

    monkeypatch.setattr(host_memory, "_model_info", shape)
    host_memory.new_cycle()  # 테스트끼리 대기 예산이 새지 않게
    c = Clock()
    monkeypatch.setattr(host_memory, "_now", lambda: c.now)
    monkeypatch.setattr(host_memory, "_monotonic", lambda: c.now.timestamp())

    async def fake_sleep(s):
        c.waits.append(s)
        c.advance(s)

    monkeypatch.setattr(host_memory.asyncio, "sleep", fake_sleep)
    return c


def summary_target() -> SummaryTarget:
    return SummaryTarget(
        id=1,
        title="Sparse Mixture of Experts at Scale",
        summary="We study sparse experts.",
        body="",
        source_name="arXiv",
        section="ai",
    )


def _ollama(
    clock: Clock,
    loaded: list[str],
    seen: list[str],
    context_length: int = NUM_CTX,
    expires_in: timedelta = timedelta(minutes=2),
):
    """loaded 이름들은 context_length 로, 지금부터 expires_in 동안 올라 있다. loaded 를 고치면 다른 곳이 올린 것."""

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.path)
        if request.url.path == "/api/tags":
            model = {"name": MODEL, "size": MODEL_MB * 2**20, "digest": "d1"}
            return httpx.Response(200, json={"models": [model]})
        if request.url.path == "/api/ps":
            expires = (clock.now + expires_in).isoformat()
            models = [
                {
                    "name": n,
                    "model": n,
                    "digest": "d1",
                    "context_length": context_length,
                    "expires_at": expires,
                }
                for n in loaded
            ]
            return httpx.Response(200, json={"models": models})
        content = json.dumps({"title_ko": "제목", "summary_ko": "요약"})
        return httpx.Response(200, json={"message": {"content": content}})

    return httpx.MockTransport(handler)


def _memory(monkeypatch, values: list[int]) -> None:
    """여유 메모리는 values 를 차례로 돌려준다(마지막 값 유지)."""
    monkeypatch.setattr(
        host_memory, "host_available_mb", lambda: values.pop(0) if len(values) > 1 else values[0]
    )


def _summarizer(transport) -> OllamaKoSummarizer:
    return OllamaKoSummarizer(
        base_url="http://host.docker.internal:11434", model=MODEL, transport=transport
    )


async def _summarize_gives_up(clock: Clock, **ollama) -> None:
    seen: list[str] = []
    with pytest.raises(SummarizerUnavailableError):
        await _summarizer(_ollama(clock, seen=seen, **ollama)).summarize(summary_target())
    assert "/api/chat" not in seen


@pytest.mark.asyncio
async def test_loaded_model_is_called_without_memory_check(monkeypatch, clock):
    # 이미 올라 있으면 새로 쓸 메모리가 없다 — 여유가 적어도 기다리지 않고 부른다
    _memory(monkeypatch, [LOW])
    seen: list[str] = []
    assert await _summarizer(_ollama(clock, [MODEL], seen)).summarize(summary_target())
    assert clock.waits == [] and seen == ["/api/tags", "/api/ps", "/api/chat"]


@pytest.mark.asyncio
async def test_unknown_model_size_uses_only_loaded_model(monkeypatch, clock):
    # /api/tags 로 크기를 모르면 메모리가 넉넉해 보여도 새로 올리지 않는다 — 이미 올라 있을 때만 쓴다
    _memory(monkeypatch, [100_000])

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": MODEL}]})  # 크기 없음 — 모름
        if request.url.path == "/api/ps":
            return httpx.Response(200, json={"models": []})
        return httpx.Response(200, json={"message": {"content": "{}"}})

    await _summarize_gives_up_with(httpx.MockTransport(handler))


async def _summarize_gives_up_with(transport) -> None:
    with pytest.raises(SummarizerUnavailableError):
        await _summarizer(transport).summarize(summary_target())


@pytest.mark.asyncio
async def test_memory_read_after_size_lookup(monkeypatch, clock):
    # 크기를 묻는 동안 메모리가 줄면 줄어든 값으로 판정한다
    free = [10_000]
    monkeypatch.setattr(host_memory, "host_available_mb", lambda: free[0])
    seen: list[str] = []
    inner = _ollama(clock, [], seen)

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/tags":
            free[0] = 2000  # 묻는 동안 다른 프로그램이 메모리를 씀
        return inner.handle_request(request)

    with pytest.raises(SummarizerUnavailableError):
        await _summarizer(httpx.MockTransport(handler)).summarize(summary_target())
    assert "/api/chat" not in seen


@pytest.mark.asyncio
async def test_waits_until_memory_frees_then_loads(monkeypatch, clock):
    _memory(monkeypatch, [LOW, LOW, OK])
    seen: list[str] = []
    transport = _ollama(clock, ["bge-m3-cpu:latest"], seen)
    assert await _summarizer(transport).summarize(summary_target())
    assert clock.waits == [host_memory.WAIT_SECONDS] * 2 and seen[-1] == "/api/chat"


@pytest.mark.asyncio
async def test_gives_up_without_loading_after_budget(monkeypatch, clock):
    # 끝까지 모자라면 9분만 기다리고 모델을 부르지 않는다 — '응답 없음'으로 그 주기의 요약을 멈춤(대기열은 다음 주기로)
    _memory(monkeypatch, [LOW])
    await _summarize_gives_up(clock, loaded=[])
    assert sum(clock.waits) == BUDGET


@pytest.mark.asyncio
async def test_budget_is_shared_within_period(monkeypatch, clock):
    # 요약이 5분 기다려 성공한 뒤 같은 주기에 요약이 또 모자라면(모델이 내려감) 남은 4분만 기다린다 — 한 주기 대기는 합쳐 9분
    _memory(monkeypatch, [LOW] * 5 + [OK])
    assert await _summarizer(_ollama(clock, [], [])).summarize(summary_target())
    assert sum(clock.waits) == 300
    _memory(monkeypatch, [LOW])
    await _summarize_gives_up(clock, loaded=[])
    assert sum(clock.waits) == BUDGET


@pytest.mark.asyncio
async def test_after_budget_runs_out_proceeds_at_once_if_memory_freed(monkeypatch, clock):
    # 예산을 다 썼어도 지금 넉넉하면 바로 부른다(매번 한 번은 본다)
    _memory(monkeypatch, [LOW])
    await _summarize_gives_up(clock, loaded=[])
    _memory(monkeypatch, [OK])
    seen: list[str] = []
    assert await _summarizer(_ollama(clock, [], seen)).summarize(summary_target())
    assert seen[-1] == "/api/chat" and sum(clock.waits) == BUDGET


@pytest.mark.asyncio
async def test_new_cycle_reopens_budget(monkeypatch, clock):
    # 다음 수집 주기는 (몇 분 뒤든) 새 예산 9분을 받는다
    _memory(monkeypatch, [LOW])
    await _summarize_gives_up(clock, loaded=[])
    clock.advance(60)
    host_memory.new_cycle()
    await _summarize_gives_up(clock, loaded=[])
    assert sum(clock.waits) == 2 * BUDGET


@pytest.mark.asyncio
async def test_budget_does_not_reopen_within_cycle(monkeypatch, clock):
    # 같은 주기 안이면 첫 대기에서 한참 지나 다시 모자라도 예산을 새로 열지 않는다
    _memory(monkeypatch, [LOW] * 8 + [OK])
    assert await _summarizer(_ollama(clock, [], [])).summarize(summary_target())
    clock.advance(25 * 60)  # 한참 뒤 같은 주기의 다음 요약
    _memory(monkeypatch, [LOW])
    await _summarize_gives_up(clock, loaded=[])
    assert sum(clock.waits) == 8 * 60


@pytest.mark.asyncio
async def test_same_model_with_other_context_length_counts_as_not_loaded(monkeypatch, clock):
    # 다른 곳이 같은 7.8B 를 다른 num_ctx(4096)로 올려 둔 상태 — 뉴스(NUM_CTX)가 부르면 ollama 가 다시 올리므로 메모리를 본다
    _memory(monkeypatch, [LOW])
    await _summarize_gives_up(clock, loaded=[MODEL], context_length=4096)


@pytest.mark.asyncio
async def test_model_about_to_unload_counts_as_not_loaded(monkeypatch, clock):
    # keep_alive 가 몇 초 안 남은 모델은 /api/chat 전에 내려갈 수 있다 — 내려간 것으로 보고 메모리를 본다
    _memory(monkeypatch, [LOW])
    await _summarize_gives_up(clock, loaded=[MODEL], expires_in=timedelta(seconds=5))


@pytest.mark.asyncio
async def test_uses_model_loaded_elsewhere_while_waiting(monkeypatch, clock):
    # 기다리는 동안 다른 곳이 같은 설정으로 올려 두면 메모리가 적어도 그걸 쓴다
    _memory(monkeypatch, [LOW])
    loaded: list[str] = []

    async def sleep_then_loaded(s):
        clock.waits.append(s)
        clock.advance(s)
        loaded.append(MODEL)

    monkeypatch.setattr(host_memory.asyncio, "sleep", sleep_then_loaded)
    seen: list[str] = []
    assert await _summarizer(_ollama(clock, loaded, seen)).summarize(summary_target())
    assert clock.waits == [host_memory.WAIT_SECONDS] and seen[-1] == "/api/chat"


@pytest.mark.asyncio
async def test_ps_has_short_timeout(monkeypatch, clock):
    # ollama 가 /api/ps 에 답하지 않아도 어댑터 시간 제한(90초)이 아니라 5초에 끊어 대기 예산 밖으로 새지 않는다
    _memory(monkeypatch, [LOW, OK])
    timeouts: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": MODEL, "size": MODEL_MB * 2**20}]})
        if request.url.path == "/api/ps":
            timeouts.update(request.extensions["timeout"])
            return httpx.Response(200, json={"models": []})
        content = json.dumps({"title_ko": "제목", "summary_ko": "요약"})
        return httpx.Response(200, json={"message": {"content": content}})

    assert await _summarizer(httpx.MockTransport(handler)).summarize(summary_target())
    assert timeouts["read"] == host_memory.PS_TIMEOUT_SECONDS


@pytest.mark.asyncio
async def test_digest_classifier_checks_memory_before_reloading(monkeypatch, clock):
    # 아침 메일 분류도 모델이 내려가 있으면(요약 뒤 keep_alive 2분이 지남) 다시 올리기 전에 메모리를 본다 —
    # 발송 잠금(15분) 안에 끝나야 해서 기다리지 않고 바로 메일을 다음 주기로 미룬다
    _memory(monkeypatch, [LOW])
    seen: list[str] = []
    classifier = OllamaArticleClassifier(
        base_url="http://host.docker.internal:11434",
        model=MODEL,
        transport=_ollama(clock, [], seen),
    )
    article = ArticleDto(
        id=1,
        title="글",
        url="https://a.example/1",
        summary="",
        source_domain="a.example",
        source_name="출처",
        published_at=None,
        badge="none",
        reasons_ko=[],
    )
    with pytest.raises(ModelMemoryLowError):
        await classifier.classify(article)
    assert "/api/chat" not in seen and clock.waits == []


@pytest.mark.asyncio
async def test_enough_memory_skips_ps_call(monkeypatch, clock):
    # 메모리가 넉넉하면 /api/ps 를 부르지 않는다 — 메일 분류는 기사마다 부르므로 HTTP 가 늘거나 멈춰 잠금을 넘기지 않게
    _memory(monkeypatch, [OK])
    seen: list[str] = []
    assert await _summarizer(_ollama(clock, [], seen)).summarize(summary_target())
    assert "/api/ps" not in seen and seen[-1] == "/api/chat"


def test_host_available_mb_reads_meminfo():
    # 파드에서도 호스트 값이 나오는 /proc/meminfo 를 실제로 읽는다
    assert _REAL_HOST_AVAILABLE_MB() > 0


def _tags_ollama(seen: list[str], size_mb: int):
    """아무것도 안 올라 있고, /api/tags 에 모델 크기가 size_mb 로 나온다."""

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.path)
        if request.url.path == "/api/ps":
            return httpx.Response(200, json={"models": []})
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": MODEL, "size": size_mb * 2**20}]})
        content = json.dumps({"title_ko": "제목", "summary_ko": "요약"})
        return httpx.Response(200, json={"message": {"content": content}})

    return httpx.MockTransport(handler)


@pytest.mark.asyncio
async def test_smaller_model_needs_only_its_size(monkeypatch, clock):
    # NEWS_SUMMARY_MODEL 로 더 작은 모델을 쓰면 7.8B 기준(6GB)이 아니라 그 크기 + 여유만 본다
    small = 2000
    _memory(monkeypatch, [small + EXTRA])
    seen: list[str] = []
    assert await _summarizer(_tags_ollama(seen, small)).summarize(summary_target())
    assert clock.waits == [] and seen[-1] == "/api/chat"


@pytest.mark.asyncio
async def test_model_size_counts_when_short(monkeypatch, clock):
    # 모델 크기 + 여유보다 모자라면 기다린다
    small = 2000
    _memory(monkeypatch, [small + EXTRA - 1])
    seen: list[str] = []
    with pytest.raises(SummarizerUnavailableError):
        await _summarizer(_tags_ollama(seen, small)).summarize(summary_target())
    assert "/api/chat" not in seen and sum(clock.waits) == BUDGET


@pytest.mark.asyncio
async def test_bigger_model_needs_its_size_even_above_default(monkeypatch, clock):
    # 7.8B 보다 큰 모델이면 7.8B 에 충분한 여유가 있어도 그 크기 + 여유가 없으면 올리지 않는다
    big = 8192
    _memory(monkeypatch, [OK + 100])
    seen: list[str] = []
    with pytest.raises(SummarizerUnavailableError):
        await _summarizer(_tags_ollama(seen, big)).summarize(summary_target())
    assert "/api/chat" not in seen


@pytest.mark.asyncio
async def test_model_name_without_tag_matches_latest(monkeypatch, clock):
    # NEWS_SUMMARY_MODEL=gemma3 처럼 태그를 생략해도 ollama 의 gemma3:latest 로 크기·적재를 찾는다
    _memory(monkeypatch, [1000 + EXTRA + 100])
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.path)
        if request.url.path == "/api/tags":
            return httpx.Response(
                200, json={"models": [{"name": "gemma3:latest", "size": 1000 * 2**20}]}
            )
        if request.url.path == "/api/ps":
            return httpx.Response(200, json={"models": []})
        content = json.dumps({"title_ko": "제목", "summary_ko": "요약"})
        return httpx.Response(200, json={"message": {"content": content}})

    summarizer = OllamaKoSummarizer(
        base_url="http://host.docker.internal:11434",
        model="gemma3",
        transport=httpx.MockTransport(handler),
    )
    assert await summarizer.summarize(summary_target())
    assert clock.waits == [] and seen[-1] == "/api/chat"


def test_model_names_ollama_treats_as_same():
    same = [
        ("gemma3", "gemma3:latest"),
        ("registry.ollama.ai/library/exaone3.5:7.8b", "exaone3.5:7.8b"),
        ("library/exaone3.5:7.8b", "exaone3.5:7.8b"),
        ("exaone3.5:7.8b", "registry.ollama.ai/library/exaone3.5:7.8b"),
        ("myhost:5000/team/m", "myhost:5000/team/m:latest"),
        ("EXAONE3.5:7.8b", "exaone3.5:7.8b"),
    ]
    for want, listed in same:
        assert host_memory._same_model(want, {"name": listed}), (want, listed)
    assert not host_memory._same_model("exaone3.5:7.8b", {"name": "exaone3.5:2.4b"})


@pytest.mark.asyncio
async def test_ollama_down_during_check_is_server_outage_not_memory(monkeypatch, clock):
    # 메모리가 모자란데 /api/ps 가 연결조차 안 되면 메모리 부족이 아니라 서버 장애다 — 풀이 단계면 기존대로 풀이 없이 보낸다
    _memory(monkeypatch, [LOW])

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": MODEL, "size": MODEL_MB * 2**20}]})
        raise httpx.ConnectError("꺼짐", request=request)

    classifier = OllamaArticleClassifier(
        base_url="http://host.docker.internal:11434",
        model=MODEL,
        transport=httpx.MockTransport(handler),
    )
    article = ArticleDto(
        id=1,
        title="글",
        url="https://a.example/1",
        summary="",
        source_domain="a.example",
        source_name="출처",
        published_at=None,
        badge="none",
        reasons_ko=[],
    )
    with pytest.raises(ClassifierUnavailableError) as raised:
        await classifier.classify(article)
    assert not isinstance(raised.value, ModelMemoryLowError)


@pytest.mark.asyncio
async def test_ollama_error_status_during_check_is_server_outage(monkeypatch, clock):
    # /api/ps 가 503 으로 답해도 메모리 부족이 아니라 서버 장애다
    _memory(monkeypatch, [LOW])

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": MODEL, "size": MODEL_MB * 2**20}]})
        return httpx.Response(503)

    seen: list[str] = []
    with pytest.raises(SummarizerUnavailableError):
        await _summarizer(httpx.MockTransport(handler)).summarize(summary_target())
    assert clock.waits == [] and seen == []


@pytest.mark.asyncio
async def test_loaded_old_weights_under_same_name_count_as_not_loaded(monkeypatch, clock):
    # 같은 이름으로 새 가중치를 받았으면(digest 다름) 올라 있는 건 옛것 — ollama 가 새로 올리므로 메모리를 본다
    _memory(monkeypatch, [LOW])
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.path)
        if request.url.path == "/api/tags":
            model = {"name": MODEL, "size": MODEL_MB * 2**20, "digest": "new"}
            return httpx.Response(200, json={"models": [model]})
        if request.url.path == "/api/ps":
            expires = (clock.now + timedelta(minutes=2)).isoformat()
            m = {"name": MODEL, "digest": "old", "context_length": NUM_CTX, "expires_at": expires}
            return httpx.Response(200, json={"models": [m]})
        return httpx.Response(200, json={"message": {"content": "{}"}})

    with pytest.raises(SummarizerUnavailableError):
        await _summarizer(httpx.MockTransport(handler)).summarize(summary_target())
    assert "/api/chat" not in seen


@pytest.mark.asyncio
async def test_model_size_is_asked_every_time(monkeypatch, clock):
    # 같은 이름으로 더 큰 모델을 받아 바꿨을 수 있어 올리기 전에 매번 설치본 크기를 다시 본다
    _memory(monkeypatch, [1000 + EXTRA + 100])
    sizes = [1000, 8000]

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/tags":
            size = sizes.pop(0) if len(sizes) > 1 else sizes[0]
            return httpx.Response(200, json={"models": [{"name": MODEL, "size": size * 2**20}]})
        if request.url.path == "/api/ps":
            return httpx.Response(200, json={"models": []})
        content = json.dumps({"title_ko": "제목", "summary_ko": "요약"})
        return httpx.Response(200, json={"message": {"content": content}})

    summarizer = _summarizer(httpx.MockTransport(handler))
    assert await summarizer.summarize(summary_target())
    with pytest.raises(SummarizerUnavailableError):
        await summarizer.summarize(summary_target())


@pytest.mark.asyncio
async def test_wall_clock_moving_back_does_not_stretch_budget(monkeypatch, clock):
    # 기다리는 동안 시스템 시각이 30분 뒤로 보정돼도 대기는 9분에서 끝난다(단조 시계)
    _memory(monkeypatch, [LOW])

    async def sleep_and_clock_jumps_back(s):
        clock.waits.append(s)
        clock.advance(s)
        if len(clock.waits) == 1:
            monkeypatch.setattr(host_memory, "_now", lambda: clock.now - timedelta(minutes=30))

    monkeypatch.setattr(host_memory.asyncio, "sleep", sleep_and_clock_jumps_back)
    await _summarize_gives_up(clock, loaded=[])
    assert sum(clock.waits) == BUDGET


@pytest.mark.asyncio
async def test_any_ollama_address_is_checked(monkeypatch, clock):
    # 주소로 같은 기계를 가리지 않는다 — 별칭·다른 IP 로 가리켜도 메모리를 본다
    _memory(monkeypatch, [LOW])
    seen: list[str] = []
    other = OllamaKoSummarizer(
        base_url="http://ollama.alias.example:11434",
        model=MODEL,
        transport=_ollama(clock, [], seen),
    )
    with pytest.raises(SummarizerUnavailableError):
        await other.summarize(summary_target())
    assert "/api/chat" not in seen


@pytest.mark.asyncio
async def test_size_missing_keeps_digest_check(monkeypatch, clock):
    # 설치본 크기가 빠져도 digest 는 따로 읽어, 옛 가중치가 올라 있으면 '올라 있음'으로 보지 않는다
    _memory(monkeypatch, [0])
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.path)
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": MODEL, "digest": "new"}]})
        if request.url.path == "/api/ps":
            expires = (clock.now + timedelta(minutes=2)).isoformat()
            m = {"name": MODEL, "digest": "old", "context_length": NUM_CTX, "expires_at": expires}
            return httpx.Response(200, json={"models": [m]})
        return httpx.Response(200, json={"message": {"content": "{}"}})

    with pytest.raises(SummarizerUnavailableError):
        await _summarizer(httpx.MockTransport(handler)).summarize(summary_target())
    assert "/api/chat" not in seen


def _small_ctx_ollama(clock: Clock, seen: list[str], loaded_ctx: int, trained_ctx: int):
    """학습 상한 trained_ctx 인 모델이 loaded_ctx 로 올라 있다."""

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.path)
        if request.url.path == "/api/tags":
            model = {"name": MODEL, "size": MODEL_MB * 2**20, "digest": "d1"}
            return httpx.Response(200, json={"models": [model]})
        if request.url.path == "/api/ps":
            expires = (clock.now + timedelta(minutes=2)).isoformat()
            m = {"name": MODEL, "digest": "d1", "context_length": loaded_ctx, "expires_at": expires}
            return httpx.Response(200, json={"models": [m]})
        if request.url.path == "/api/show":
            return httpx.Response(
                200,
                json={
                    "model_info": {
                        "general.architecture": "llama",
                        "llama.context_length": trained_ctx,
                    }
                },
            )
        content = json.dumps({"title_ko": "제목", "summary_ko": "요약"})
        return httpx.Response(200, json={"message": {"content": content}})

    return httpx.MockTransport(handler)


@pytest.mark.asyncio
async def test_model_with_smaller_trained_context_is_reused(monkeypatch, clock):
    # 학습 상한이 2048 인 모델은 ollama 가 2048 로 올린다 — 메모리가 모자라도 그걸 그대로 쓴다
    monkeypatch.setattr(host_memory, "_model_info", _REAL_MODEL_INFO)
    _memory(monkeypatch, [LOW])
    seen: list[str] = []
    assert await _summarizer(_small_ctx_ollama(clock, seen, 2048, 2048)).summarize(summary_target())
    assert clock.waits == [] and seen[-1] == "/api/chat"


@pytest.mark.asyncio
async def test_smaller_context_loaded_elsewhere_is_not_reused(monkeypatch, clock):
    # 학습 상한이 4096 넘는 모델을 다른 곳이 2048 로 올렸으면 뉴스(4096)가 다시 올리므로 메모리를 본다
    monkeypatch.setattr(host_memory, "_model_info", _REAL_MODEL_INFO)
    _memory(monkeypatch, [LOW])
    seen: list[str] = []
    with pytest.raises(SummarizerUnavailableError):
        await _summarizer(_small_ctx_ollama(clock, seen, 2048, 32768)).summarize(summary_target())
    assert "/api/chat" not in seen


def test_kv_cache_from_model_shape():
    # 실측 구조로 계산 — 7.8B 8192 토큰 1,024MB, 13B(llama2: 40층·5120·KV 헤드 40)는 학습 상한 4096 토큰에 3,200MB
    assert host_memory._kv_cache_mb(SHAPE_78B) == 1024
    llama13b = {
        "general.architecture": "llama",
        "llama.block_count": 40,
        "llama.embedding_length": 5120,
        "llama.attention.head_count": 40,
        "llama.context_length": 4096,
    }
    assert host_memory._kv_cache_mb(llama13b) == 3200
    small_ctx = {**SHAPE_78B, "exaone.context_length": 2048}
    assert host_memory._kv_cache_mb(small_ctx) == 256  # 학습 상한까지만
    assert host_memory._kv_cache_mb({}) is None


@pytest.mark.asyncio
async def test_big_model_counts_kv_cache(monkeypatch, clock):
    # 파일 크기 + 고정 여유로는 통과해도 13B 의 KV 캐시(3.2GB)까지 더하면 모자라 올리지 않는다
    async def llama13b(*_a, **_k):
        return {
            "general.architecture": "llama",
            "llama.block_count": 40,
            "llama.embedding_length": 5120,
            "llama.attention.head_count": 40,
            "llama.context_length": 4096,
        }

    monkeypatch.setattr(host_memory, "_model_info", llama13b)
    size = 7000
    _memory(monkeypatch, [size + 2000])
    seen: list[str] = []
    with pytest.raises(SummarizerUnavailableError):
        await _summarizer(_tags_ollama(seen, size)).summarize(summary_target())
    assert "/api/chat" not in seen


@pytest.mark.asyncio
async def test_unknown_model_shape_does_not_load(monkeypatch, clock):
    # 구조를 모르면(/api/show 에 없음) KV 캐시를 못 재 새로 올리지 않는다
    async def nothing(*_a, **_k):
        return {}

    monkeypatch.setattr(host_memory, "_model_info", nothing)
    _memory(monkeypatch, [100_000])
    seen: list[str] = []
    with pytest.raises(SummarizerUnavailableError):
        await _summarizer(_tags_ollama(seen, 2000)).summarize(summary_target())
    assert "/api/chat" not in seen


def test_kv_cache_scales_with_parallel_slots(monkeypatch):
    # ollama 가 병렬 슬롯 4개로 돌면 KV 캐시도 4배를 미리 잡는다
    monkeypatch.setattr(host_memory, "OLLAMA_NUM_PARALLEL", 4)
    assert host_memory._kv_cache_mb(SHAPE_78B) == 4 * 1024


def test_kv_cache_with_per_layer_kv_heads():
    # 층마다 KV 헤드 수가 다르면(배열, KV 없는 층 0) 층별로 더한다 — 24층 중 6층만 KV 헤드 2개
    hybrid = {
        "general.architecture": "qwen",
        "qwen.block_count": 24,
        "qwen.embedding_length": 1024,
        "qwen.attention.head_count": 8,
        "qwen.attention.head_count_kv": [0, 0, 0, 2] * 6,
        "qwen.attention.key_length": 256,
        "qwen.context_length": 262144,
    }
    assert host_memory._kv_cache_mb(hybrid) == NUM_CTX * 12 * 256 * 2 * 2 // 2**20  # 8192 토큰 96MB


def test_kv_cache_with_different_key_and_value_sizes():
    # K 192·V 128 처럼 다르면 각각 더한다
    shape = {**SHAPE_78B, "exaone.attention.key_length": 192, "exaone.attention.value_length": 128}
    assert host_memory._kv_cache_mb(shape) == NUM_CTX * 32 * 8 * (192 + 128) * 2 // 2**20


@pytest.mark.asyncio
async def test_model_not_installed_is_not_memory_shortage(monkeypatch, clock):
    # 설치 목록에 없는 모델(삭제·오타)은 메모리 부족으로 기다리지 않고 바로 '모델 응답 없음' — /api/chat 은 안 부른다
    # (넘기면 확인 직후 다운로드가 끝난 모델을 메모리 확인 없이 올릴 수 있다)
    _memory(monkeypatch, [0])
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.path)
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": "other:latest", "size": 1}]})
        return httpx.Response(200, json={"models": []})

    with pytest.raises(SummarizerUnavailableError):
        await _summarizer(httpx.MockTransport(handler)).summarize(summary_target())
    assert clock.waits == [] and seen == ["/api/tags"]

    classifier = OllamaArticleClassifier(
        base_url="http://o", model=MODEL, transport=httpx.MockTransport(handler)
    )
    article = ArticleDto(
        id=1,
        title="글",
        url="https://a.example/1",
        summary="",
        source_domain="a.example",
        source_name="출처",
        published_at=None,
        badge="none",
        reasons_ko=[],
    )
    with pytest.raises(ClassifierUnavailableError) as raised:
        await classifier.classify(article)
    assert not isinstance(raised.value, ModelMemoryLowError)


@pytest.mark.asyncio
async def test_tags_without_model_list_is_unknown_not_absent(monkeypatch, clock):
    # /api/tags 가 목록 없이 답하면 '설치 안 됨'이 아니라 '모름' — 새로 올리지 않는다
    _memory(monkeypatch, [1])
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.path)
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={})
        if request.url.path == "/api/ps":
            return httpx.Response(200, json={"models": []})
        return httpx.Response(200, json={"message": {"content": "{}"}})

    with pytest.raises(SummarizerUnavailableError):
        await _summarizer(httpx.MockTransport(handler)).summarize(summary_target())
    assert "/api/chat" not in seen


def test_empty_per_layer_kv_heads_is_unknown():
    # /api/show 가 긴 배열을 비워 주면 KV 캐시를 0 으로 보지 않고 모름(None) — 새로 올리지 않는다
    shape = {**SHAPE_78B, "exaone.attention.head_count_kv": []}
    assert host_memory._kv_cache_mb(shape) is None


def test_reads_text_model_keys_not_other_parts():
    # gemma4 처럼 오디오 부분 층 수가 함께 있어도 텍스트 모델(general.architecture) 키만 읽는다
    mixed = {"gemma4.audio.block_count": 12, **SHAPE_78B}
    mixed = {"general.architecture": "exaone", **mixed}
    assert host_memory._kv_cache_mb(mixed) == 1024
    assert (
        host_memory._kv_cache_mb(
            {k: v for k, v in SHAPE_78B.items() if k != "general.architecture"}
        )
        is None
    )


@pytest.mark.asyncio
async def test_show_asks_verbose_only_when_per_layer_array_is_empty(monkeypatch, clock):
    # 기본 /api/show 는 층별 배열을 비워 준다 — 그때만 verbose(3MB)로 다시 묻는다
    monkeypatch.setattr(host_memory, "_model_info", _REAL_MODEL_INFO)
    hybrid = {
        "general.architecture": "qwen",
        "qwen.block_count": 24,
        "qwen.embedding_length": 1024,
        "qwen.attention.head_count": 8,
        "qwen.attention.key_length": 256,
        "qwen.context_length": 262144,
    }
    flags: list[object] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": MODEL, "size": 500 * 2**20}]})
        body = json.loads(request.content)
        flags.append(body["verbose"])
        kv = [0, 0, 0, 2] * 6 if body["verbose"] else []
        return httpx.Response(
            200, json={"model_info": {**hybrid, "qwen.attention.head_count_kv": kv}}
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        installed = await host_memory._installed(client, "http://o", MODEL)
    assert installed is not None and installed[0] == 500 + 96 + host_memory.RUNTIME_MB
    assert flags == [False, True]


@pytest.mark.asyncio
async def test_plain_show_is_enough_for_ordinary_models(monkeypatch, clock):
    # 보통 모델(정수 KV 헤드)은 verbose 없이 한 번만 묻는다
    monkeypatch.setattr(host_memory, "_model_info", _REAL_MODEL_INFO)
    flags: list[object] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": MODEL, "size": MODEL_MB * 2**20}]})
        flags.append(json.loads(request.content)["verbose"])
        return httpx.Response(200, json={"model_info": SHAPE_78B})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        installed = await host_memory._installed(client, "http://o", MODEL)
    assert installed is not None and installed[0] == OK and flags == [False]


@pytest.mark.asyncio
async def test_whole_check_has_deadline(monkeypatch, clock):
    # 응답을 조금씩 흘려 조회마다 5초 제한이 계속 갱신돼도 확인 한 번은 마감에 끊긴다 — 서버 장애로 처리
    monkeypatch.setattr(host_memory, "CHECK_DEADLINE_SECONDS", 0.05)

    async def never(*_a, **_k):
        await asyncio.Event().wait()

    monkeypatch.setattr(host_memory, "_installed", never)
    with pytest.raises(SummarizerUnavailableError):
        await _summarizer(_ollama(clock, [], [])).summarize(summary_target())
