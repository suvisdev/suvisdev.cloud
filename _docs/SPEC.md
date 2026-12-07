# SPEC — 목표·완료 기준

CLAUDE.md가 `@`로 매 세션 불러온다. **목표나 완료 기준이 바뀔 때만** 고친다(사용자 결정이 근거).
지금 어디까지 왔는지는 `STATE.md`, 지난 일은 `WORK_LOG_<앱>.md`에 쓴다. 짧게 유지한다(한 앱 5줄 안팎).

## 공통
- 무료·단순이 먼저(유료 API·인프라 안 씀, 과설계 안 함). 운영은 노트북 한 대(ADR-0008).
- 완료는 실제로 돌려 본 결과로만 말한다. 코드 변경은 검증 → Codex OK → CI → 머지까지가 한 단위.

## 쿠모니지 (4인 타일 게임)
- 비공개 저장소 `suvisdev/kumoniji`로 옮김(11-28, ADR-0030) — 목표·완료 기준은 그 저장소 `_docs/SPEC.md`.

## mova (영화 추천 채팅, 웹 전용·비상업)
- 목표: 포트폴리오 주제는 RAG — 검색(색인·검색·증강)만 고도화하고 그 밖(오케스트레이터·lora 추천 등)은 크게 신경 쓰지 않는다(12-07 사용자, ADR-0033). 구조는 `suvisdev/apps/mova/_docs/MOVA_RAG_ARCHITECTURE.md`.
- 완료 기준: 검색 평가셋(`scripts/eval_movie_retrieval.py` — 줄거리 MRR@8·분위기 P@8)이 오르고, 채팅 회귀 하네스 `scripts/eval_chat_queries.py`·`scripts/eval_chat_multiturn.py`가 나빠지지 않을 것.
- 모델 판단 실수는 코드 규칙이 아니라 학습 데이터로 고친다(CLAUDE.md §5).

## 길들·덜미
- 더 진행하지 않음(12-06 사용자) — 비공개 저장소 `suvisdev/gildle`·`suvisdev/deolmi`로 보관(ADR-0031).

## news (AI 소식·아침 메일)
- 아침 메일 운영 중. 다음 목표: 틀린 풀이·필요 없는 기사를 정답셋으로 모아 평가.
