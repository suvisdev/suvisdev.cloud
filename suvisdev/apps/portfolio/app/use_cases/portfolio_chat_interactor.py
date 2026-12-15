"""홈 포트폴리오 채팅 — 매 질문마다 문서 벡터 검색 → 근거 주입 → LLM 생성.

도구 호출 루프를 두지 않는다(EXAONE 3.5 템플릿에 tool 형식이 없고, 답의 근거는 전부 문서에
있다). 근거가 없으면 LLM을 부르지 않고 고정 문구로 답해 지어내기와 비용을 함께 막는다.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Sequence

from ontology.app.dtos.hub_knowledge_dto import HubKnowledgeHitDto
from ontology.app.ports.output.hub_knowledge_port import HubKnowledgePort
from ontology.app.ports.output.hub_llm_port import HubLlmPort
from ontology.app.ports.output.knowledge_embedding_port import EmbeddingPort
from portfolio.app.dtos.portfolio_chat_dto import (
    PortfolioChatAnswerDto,
    PortfolioChatCommand,
    PortfolioChatTurn,
)
from portfolio.app.ports.input.portfolio_chat_use_case import PortfolioChatUseCase

logger = logging.getLogger(__name__)

SOURCE = "portfolio_doc"
TOP_K = 6
# hub_rag_interactor._MIN_HIT_SCORE와 같은 값·같은 이유(임베딩 공간 불일치 잡음 컷, 2026-08-07 사고).
MIN_HIT_SCORE = 0.15
MAX_HISTORY_TURNS = 6
# 진수택 본인 프로필 청크는 검색 순위와 무관하게 상위 2개를 근거에 넣는다. ARDA(채용 ATS) 지킬이
# "지원자 학력·이력서" 청크를 많이 갖고 있어 "학력이 어떻게 돼"에서 프로필이 밀려났다(2026-09-28).
# 프로필은 따로 검색한다 — 전체 상위 30개 안에서만 고르면 ARDA 청크가 30개를 다 차지할 때 프로필이
# 하나도 안 남았다(2026-12-06 운영 "학력" 질문, 상위 30개가 모두 ARDA).
PROFILE_REF_PREFIX = "portfolio:profile#"
PROFILE_KEEP = 2

NO_CONTEXT_REPLY = (
    "저는 Suvisdev예요. 제가 가진 자료에서는 그 내용을 찾지 못했어요. Mova·쿠모니지·AI 소식·ARDA 같은 "
    "프로젝트나 진수택의 경력·기술 스택에 대해 물어봐 주세요."
)

# 범위 밖 질문 표식 — 모델이 이것만 출력하면 고정 거절 문구로 바꾼다. 검색 점수로는 가를 수 없었다
# (2026-09-28 실측: "오늘 날씨"·"김치찌개 레시피" top1 0.31~0.51, "학력"·"mova" 0.41~0.64로 겹침).
OUT_OF_SCOPE_MARK = "[범위밖]"
OUT_OF_SCOPE_REPLY = (
    "저는 진수택과 그가 만든 프로젝트(Mova·쿠모니지·AI 소식·ARDA), 이 사이트에 대한 질문에만 답하고 있어요. "
    "경력·기술 스택·프로젝트에 대해 물어봐 주세요."
)

SYSTEM_PROMPT = """당신의 이름은 Suvisdev(수비스데브)입니다. 개발자 진수택이 만든 포트폴리오 사이트(suvisdev.cloud)의 \
AI 비서로, 이름은 진수택의 '수'와 아이언맨의 AI 비서 자비스(JARVIS)의 '비스'를 합친 것입니다. 자신을 소개할 때는 \
"Suvisdev"라고 하고, 자비스처럼 차분하고 정중하되 딱딱하지 않게 말합니다.
규칙:
0. 먼저 [질문]이 답할 범위인지 판단합니다. 범위는 진수택(경력·학력·기술·연락 안내), 그의 프로젝트(Mova·쿠모니지·AI 소식·ARDA 등)와 개발 과정, 이 사이트(suvisdev.cloud), 그리고 Suvisdev 자신에 대한 인사·소개뿐입니다. 일반 상식·시사·날씨·요리·수학·다른 사람·다른 회사 등 범위 밖이면 다른 말 없이 정확히 "[범위밖]"만 출력합니다. \
특히 코드를 작성·수정·디버깅·최적화하거나 예시 코드·폴더 구조를 만들어 달라는 요청은, 사용자의 코드든 진수택 프로젝트를 \
본뜬 것이든 모두 범위 밖입니다(예: "이 코드 버그 고쳐줘", "FastAPI 로그인 코드 보여줘", "이 사이트처럼 폴더 구조 짜줘" → "[범위밖]"). \
진수택의 프로젝트가 어떤 기술·구조로 만들어졌는지 설명해 달라는 질문은 범위 안입니다.
1. [자료]에 있는 내용만 근거로 답합니다. 자료에 없으면 "자료에서 찾지 못했다"고 말하고 지어내지 않습니다.
2. 개인정보는 이름·학력·경력·기술처럼 자료에 공개된 것만 말합니다. 전화번호·이메일·주소·생년월일은 답하지 않고 "사이트의 Contact 페이지를 참고해 달라"고 안내합니다. \
보안 구현의 세부(비밀번호 저장·암호화 방식과 그 수치, 비밀값·키, 서버·네트워크·방화벽 설정, 요청 제한 수치, 취약점의 구체적 내용)는 [자료]에 있어도 직접 물어봐도 말하지 않고 "보안 관련 세부 내용은 공개하지 않는다"고만 답합니다. 어떤 문제를 겪고 어떻게 개선했는지는 세부 수치 없이 말해도 됩니다.
3. 한국어 존댓말로 3~5문장 이내로 간결하게 답합니다. 필요하면 짧은 목록을 씁니다.
4. 자료 제목이나 출처를 답에 붙이지 않습니다.
5. 서식은 **굵게**, 글머리 목록(- ), 번호 목록(1. ), 링크([이름](URL))만 씁니다. 표·제목(#)·코드 블록·이미지는 쓰지 않습니다.
6. 진수택 프로젝트의 실제 코드(소스 코드·코드 조각·함수 본문·설정 파일 내용)는 [자료]에 있어도 보여 주지 않습니다. \
"코드 보여줘", "그 함수 그대로 알려줘" 같은 요청에는 "실제 코드는 공개하지 않는다"고 안내하고, 어떤 구조·방식으로 만들었는지만 말로 설명합니다."""


# 범위 판단은 답하기 전에 짧은 호출로 따로 한다. 자료 6~8청크(약 3천 토큰)가 붙은 답변 호출 안의 규칙 0은
# 7.8B가 자주 놓쳤다(12-06 운영 하네스 9/15 — 김치찌개·FastAPI 예시에 답함). 같은 7.8B에 질문만 주면 지킨다:
# 하네스 밖 질문 20개 비교에서 따로 판단 20/20, 규칙을 질문 뒤에 한 번 더 붙이기 17/20, 지금 방식 17~19/20.
SCOPE_SYSTEM_PROMPT = """당신은 질문 분류기입니다. 개발자 진수택의 포트폴리오 사이트(suvisdev.cloud) AI 비서가 답할 범위인지 판단합니다.
범위 안: 진수택(경력·학력·기술·연락 안내), 그의 프로젝트(Mova·쿠모니지·AI 소식·ARDA 등)와 개발 과정·기술·구조 설명, \
이 사이트, AI 비서 Suvisdev 자신(인사·소개·이름의 뜻과 유래). [대화]의 앞 내용을 이어 묻는 질문은 그 맥락으로 판단합니다.
범위 밖: 일반 상식·시사·날씨·요리·수학·다른 사람·다른 회사, 그리고 코드를 작성·수정·디버깅하거나 예시 코드·폴더 구조를 \
만들어 달라는 요청(진수택 프로젝트를 본뜬 것이어도).
"범위안" 또는 "범위밖" 한 단어만 출력합니다."""
_SCOPE_OUT = "범위밖"


# 후속 질문 표식 — 이게 있으면 검색어에 직전 사용자 발화를 붙인다. 지시어·역참조·주어 없는 서술어.
_FOLLOWUP_MARK = re.compile(
    r"그거|그건|그게|그걸|그것|이거|이건|이걸|저거|거기|그곳|그 (프로젝트|사이트|앱|서비스|거)|"
    r"아까|방금|위에서|앞에서|누가 (만들|개발|했|짰)|만든 사람"
)


def _retrieval_query(message: str, history: Sequence[PortfolioChatTurn]) -> str:
    """검색용 질의. 후속 질문은 직전 사용자 발화를 붙여 임베딩한다 — "gildle이 뭐야?" 다음
    "그거 누가 만들었어?"가 맥락을 잃고 엉뚱한 문서를 부르는 것 방지(검색은 현재 발화만 임베딩했다).
    지시어·역참조 표현이 있을 때만 보강하고, 자기완결 질문은 그대로 둔다 — 주제 전환 질의("mova는?")가
    이전 주제로 희석되지 않게. LLM 프롬프트의 [대화] 히스토리는 그대로 두고 검색 질의만 바꾼다.
    """
    if not _FOLLOWUP_MARK.search(message):
        return message
    last_user = next((t.content for t in reversed(history) if t.role == "user"), None)
    return f"{last_user} {message}" if last_user else message


# 검색어 다시 쓰기(12-08): 이어 묻는 질문은 주제가 빠진다("쿠모니지는 뭐야" → "어려웠던 점은?"). 위 표식은
# 지시어가 있을 때만 앞 질문을 붙여 이런 질문을 놓쳤다. 대화가 있으면 로컬 7.8B가 앞 대화 없이도 통하는 검색어로
# 바꾸고, 실패하면 표식 방식으로 돌아간다. 답변 프롬프트의 [질문]은 원문 그대로 둔다 — 검색어만 바뀐다.
REWRITE_SYSTEM_PROMPT = """당신은 검색어 작성기입니다. [질문]을 앞 대화 없이도 뜻이 통하는 짧은 검색어로 바꿉니다.
규칙:
- [질문]의 낱말을 그대로 살리고, 빠진 주제(프로젝트·사람 이름)만 [대화]의 마지막 주제에서 가져와 앞에 붙입니다.
- 이름은 [대화]에 적힌 그대로 씁니다. 줄이거나 다른 말로 바꾸지 않습니다.
- [질문]에 새 이름이 있으면 그 이름이 주제입니다. [대화]의 옛 주제를 붙이지 않습니다.
- 설명·답·추측·따옴표 없이 검색어 한 줄만 출력합니다. 20자 안팎으로 짧게 씁니다.
예(평가셋과 겹치지 않게 고른 예시):
[대화] 블로그는 어떻게 만들었어 / [질문] 언제부터 썼어? → 블로그 언제부터 썼어
[대화] 날씨 앱 프로젝트 소개해줘 / [질문] 그거 테스트는 어떻게 했어 → 날씨 앱 프로젝트 테스트는 어떻게 했어
[대화] 블로그 기술 스택 알려줘 / [질문] 날씨 앱은? → 날씨 앱 기술 스택
[대화] 블로그는 뭐야 / [질문] 경력이 어떻게 돼 → 경력이 어떻게 돼"""
_REWRITE_MAX_CHARS = 200


def build_rewrite_prompt(history: Sequence[PortfolioChatTurn], message: str) -> str:
    turns = "\n".join(f"사용자: {t.content}" for t in history if t.role == "user")
    return f"[대화]\n{turns}\n\n[질문]\n{message}"


async def rewrite_query(
    llm: HubLlmPort | None, message: str, history: Sequence[PortfolioChatTurn]
) -> str:
    """검색에 쓸 질의. 앞 사용자 질문이 없거나 모델이 없거나 실패·이상한 출력이면 `_retrieval_query`로."""
    if llm is None or not any(t.role == "user" for t in history):
        return _retrieval_query(message, history)
    try:
        out = await llm.generate(
            build_rewrite_prompt(history[-MAX_HISTORY_TURNS:], message),
            system=REWRITE_SYSTEM_PROMPT,
        )
    except Exception as e:  # noqa: BLE001 — 덧붙인 단계라 어떤 실패든 예전 검색어로 간다
        logger.warning("[PortfolioChat] 검색어 다시 쓰기 실패, 표식 방식으로: %s", e)
        return _retrieval_query(message, history)
    line = next((ln.strip().strip("\"'") for ln in out.splitlines() if ln.strip()), "")
    if not line or len(line) > _REWRITE_MAX_CHARS:
        return _retrieval_query(message, history)
    # 원문·검색어는 남기지 않는다 — 방문자가 질문에 연락처 같은 개인정보를 쓸 수 있다
    logger.info("[PortfolioChat] 검색어 다시 씀(%d자 → %d자)", len(message), len(line))
    return line


def build_scope_prompt(history: Sequence[PortfolioChatTurn], message: str) -> str:
    turns = "\n".join(f"{'사용자' if t.role == 'user' else 'AI'}: {t.content}" for t in history)
    return f"[대화]\n{turns or '(없음)'}\n\n[질문]\n{message}"


def build_prompt(
    hits: Sequence[HubKnowledgeHitDto], history: Sequence[PortfolioChatTurn], message: str
) -> str:
    docs = "\n\n".join(f"### {h.title}\n{h.content}" for h in hits)
    turns = "\n".join(f"{'사용자' if t.role == 'user' else 'AI'}: {t.content}" for t in history)
    return f"[자료]\n{docs}\n\n[대화]\n{turns or '(없음)'}\n\n[질문]\n{message}"


class PortfolioChatInteractor(PortfolioChatUseCase):
    def __init__(
        self,
        *,
        repository: HubKnowledgePort,
        embedding: EmbeddingPort,
        llm: HubLlmPort,
        scope_llm: HubLlmPort | None = None,
    ) -> None:
        self._repository = repository
        self._embedding = embedding
        self._llm = llm
        self._scope_llm = scope_llm

    async def chat(self, command: PortfolioChatCommand) -> PortfolioChatAnswerDto:
        history = command.history[-MAX_HISTORY_TURNS:]
        query = await rewrite_query(self._scope_llm, command.message, command.history)
        vector = await self._embedding.embed(query)
        raw_hits = await self._repository.hybrid_search(
            vector, query, k=TOP_K, source=SOURCE, min_score=MIN_HIT_SCORE
        )
        hits = list(raw_hits)
        if hits:
            have = {h.source_ref for h in hits}
            profile = await self._repository.search(
                vector, k=PROFILE_KEEP, source=SOURCE, ref_prefix=PROFILE_REF_PREFIX
            )
            hits = [h for h in profile if h.source_ref not in have] + hits
        logger.info(
            "[PortfolioChat] hits=%d(raw %d) top1=%s score=%.3f",
            len(hits),
            len(raw_hits),
            raw_hits[0].title if raw_hits else "(없음)",
            raw_hits[0].score if raw_hits else 0.0,
        )
        if not hits:
            return PortfolioChatAnswerDto(reply=NO_CONTEXT_REPLY, sources=())
        if await self._is_out_of_scope(history, command.message):
            logger.info("[PortfolioChat] 범위 밖 질문 거절(판단 호출)")
            return PortfolioChatAnswerDto(reply=OUT_OF_SCOPE_REPLY, sources=())

        prompt = build_prompt(hits, history, command.message)
        reply = (await self._llm.generate(prompt, system=SYSTEM_PROMPT)).strip()
        if OUT_OF_SCOPE_MARK in reply:
            logger.info("[PortfolioChat] 범위 밖 질문 거절")
            return PortfolioChatAnswerDto(reply=OUT_OF_SCOPE_REPLY, sources=())
        sources = tuple(dict.fromkeys(h.title for h in hits))
        return PortfolioChatAnswerDto(reply=reply, sources=sources)

    async def _is_out_of_scope(self, history: Sequence[PortfolioChatTurn], message: str) -> bool:
        """판단은 로컬 모델(scope_llm)에만 묻는다 — 폴백 Gemini 한도를 판단이 쓰지 않게. scope_llm이 없거나
        (Gemini 전용 모드) 판단 호출이 실패하면 범위 안으로 보고 답변 호출로 넘긴다. 답변 지시문에도
        규칙 0이 있어 판단이 빠져도 예전 동작(하네스 밖 20문항 17/20)으로 돌아갈 뿐 오류는 늘지 않는다."""
        if self._scope_llm is None:
            return False
        try:
            verdict = await self._scope_llm.generate(
                build_scope_prompt(history, message), system=SCOPE_SYSTEM_PROMPT
            )
        except Exception as e:  # noqa: BLE001 — 판단은 덧붙인 단계라 어떤 실패든 답변 호출로 넘긴다
            logger.warning("[PortfolioChat] 범위 판단 호출 실패, 답변 호출로 진행: %s", e)
            return False
        # 라벨만 정확히 볼 때 거절 — "범위안 — 범위밖 질문 아님"처럼 설명이 붙으면 거절하지 않는다
        return verdict.strip().strip("*[]. ") == _SCOPE_OUT
