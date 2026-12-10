"""ChatUnderstandingPort 구현 — EXAONE(Ollama, core.lol OllamaClient)로 슬롯 추출.

2026-09-27 실측(노트북 RTX 4060, 발화 6건):
  exaone3.5:2.4b  평균 0.87s — 제목을 못 뽑고 스키마 문자열("시각/날짜 표현")을 그대로 뱉음 → 불가
  exaone3.5:7.8b  평균 0.85s(예열 후, 첫 호출 7s) — 파과·인턴·"군자" 이어받기·옵세션 evaluate 정확
모델은 MOVA_ORCHESTRATOR_MODEL로 바꾼다. 출력은 JSON 모드로 받고, 값은 아래 _clean이 정제한다 —
LLM은 "없음"·"null"·스키마 문구·발화에 없는 체인명을 섞어 내므로 그대로 믿지 않는다.
"""

from __future__ import annotations

import asyncio
import logging
import os
import re
from typing import Any

from core.lol.ollama_client import (
    OllamaClient,
    OllamaClientError,
    _parse_json_object,
)
from mova.app.dtos.chat_understanding_dto import INTENTS, ChatUnderstanding
from mova.app.ports.output.chat_understanding_port import (
    ChatUnderstandingError,
    ChatUnderstandingPort,
)
from mova.domain.services.term_glossary import GlossaryTerm, find_terms, render_terms

logger = logging.getLogger(__name__)

_DEFAULT_MODEL = "exaone3.5:7.8b"
_HISTORY_TURNS = 4
_HISTORY_CHARS = 160

SYSTEM_PROMPT = """너는 영화 챗봇 mova의 '이해 담당'이다. 사용자 발화와 최근 대화를 읽고 아래 JSON 한 개만 출력한다. 설명·인사 금지.
{"intent":"recommend|evaluate|booking|general","title":작품명 또는 null,"region":지역명 또는 null,"time":시각·날짜 표현 또는 null,"chain":"CGV"|"롯데시네마"|"메가박스"|null,"followup":true|false}

intent 기준:
- booking: 예매·예약·상영관·영화관·극장·시간표·회차·"몇 시"·"어디서 볼 수 있"·체인명이 있거나, 특정 작품을 극장에서 보려는 뜻.
- evaluate: 특정 작품 하나가 어떤지·무엇인지 묻는 것("어때", "볼만해", "평점", "리뷰", "줄거리", "무슨 영화야", "제일 최신 ○○가 뭐야"). 답이 작품 하나로 정해지는 질문이면 title에 그 작품을 넣는다.
- recommend: 볼 영화를 여러 편 골라 달라는 것("추천", "뭐 볼까", 장르·분위기·배우로 찾기, "최신 영화 뭐 있어"처럼 작품이 특정되지 않은 목록 질문).
- general: 영화와 무관한 인사·잡담·일반 질문.

값 규칙:
- title은 발화(또는 이어받는 직전 대화)에 실제로 나온 작품명만, 조사 없이 그대로. 없으면 null. 지어내지 않는다.
- region은 지역·역·동 이름만("군자", "강남역"). 없으면 null.
- chain은 발화에 그 체인명이 직접 나올 때만.
- followup: 직전 대화에 이어지는 짧은 답(지역만 말함, "그거", "26년꺼")이면 true이고 title은 직전 대화의 작품.

예시:
발화 "파과 예매할 수 있게 시간봐줘 그럼" → {"intent":"booking","title":"파과","region":null,"time":null,"chain":null,"followup":false}
발화 "군자에서 인턴 오늘 몇 시에 볼 수 있어?" → {"intent":"booking","title":"인턴","region":"군자","time":"오늘","chain":null,"followup":false}
직전 도우미 "『인턴』 어느 지역에서 보실 계획인가요?" · 발화 "군자" → {"intent":"booking","title":"인턴","region":"군자","time":null,"chain":null,"followup":true}
발화 "옵세션 어때?" → {"intent":"evaluate","title":"옵세션","region":null,"time":null,"chain":null,"followup":false}
직전 도우미 "[추천 카드] 1.『쥬라기 공원』(1993) 2.『쥬라기 월드: 새로운 시작』(2025)" · 발화 "제일 최신 쥬라기가 뭐야" → {"intent":"evaluate","title":"쥬라기 월드: 새로운 시작","region":null,"time":null,"chain":null,"followup":true}
발화 "요즘 볼만한 코미디 추천해줘" → {"intent":"recommend","title":null,"region":null,"time":null,"chain":null,"followup":false}
발화 "안녕" → {"intent":"general","title":null,"region":null,"time":null,"chain":null,"followup":false}"""

# 사전 낱말이 든 발화를 표준어 검색어로 푸는 호출(ADR-0047). 이해 프롬프트(SYSTEM_PROMPT)에 얹지 않고 따로 묻는다 —
# 12-10 실측: 6칸 JSON 에 "search" 칸을 얹으면 유행어를 그대로 두거나("고구마 전개 없는" 그대로) 원뜻 문장에
# 유행어 뜻을 붙이고("고구마 캐는 → 답답하고 속 터지는 농촌") 의도 분류까지 흔들렸다. 따로 물으면 유행어 뜻 17/19·원뜻 11/11.
# 원뜻 처리 문장과 예시는 "사이다 마시는 장면 → 통쾌한 장면" 같은 과적용을 줄였다(원뜻 9/11 → 11/11). 예시 낱말("빵")은 평가 문항에 없는 것.
REWRITE_SYSTEM = (
    "너는 영화 추천 서비스의 검색어 작성기다. 사용자의 말을 줄임말·신조어 없이 표준어로 풀어 "
    "영화 검색에 쓸 한 문장으로 다시 써라. 다른 설명은 쓰지 마라."
)
REWRITE_PROMPT = """[참고 사전] 아래 낱말은 유행어 뜻으로 쓰였을 수도, 원래 뜻으로 쓰였을 수도 있다. 문맥에 맞는 뜻만 적용하라.
낱말이 실제 물건·음식·행동·작품 제목을 가리키면 원뜻이다. 그때는 그 낱말을 그대로 두고 유행어 뜻을 덧붙이지 마라.
예) '빵 터지는 영화' → 크게 웃기는 영화(유행어) / '빵 굽는 장면 나오는 영화' → 빵 굽는 장면이 나오는 영화(원뜻)
{terms}

사용자: {message}"""
_SEARCH_CHARS = 120

_NULLISH = frozenset({"", "null", "none", "없음", "없다", "미정", "n/a", "-"})
_SCHEMA_ECHO = re.compile(r"작품명|지역명|시각|날짜 표현|또는|\|")
_CHAINS = ("CGV", "롯데시네마", "메가박스")


def _clean_str(
    value: Any, message: str, *, must_appear_in: tuple[str, ...] | None = None
) -> str | None:
    if not isinstance(value, str):
        return None
    v = value.strip().strip("'\"『』")
    if v.lower() in _NULLISH or _SCHEMA_ECHO.search(v):
        return None
    if must_appear_in is not None and not any(c in message for c in must_appear_in):
        return None
    return v or None


def clean_search(raw: str) -> str | None:
    """검색어 작성 출력 → 한 줄. 모델이 덧붙인 둘째 줄(되묻기·설명)은 버린다."""
    first = next((ln.strip() for ln in raw.splitlines() if ln.strip()), "")
    v = first.strip("\"'“”")[:_SEARCH_CHARS]
    return v or None


def parse_understanding(data: dict[str, Any] | str, message: str) -> ChatUnderstanding:
    """LLM 출력(dict 또는 JSON 문자열) → ChatUnderstanding. 형식이 아니면 ChatUnderstandingError."""
    if isinstance(data, str):
        parsed = _parse_json_object(data)
        if parsed is None:
            raise ChatUnderstandingError(f"JSON 아님: {data[:120]}")
        data = parsed
    intent = str(data.get("intent") or "").strip().lower()
    if intent not in INTENTS:
        raise ChatUnderstandingError(f"알 수 없는 intent: {intent!r}")
    chain = _clean_str(data.get("chain"), message, must_appear_in=_CHAINS)
    if chain is not None and chain not in _CHAINS:
        chain = next((c for c in _CHAINS if c in message), None)
    return ChatUnderstanding(
        intent=intent,
        title=_clean_str(data.get("title"), message),
        region=_clean_str(data.get("region"), message),
        time=_clean_str(data.get("time"), message),
        chain=chain,
        followup=bool(data.get("followup")) if isinstance(data.get("followup"), bool) else False,
    )


def _render_history(history: list[dict[str, str]]) -> str:
    lines = []
    for m in history[-_HISTORY_TURNS:]:
        content = (m.get("content") or "").strip()
        if not content:
            continue
        who = "사용자" if m.get("role") == "user" else "도우미"
        lines.append(f"{who}: {content[:_HISTORY_CHARS]}")
    return "\n".join(lines)


# warm() 도 같은 값을 써야 ollama 가 다시 올리지 않는다. 7.8B 를 홈 AI(ontology ExaoneLlmAdapter)·뉴스
# (host_memory.NUM_CTX)와 한 벌로 같이 쓰므로 셋 다 8192 — 다르면 부를 때마다 다시 올린다(2026-12-10).
_NUM_CTX = 8192


class ExaoneChatUnderstandingAdapter(ChatUnderstandingPort):
    def __init__(self, client: OllamaClient | None = None) -> None:
        self._client = client or OllamaClient(
            model=os.getenv("MOVA_ORCHESTRATOR_MODEL", _DEFAULT_MODEL),
            timeout=float(os.getenv("MOVA_ORCHESTRATOR_TIMEOUT_S", "20")),
        )
        self._used = False

    async def understand(self, message: str, history: list[dict[str, str]]) -> ChatUnderstanding:
        rendered = _render_history(history)
        prompt = (f"[최근 대화]\n{rendered}\n\n" if rendered else "") + f"[발화]\n{message}"
        try:
            # 동기 httpx 클라이언트 — 이벤트 루프를 막지 않게 스레드로 넘긴다.
            data = await asyncio.to_thread(
                self._client.understand_json, prompt, system=SYSTEM_PROMPT, num_ctx=_NUM_CTX
            )
        except OllamaClientError as e:
            raise ChatUnderstandingError(e.detail) from e
        self._used = True  # 성공한 호출만 — 시간 초과로 끝난 모델은 되살리지 않는다(Codex 7차)
        return parse_understanding(data, message)

    async def rewrite_search(
        self, message: str, approved: tuple[GlossaryTerm, ...] = ()
    ) -> str | None:
        terms = find_terms(message, approved=approved)
        if not terms:
            return None
        prompt = REWRITE_PROMPT.format(terms=render_terms(terms), message=message)
        try:
            raw = await asyncio.to_thread(
                self._client.generate,
                prompt,
                system=REWRITE_SYSTEM,
                temperature=0.0,
                num_ctx=_NUM_CTX,
            )
        except OllamaClientError as e:
            # 검색어를 못 풀어도 추천은 발화 그대로 검색해 계속한다
            logger.warning("[Understanding] 사전 검색어 실패 → 발화 그대로 | %s", e.detail)
            return None
        return clean_search(raw)

    async def warm(self) -> None:
        """이 모델을 GPU 에 미리 올린다 — 다른 GPU 작업(뉴스 요약 7.8B)이 밀어낸 뒤 첫 채팅이 적재 4초를
        떠안지 않게(2026-12-04 실측: 전체 4.65초 중 계산 0.75초). 이 프로세스에서 채팅이 한 번이라도 쓴
        모델만 되살린다 — 채팅이 없는데 설정 기본값(7.8B)을 올려 GPU 를 잡지 않게(Codex 5차)."""
        if not self._used:
            return
        await asyncio.to_thread(self._client.preload, num_ctx=_NUM_CTX)
