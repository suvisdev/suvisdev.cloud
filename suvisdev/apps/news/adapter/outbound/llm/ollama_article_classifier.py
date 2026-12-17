"""글 하나가 공부할 기술 소식인지 분류하고 학습 가치를 매긴다 — 요약과 같은 노트북 올라마 7.8B.

11-09 실측: 어제 AI 글 96건에 78초(글당 약 0.8초). 분류 기준은 모델이 판단하고, 틀린 사례는
코드 규칙이 아니라 학습 데이터로 고친다(루트 CLAUDE.md §5).
"""

from __future__ import annotations

import json
import os

import httpx

from news.adapter.outbound.llm.host_memory import KEEP_ALIVE, NUM_CTX, room_for_model
from news.adapter.outbound.llm.ollama_ko_summarizer import _base_url
from news.app.dtos.news_dtos import ArticleDto
from news.app.ports.output.news_digest_ports import (
    ArticleClassifierPort,
    ArticleJudgement,
    ClassifierUnavailableError,
    ModelMemoryLowError,
)

DEFAULT_MODEL = "exaone3.5:7.8b"
LABELS = ("tech", "industry", "other")
FOCUSES = ("new_tech", "bigtech", "korea_global", "none")

SYSTEM_PROMPT = """너는 AI 엔지니어의 아침 소식을 고르는 편집자다. 독자의 목적은 새 AI 기술과 아키텍처를 공부하는 것이다.
글 하나를 분류하고 우선 주제와 학습 가치를 매겨 JSON으로만 답한다. {"label":"...","focus":"...","value":1}
먼저 AI가 글의 중심인지 본다. AI에는 머신러닝, LLM과 생성 모델, 에이전트, AI 모델을 돌리고 학습하는 도구와 인프라가 들어간다. AI가 중심이 아니면 기술적인 글이어도 other다.
- tech: 새 모델 공개, 논문, 아키텍처, 학습·추론·에이전트 기법, AI 오픈소스 도구·릴리스, 벤치마크, 모델 안전성·정렬 실험 결과, 구현 경험과 분석
- industry: AI 관련이지만 투자, 인수, 인사, 채용, 시장, 정책, 행사, 사업 수주, 기업 간 협력·협약, 장애, 제품 홍보 중심
- other: AI와 무관한 글(AI가 아닌 소프트웨어 개발, 프로그래밍 언어, 운영체제, 하드웨어, 게임 등), 어떤 모델이 좋은지 묻는 질문, 추천 요청, 구매 상담, 잡담
회사 소식 형식이어도 새 모델이나 기술을 공개한 글이면 tech다. 경영자 인터뷰, 전망, 사업 전략은 industry다.
제품 출시 글은 작동 방식이나 성능을 설명하면 tech이고, 기능 목록·출시 범위·경쟁 구도만 있으면 industry다. 단 주요 AI 연구소나 빅테크가 새 모델이나 에이전트 제품을 처음 공개한 글은 tech다.
value는 이 글을 읽어 새 기술을 얼마나 배울 수 있는지다.
- 5: 구체적인 기법, 아키텍처 설명, 실험 수치가 있다
- 3: 새 모델이나 도구를 소개하지만 기술 내용은 적다
- 1: 소개나 의견 중심이라 배울 내용이 거의 없다
focus는 독자가 먼저 받고 싶은 주제다. 해당하는 것 하나만 고른다.
- new_tech: 새로 나온 모델, 기법, 도구, 아키텍처를 처음 공개하거나 설명한다
- bigtech: 삼성, 구글, 네이버, 카카오, 마이크로소프트, 메타, 애플, 아마존, LG, SK 같은 대기업이 이미 자사 제품이나 업무에 도입해 쓰고 있는 AI 기술 사례다. 대기업이 새 모델을 처음 공개한 글은 new_tech다. 공공기관이나 중소기업의 사업 수주, 대기업과의 협력 소식은 bigtech가 아니다
- korea_global: 같은 AI 기술이나 규제, 서비스, 도입 방식이 한국과 해외에서 어떻게 다른지 글 안에서 직접 비교한다. 한국 기업의 해외 협력, 협의체 합류, 진출, 수출, 국내 기업 간 협력, 지역 사업 예산은 비교가 없으면 none이다
- none: 위 셋에 해당하지 않는다"""


def build_user_prompt(article: ArticleDto) -> str:
    summary = (article.summary_ko or article.summary)[:400]
    return (
        f"제목: {article.title_ko or article.title}\n원제: {article.title}\n"
        f"요약: {summary}\n출처: {article.source_name or article.source_domain}"
    )


class OllamaArticleClassifier(ArticleClassifierPort):
    def __init__(
        self,
        *,
        base_url: str | None = None,
        model: str | None = None,
        timeout: float = 60.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._base_url = base_url or _base_url()
        self._model = model or os.getenv("NEWS_SUMMARY_MODEL") or DEFAULT_MODEL
        self._timeout = timeout
        self._transport = transport

    async def classify(self, article: ArticleDto) -> ArticleJudgement | None:
        body = {
            "model": self._model,
            "stream": False,
            "format": "json",
            "keep_alive": KEEP_ALIVE,
            "options": {"temperature": 0, "num_predict": 40, "num_ctx": NUM_CTX},
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_user_prompt(article)},
            ],
        }
        try:
            async with httpx.AsyncClient(
                timeout=self._timeout, transport=self._transport
            ) as client:
                if not await room_for_model(client, self._base_url, self._model, wait=False):
                    raise ModelMemoryLowError("호스트 여유 메모리 부족 — 다음 주기에 다시")
                res = await client.post(f"{self._base_url}/api/chat", json=body)
        except httpx.HTTPError as e:
            raise ClassifierUnavailableError(f"{type(e).__name__}: {e}") from e
        # 4xx도 장애 — 형식 틀린 출력(None)으로 보면 그날 메일이 조용히 끝난다
        if res.status_code >= 400:
            raise ClassifierUnavailableError(f"HTTP {res.status_code}")
        try:
            parsed = json.loads(res.json()["message"]["content"])
            label, value = parsed["label"], int(parsed["value"])
            focus = parsed.get("focus", "none")
        except (ValueError, KeyError, TypeError, AttributeError):
            return None
        if label not in LABELS:
            return None
        return ArticleJudgement(label, min(5, max(1, value)), focus if focus in FOCUSES else "none")
