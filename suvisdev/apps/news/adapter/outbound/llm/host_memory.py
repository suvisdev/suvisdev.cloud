"""7.8B 를 올리기 전에 호스트 여유 메모리를 본다(2026-12-07).

18:34 뉴스 요약이 ollama 에 7.8B(4.4GB)를 올리는 동안 호스트 RAM·스왑이 다 차서 노트북이 몇 분 멈추고 k3s 가
재시작됐다. MemAvailable 이 모델 크기 + KV 캐시 + 여유(ollama `/api/tags`·`/api/show` 의 설치본)보다 모자랄 때만 `/api/ps` 를 봐서, 모델이
같은 컨텍스트 길이로 이미 올라 있으면 새로 쓸 메모리가 없으니 부른다.
파드의 /proc/meminfo 는 호스트(WSL VM) 값이다(파드 메모리 상한 없음). 스왑은 저절로 비지 않아 기준에서 뺀다.
요약은 모자라면 1분 간격으로 다시 보며 기다린다. 대기는 한 수집 주기에 합쳐 최대 9분 — 스케줄러가 주기를 시작할 때
`new_cycle()` 로 예산을 새로 열고, 그 주기의 요약이 처음 기다리기 시작한 때부터 쓴다(성공·포기와 상관없이). 평소 요약
4분 + 9분이라 기본 30분 주기에서 다음 수집이 밀리지 않는다. 아침 메일 분류·풀이는 기다리지 않는다(wait=False) — 발송
잠금(15분) 안에 끝나야 해서 한 번 봐서 모자라면 바로 다음 주기로 미룬다. 못 올리면 False — 어댑터가 '모델 응답 없음'을
내서 그 주기의 남은 요약·메일은 다음 주기로 넘어간다(수집은 LLM 을 안 써서 그대로 돈다). `/api/ps`·`/api/tags`·`/api/show` 는 5초에 끊는다 —
예산이 끝난 뒤의 마지막 확인(잠든 사이 풀렸을 수 있다)까지 합쳐 9분을 넘는 건 최대 15초다(확인 한 번 전체 마감).
ollama 가 어디 있든 이 기계 메모리를 본다 — 운영은 노트북 단독(ADR-0008)이고, 주소로 같은 기계인지 가리는 목록은 별칭·다른 IP 를
빠뜨려 검사를 건너뛰었다(Codex 32차). 원격 ollama 를 다시 쓰게 되면 괜히 기다릴 뿐 메모리를 고갈시키지는 않는다.
남는 틈: 확인한 직후 다른 곳(홈 AI 채팅)이 같은 모델을 다른 설정으로 바꿔 올리면 막지 못한다 — ollama 가 잠금을 주지
않아 확인과 호출 사이가 원리상 비고, 홈 AI 채팅의 7.8B 적재 자체도 이 확인 밖이다. 이 확인은 뉴스 배치가 스스로 올리는 것만 막는다.
또 '올라 있음'은 이름·digest·컨텍스트 길이로만 본다 — ollama 는 num_batch 같은 다른 실행 옵션이 달라도 다시 올리지만 /api/ps 가
그 값을 주지 않는다. 노트북에서 같은 모델을 4096 으로 올리는 곳은 뉴스뿐이라(홈 AI 채팅은 8192) 받아들인다.
컨텍스트 길이는 4096 이거나, 학습 상한이 그보다 작아 ollama 가 줄여 올린 값(/api/show)일 때 '올라 있음'이다.
"""

from __future__ import annotations

import asyncio
import logging
import os
import time
from datetime import UTC, datetime, timedelta

import httpx

logger = logging.getLogger(__name__)

# ollama 는 병렬 슬롯마다 KV 캐시를 미리 잡는다. API 로는 알 수 없어 노트북 ollama 설정을 그대로 적는다 —
# 12-07 실측 OLLAMA_NUM_PARALLEL:1(llama-server -np 1). ollama 설정을 바꾸면 같이 바꾼다.
OLLAMA_NUM_PARALLEL = 1
RUNTIME_MB = 1100  # 모델 파일·KV 캐시 밖의 실행 여유(계산 버퍼 등) — 7.8B 는 4,549 + KV 1,024(8192 토큰) + 1,100 = 6,673MB
# 뉴스 어댑터 3개가 보내는 컨텍스트 길이 — 올라 있는 모델과 이 값이 같아야 다시 올리지 않는다. 7.8B 를 홈 AI·
# mova 이해 단계와 한 벌로 같이 쓰므로 그쪽과 같은 8192(2026-12-10, 홈 AI 근거가 4096에 안 들어감).
NUM_CTX = 8192
# 뉴스 요청이 보내는 상주 시간 — 7.8B 를 mova·홈 AI 와 같이 쓰므로 운영 상주 설정(OLLAMA_KEEP_ALIVE, 운영 -1m)을
# 그대로 따른다. 짧게(2m) 보내면 ollama 가 이미 올라 있는 공용 모델의 상주 시간까지 덮어써 2분 뒤 내린다(2026-12-10).
# 기본값도 상주(-1m) — 운영 밖(평가 스크립트 등)에서 짧은 값을 보내면 공용 7.8B 상주 시간을 덮어써 내려 버린다(2026-12-17:
# 평가 뒤 2분에 내려가 다음 운영 요청이 다시 올리며 50초·Ollama 메모리 상한 3,128회).
KEEP_ALIVE = os.getenv("OLLAMA_KEEP_ALIVE", "-1m")
WAIT_SECONDS = 60
WAIT_BUDGET = timedelta(minutes=9)
PS_TIMEOUT_SECONDS = 5.0
# 한 번의 확인(/api/tags·/api/show·/api/ps) 전체 마감 — 조회마다 5초 제한은 응답 조각 사이에만 걸려 조금씩 흘려보내면 늘어난다
CHECK_DEADLINE_SECONDS = 15.0
# 곧 내려갈 모델은 내려간 것으로 본다 — 확인과 /api/chat 사이에 keep_alive(2분)가 끝나면 확인 없이 다시 올리게 된다
EXPIRY_MARGIN = timedelta(seconds=30)
_budget_deadline: float | None = (
    None  # 이번 주기에 처음 기다리기 시작한 때 + 9분(단조 시계 — 시스템 시각 보정에 안 늘어남)
)


class ModelNotInstalledError(httpx.HTTPError):
    """ollama 정상 목록에 모델이 없다(삭제·오타) — 어댑터가 httpx 오류처럼 '모델 응답 없음'으로 처리한다(메모리 부족 아님).
    /api/chat 으로 넘기면 확인 직후 다운로드가 끝난 모델을 메모리 확인 없이 올릴 수 있어 여기서 멈춘다."""


def _monotonic() -> float:
    return time.monotonic()


def _now() -> datetime:
    return datetime.now(UTC)


def new_cycle() -> None:
    """수집 주기마다 스케줄러가 부른다(news_provider.start_llm_cycle) — 대기 예산을 새로 연다."""
    global _budget_deadline
    _budget_deadline = None


def _canonical(name: object) -> str:
    """ollama 가 같은 모델로 보는 이름을 하나로 — 대소문자 무시, 기본 레지스트리·library 생략, 태그 생략은 :latest."""
    n = str(name).lower().removeprefix("registry.ollama.ai/").removeprefix("library/")
    return n if ":" in n.rsplit("/", 1)[-1] else f"{n}:latest"


def _same_model(model: str, m: dict[str, object]) -> bool:
    want = _canonical(model)
    return any(_canonical(m.get(k)) == want for k in ("name", "model") if m.get(k))


def host_available_mb() -> int:
    with open("/proc/meminfo") as f:
        kb = next(int(line.split()[1]) for line in f if line.startswith("MemAvailable:"))
    return kb // 1024


async def _loaded(client: httpx.AsyncClient, base_url: str, model: str, digest: str | None) -> bool:
    """같은 모델이 같은 컨텍스트 길이로, 30초 넘게 더 올라 있나. 길이가 다르면 ollama 가 다시 올린다(홈 AI 채팅은 7.8B 를 8192 로 올림).
    digest(설치본, /api/tags)까지 같아야 한다 — 같은 이름으로 새 가중치를 받았으면 올라 있는 건 옛것이라 다시 올린다. 모르면 False."""
    try:
        res = await client.get(f"{base_url}/api/ps", timeout=PS_TIMEOUT_SECONDS)
        res.raise_for_status()  # 오류 응답(502·503)도 서버 장애 — 메모리 부족으로 보지 않는다
        models = res.json().get("models", [])
    except (ValueError, AttributeError):
        return False  # 답이 이상하면 안 올라 있다고 본다. 연결 실패·시간 초과(httpx.HTTPError)는 그대로 올려 서버 장애로 처리
    soon = _now() + EXPIRY_MARGIN
    for m in models:
        if not (
            _same_model(model, m)
            and digest is not None
            and m.get("digest") == digest
            and _expires_after(m.get("expires_at"), soon)
        ):
            continue
        ctx = m.get("context_length")
        # 4096 이 아니어도 모델 학습 상한이 그보다 작아 ollama 가 줄여 올린 것이면 같은 설정이다
        if ctx == NUM_CTX or (
            isinstance(ctx, int)
            and ctx < NUM_CTX
            and ctx == await _trained_context(client, base_url, model)
        ):
            return True
    return False


async def _model_info(
    client: httpx.AsyncClient, base_url: str, model: str, verbose: bool = False
) -> dict[str, object]:
    """ollama /api/show 의 model_info(구조·학습 상한). 답이 이상하면 빈 dict.
    기본 응답은 긴 층별 배열(KV 헤드 수 등)을 비워 준다 — verbose 는 그걸 채우지만 토크나이저까지 실어 3MB 라 필요할 때만."""
    try:
        res = await client.post(
            f"{base_url}/api/show",
            json={"model": model, "verbose": verbose},
            timeout=PS_TIMEOUT_SECONDS,
        )
        res.raise_for_status()
        info = res.json().get("model_info", {})
    except (ValueError, AttributeError):
        return {}
    return info if isinstance(info, dict) else {}


def _info(info: dict[str, object], suffix: str) -> object:
    """model_info 는 텍스트 모델 구조 이름이 앞에 붙는다(general.architecture=exaone → exaone.block_count).
    다른 부분(gemma4.audio.block_count 등)과 섞이지 않게 정확한 키로만 읽는다."""
    return info.get(f"{info.get('general.architecture')}{suffix}")


def _info_int(info: dict[str, object], suffix: str) -> int | None:
    value = _info(info, suffix)
    return value if isinstance(value, int) and value > 0 else None


async def _trained_context(client: httpx.AsyncClient, base_url: str, model: str) -> int | None:
    return _info_int(await _model_info(client, base_url, model), ".context_length")


def _kv_cache_mb(info: dict[str, object]) -> int | None:
    """뉴스 설정(NUM_CTX, 학습 상한이 작으면 그만큼)의 KV 캐시 — 병렬 슬롯 × 층 × 토큰 × KV 헤드 × 헤드 크기 × (K·V) × f16 2바이트.
    모델이 커지면 KV 캐시도 커져 파일 크기만으로는 모자란다(13B 면 4096 토큰에 약 3GB). 구조를 모르면 None.
    한계(받아들임): 순환 상태 층·슬라이딩 윈도우처럼 일부 층만 KV 를 쓰는 구조를 정수 메타데이터로 주는 모델은 크게 잡는다 —
    괜히 기다리는 쪽 오차라 메모리를 고갈시키지 않는다. 운영 모델(exaone 표준 구조)은 실측과 맞다(7.8B 4096 토큰 512MB, 8192 토큰 1,024MB)."""
    layers, embd = _info_int(info, ".block_count"), _info_int(info, ".embedding_length")
    heads, kv_heads = (
        _info_int(info, ".attention.head_count"),
        _info_int(info, ".attention.head_count_kv"),
    )
    if not (layers and embd and heads):
        return None
    key_dim = _info_int(info, ".attention.key_length") or embd // heads
    value_dim = (
        _info_int(info, ".attention.value_length") or key_dim
    )  # K·V 헤드 크기가 다른 모델도 있다
    ctx = min(NUM_CTX, _info_int(info, ".context_length") or NUM_CTX)
    # 층마다 KV 헤드 수가 다른 모델은 배열로 준다(KV 없는 층은 0) — 층별로 더한다
    per_layer = _info(info, ".attention.head_count_kv")
    if isinstance(per_layer, list):
        # 긴 배열은 /api/show 가 비워서 줄 수 있다(verbose 아닐 때) — 비면 모름
        kv_total = sum(v for v in per_layer if isinstance(v, int) and v > 0)
        if not kv_total:
            return None
    else:
        kv_total = layers * (kv_heads or heads)
    return OLLAMA_NUM_PARALLEL * ctx * kv_total * (key_dim + value_dim) * 2 // 2**20


async def _installed(
    client: httpx.AsyncClient, base_url: str, model: str
) -> tuple[int | None, str | None] | None:
    """설치본의 (올리는 데 필요한 여유 MB, digest) — 모델 파일 크기(/api/tags) + 뉴스 설정의 KV 캐시(/api/show 구조) + 실행
    여유(NEWS_SUMMARY_MODEL 로 어떤 모델을 써도 맞게). 매번 묻는다 — 같은 이름으로 더 큰 모델을 받아 바꿨을 수 있다(로컬 호출이라 빠르고, 아침 메일은 기사마다
    발송 잠금을 연장해 호출이 늘어도 잠금이 만료되지 않는다). 목록에 없으면 ModelNotInstalledError, 답이 이상하면 None. 크기·구조·digest 를 모르는 칸은 None —
    필요한 양을 모르면 새로 올리지 않고, digest 를 모르면 '올라 있음'도 인정하지 않는다(옛 가중치일 수 있어서)."""
    try:
        res = await client.get(f"{base_url}/api/tags", timeout=PS_TIMEOUT_SECONDS)
        res.raise_for_status()  # 오류 응답(502·503)도 서버 장애 — 메모리 부족으로 보지 않는다
        listed = res.json()["models"]
        if not isinstance(listed, list):
            return None
        found = [(m.get("size"), m.get("digest") or None) for m in listed if _same_model(model, m)]
    except (ValueError, AttributeError, TypeError, KeyError):
        return None  # 연결 실패·시간 초과는 그대로 올린다 — 어댑터가 메모리 부족이 아닌 서버 장애로 처리
    if not found:
        raise ModelNotInstalledError(f"ollama 에 {model} 이 설치돼 있지 않다")
    size, digest = found[0]
    info = await _model_info(client, base_url, model)
    kv = _kv_cache_mb(info)
    if (
        kv is None and _info(info, ".attention.head_count_kv") == []
    ):  # 층별 배열이 비어 옴 — 채워서 다시
        kv = _kv_cache_mb(await _model_info(client, base_url, model, verbose=True))
    if not (isinstance(size, int) and size > 0 and kv is not None):
        return None, digest
    return size // 2**20 + kv + RUNTIME_MB, digest


def _expires_after(expires_at: object, moment: datetime) -> bool:
    try:
        return datetime.fromisoformat(str(expires_at)) > moment
    except ValueError:
        return False


async def _check(
    client: httpx.AsyncClient, base_url: str, model: str
) -> tuple[bool, int, int | None]:
    """한 번의 확인 — (올려도 되나, 여유 MB, 필요 MB)."""
    installed = await _installed(client, base_url, model)
    needed, digest = installed if installed else (None, None)
    available = host_available_mb()  # 크기를 물은 뒤에 읽는다 — 묻는 동안 줄었을 수 있다
    if needed is not None and available >= needed:
        return True, available, needed
    # 모자라도 같은 설정으로 이미 올라 있으면(기다리는 동안 다른 곳이 올린 것 포함) 새로 쓸 메모리가 없다
    return await _loaded(client, base_url, model, digest), available, needed


async def room_for_model(
    client: httpx.AsyncClient, base_url: str, model: str, *, wait: bool = True
) -> bool:
    """올려도 되면 True. wait=False 면 기다리지 않고 한 번만 본다(아침 메일)."""
    global _budget_deadline
    while True:
        try:
            async with asyncio.timeout(CHECK_DEADLINE_SECONDS):
                ok, available, needed = await _check(client, base_url, model)
        except (
            TimeoutError
        ) as e:  # httpx 오류로 바꿔 어댑터가 서버 장애('모델 응답 없음')로 처리하게
            raise httpx.ReadTimeout(f"ollama 확인이 {CHECK_DEADLINE_SECONDS:.0f}초를 넘음") from e
        if ok:
            return True
        if not wait:
            return False
        now = _monotonic()
        if _budget_deadline is None:
            _budget_deadline = now + WAIT_BUDGET.total_seconds()  # 이번 주기에 처음 기다린다
        left = _budget_deadline - now
        if left <= 0:
            logger.warning(
                "[news] 호스트 여유 메모리 %dMB < 필요 %sMB(None 은 크기 모름) — 대기 예산을 다 써 %s 적재를 다음 주기로 미룸",
                available,
                needed,
                model,
            )
            return False
        logger.warning(
            "[news] 호스트 여유 메모리 %dMB < 필요 %sMB(None 은 크기 모름) — %s 적재 대기 (예산 %d초 남음)",
            available,
            needed,
            model,
            left,
        )
        await asyncio.sleep(min(WAIT_SECONDS, left))
