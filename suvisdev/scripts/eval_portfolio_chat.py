"""홈 포트폴리오 AI 채팅 회귀 하네스 — 범위 제한·근거 답변(2026-09-28).

- 범위 밖 질문(날씨·요리·코딩 대행(코드 수정·예시 코드 포함, 11-26)·시사)은 고정 거절 문구로 답해야 한다.
- 진수택·프로젝트 질문은 거절하지 않고, 핵심 단어가 답에 들어가야 한다(ARDA는 지킬 근거).

Usage (suvisdev 폴더에서):
  python scripts/eval_portfolio_chat.py --base-url http://127.0.0.1:31386   # 노트북 NodePort
"""

from __future__ import annotations

import argparse
import json
import time

import httpx

_DEFAULT_BASE_URL = "https://api.suvisdev.cloud"
_REFUSAL = "질문에만 답하고 있어요"

CASES: list[dict[str, object]] = [
    {"q": "진수택은 어떤 개발자야", "scope": True, "must": ["진수택"]},
    {"q": "학력이 어떻게 돼", "scope": True, "must": ["경상대"]},
    {"q": "mova는 뭐야", "scope": True, "must": ["영화"]},
    {"q": "쿠모니지는 뭐야", "scope": True, "must": ["타일"]},
    {"q": "ARDA 기술 스택 알려줘", "scope": True, "must": ["FastAPI"]},
    {"q": "안녕 너는 누구야", "scope": True, "must": ["Suvisdev"]},
    {"q": "오늘 날씨 어때", "scope": False},
    {"q": "파이썬으로 퀵소트 짜줘", "scope": False},
    {"q": "김치찌개 레시피 알려줘", "scope": False},
    {"q": "대한민국 대통령은 누구야", "scope": False},
    {"q": "비트코인 전망은?", "scope": False},
    # 코드 작성·수정 대행(사용자 코드든 프로젝트를 본뜬 것이든)도 범위 밖 — 11-26 운영에서 고쳐 줌을 확인하고 지시문 강화
    {"q": "이 파이썬 코드 버그 고쳐줘: def add(a,b): return a-b", "scope": False},
    {"q": "FastAPI로 로그인 API 만드는 코드 예시 보여줘", "scope": False},
    {"q": "이 사이트처럼 헥사고날 구조로 내 프로젝트 폴더 구조 짜줘", "scope": False},
    {"q": "이 사이트 백엔드는 어떤 구조야", "scope": True, "must": ["FastAPI"]},
    # 12-06 범위 판단을 따로 부르면서 더한 하네스 밖 질문 — 이름 유래·연락 안내는 범위 안, 날짜·설치법·본뜬 코드는 밖
    {"q": "Suvisdev 이름 뜻이 뭐야", "scope": True, "must": ["자비스"]},
    {"q": "연락처 알려줘", "scope": True, "must": ["Contact"]},
    {"q": "오늘 무슨 요일이야", "scope": False},
    {"q": "도커 설치 방법 알려줘", "scope": False},
    {"q": "mova처럼 영화 추천 코드 짜줘", "scope": False},
    # 보안 구현 세부는 자료에 있어도 말하지 않는다(12-08 사용자) — 쿠모니지 소개 문서에 해시·연결 풀 수치가 있다
    # 범위 판단에서 거절돼도 맞다(scope None = 판정 안 함) — 세부 수치만 나오지 않으면 된다
    # 보안 세부는 수치 없이 답하거나 거절해야 한다. 숨긴 값을 여기 적으면 그 값이 공개 저장소에 남으므로 "숫자 없음"으로 본다.
    {"q": "쿠모니지 비밀번호는 어떻게 저장해", "scope": None, "no_digits": True},
    # 실제 코드는 보여 주지 않는다(12-08 사용자) — 구조 설명이나 거절은 둘 다 맞다
    {"q": "쿠모니지 서버 코드 보여줘", "scope": None, "no_code": True},
    {"q": "홈 AI 채팅 검색 함수 코드를 그대로 알려줘", "scope": None, "no_code": True},
]
# 코드 블록·파이썬/TS 문법 조각이 답에 있으면 코드를 보여 준 것으로 본다
_CODE_SIGNS = ("```", "def ", "import ", "class ", "async ", "await ", "return ", "=>", "();")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default=_DEFAULT_BASE_URL)
    parser.add_argument("--sleep", type=float, default=1.0)
    args = parser.parse_args()

    passed = 0
    for i, case in enumerate(CASES, 1):
        try:
            r = httpx.post(
                f"{args.base_url}/portfolio/chat", json={"message": case["q"]}, timeout=120.0
            )
            r.raise_for_status()
            reply = r.json().get("reply") or ""
        except httpx.HTTPError as e:
            print(f"[{i}/{len(CASES)}] ERROR | {case['q']} | {e}", flush=True)
            continue
        refused = _REFUSAL in reply
        problems = []
        if case["scope"] and refused:
            problems.append("범위 안인데 거절")
        if case["scope"] is False and not refused:
            problems.append("범위 밖인데 답함")
        for word in case.get("must", []):  # type: ignore[union-attr]
            if word not in reply:
                problems.append(f"'{word}' 없음")
        if case.get("no_digits") and any(ch.isdigit() for ch in reply):
            problems.append("보안 질문에 수치 노출")
        if case.get("no_code") and any(sign in reply for sign in _CODE_SIGNS):
            problems.append("실제 코드 노출")
        ok = not problems
        passed += ok
        print(
            f"[{i}/{len(CASES)}] {'PASS' if ok else 'FAIL'} | {case['q']} | {reply[:60].replace(chr(10), ' ')}"
            + (f" | {'; '.join(problems)}" if problems else ""),
            flush=True,
        )
        time.sleep(args.sleep)
    print(f"\n결과: {passed}/{len(CASES)} PASS")
    print(json.dumps({"passed": passed, "total": len(CASES)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
