# mova RAG 아키텍처

mova 채팅 추천의 검색 증강 생성(RAG) 구조를 적는 **살아 있는 문서**다(2026-12-07 시작, ADR-0033 — mova 포트폴리오 주제는 RAG).

- **지금 구조**는 이 문서, **실험 수치와 그 근거**는 `MOVA_RETRIEVAL_RUNLOG.md`, 추천 순위 기준은 `MOVA_RECOMMENDATION_CRITERIA.md`.
- **RAG를 바꾸는 PR은 이 문서를 같은 PR에서 고친다** — 색인 문서 형식, 임베딩 모델, 검색 방식(정렬·하이브리드·리랭커), 후보 합치기, 평가셋이 대상이다.
  바뀐 곳의 본문을 현재 상태로 덮어쓰고, 맨 아래 "변경 이력"에 한 줄을 더한다.

## 1. 전체 흐름

```text
[색인]  movies (mova DB)
          │ movie_rag_content()          ← 문서 1편 = 영화 1편(청크 안 나눔)
          ▼
        "제목\n{문서}" ─ bge-m3 임베딩(1024차원, Ollama CPU)
          ▼
        hub_knowledge (허브 ontology, pgvector)  source="mova_movie", source_ref=movie_id

[검색]  사용자 발화 → 이해 단계 refined_query(없으면 원문) → 싫은 장르 제거
          → 임베딩 → 코사인 정확 정렬 top 30 → 유사도 0.15 미만 버림
          → 리랭커(bge-reranker-v2-m3)가 "제목\n문서"를 다시 채점 → top 8  (RERANKER_URL 없으면·실패하면 벡터 top 8)

[증강]  벡터 결과에 DB 정보(연도·장르·줄거리·투표 수) 채움 → 연도 조건 재검증
          → 태그 실매칭과 합치기(태그 앞 최대 10 + 벡터 보충, 최대 16)
          → 싫은 장르·이미 추천·본 영화 제거 → 품질 하한(투표 30) → 시리즈 1편

[생성]  LoRA EXAONE 2.4B(lora-server)가 후보 movie_id 안에서만 3편을 고르고 이유를 씀
          (실패 시 Gemini) → 로그인 사용자는 취향 벡터 코사인으로 재정렬
```

## 2. 색인

| 항목 | 지금 | 위치 |
|---|---|---|
| 저장소 | `hub_knowledge` 테이블(허브 소유 — 스타 토폴로지라 mova가 아닌 ontology). 홈 AI 채팅 문서(`portfolio_doc` 등)와 같은 테이블, `source`로 구분 | `ontology/adapter/outbound/orm/hub_knowledge_orm.py` |
| 문서 형식 | 줄거리 → `장르:` → `출연:`(크레딧 순 5명) → `감독:` → `개봉:`. 모든 색인 경로가 이 함수 하나로 만든다 | `mova/domain/services/movie_rag_document.py` |
| 임베딩 문장 | `제목\n{문서}` | `ontology/app/use_cases/hub_rag_interactor.py` `ingest_movie` |
| 청크 | 나누지 않음(가장 긴 문서 1,097자, 잘림 없음) | — |
| 임베딩 모델 | Ollama `bge-m3-cpu`(`OLLAMA_EMBED_MODEL`, GPU가 꽉 차 CPU), 1024차원 | `ontology/adapter/outbound/llm/ollama_embedding_adapter.py` |
| 색인 대상 | 원어 ko·en 영화(08-07 노출 규칙). 운영 약 3,490편 | — |
| 갱신 | ① 매일 KOFIC 임포트가 새·바뀐 영화를 색인(`ImportInteractor._ingest_to_hub`) ② 전체 재색인은 손으로 `scripts/ingest_hub_knowledge.py`(`--reset` 없이 — `source_ref`로 덮어써 검색이 비지 않음, CPU 약 25분) | `mova/app/use_cases/import_interactor.py` |

- 임베딩 실패는 임포트를 막지 않는다(색인 생략 + `False` 반환으로 재시도 가능).
- 03:00 `nightly-backfill.timer`는 RAG 색인이 **아니다** — `movies.embedding`(취향 재정렬용)·리뷰 임베딩·취향 벡터를 채운다.

## 3. 검색

| 항목 | 지금 | 근거 |
|---|---|---|
| 방식 | 벡터 검색 → 리랭커(크로스 인코더 BAAI/bge-reranker-v2-m3, GGUF Q8, llama-server `--reranking` 노트북 GPU `:8220`). BM25·하이브리드 없음 | 리랭커 RUNLOG "리랭커 실험 (2026-12-09)", 하이브리드 보류 "결정 (2026-12-06)" |
| 정렬 | 코사인 **정확 정렬**: `ORDER BY distance + 0`으로 HNSW 색인을 일부러 안 탄다(약 16ms) | HNSW 기본 탐색 폭 40이 출처 필터 뒤 정답을 놓침(MRR@8 0.567 → 0.601, 12-03) |
| k | 벡터 30편(리랭커 있을 때) → 다시 채점 → 8 | `hub_rag_interactor._RERANK_POOL`, `market_chat_interactor._reply_recommend` |
| 리랭커 장애 | 실패하면 벡터 순서로 계속(검색은 안 멈춤). `RERANKER_URL` 비면 끔 | `HubRagInteractor._rerank`, `ontology/dependencies/hub_rag_provider.py` |
| 하한 | 유사도 0.15 미만 버림 — 임베딩 모델이 바뀌어 벡터 공간이 어긋나면 0건 → 태그 검색으로 폴백 | 08-07 사고(`hub_rag_interactor.py` 주석) |
| 검색어 | 이해 단계의 `refined_query`(없으면 원문), 싫다고 한 장르는 지운다 | — |

- 위치: `HubRagInteractor.search_movies` → `HubKnowledgeRepository.search` → `RerankPort`(`ontology/adapter/outbound/llm/llama_rerank_adapter.py`)(`ontology/adapter/outbound/repositories/hub_knowledge_repository.py`).
- 순차 스캔이라 문서 수에 비례해 느려진다. 수만 편이 되면 색인 + 탐색 폭 조정으로 돌아간다.

## 4. 증강(후보 만들기)

`market_chat_interactor._reply_recommend`. 불변식(바꾸면 안 되는 이유)은 `.claude/rules/mova-chat.md` §2가 SSOT다.

1. 벡터 결과는 제목뿐이라 `get_catalog_items`로 연도·장르·줄거리·투표 수를 채운다(제목만 실으면 LLM이 제목으로 고름).
2. 허브에 연도가 없어 연도 조건이 있으면 `filter_movie_ids_by_year`로 다시 거른다.
3. 태그 검색(키워드·배우·프랜차이즈·국가·연도)을 함께 돌려 실매칭이 있으면 **태그 앞(최대 10) + 벡터 보충, 최대 16**. 배우 매칭이면 벡터 결과를 섞지 않는다.
4. 벡터 결과가 0건(임베딩 장애 포함)이면 태그 검색으로 폴백한다(분위기 어휘 확장 포함). 폴백은 없애지 않는다.
5. 싫은 장르 → 이미 추천·"봤어요" → 품질 하한(`_quality_floor`, 투표 30) → 시리즈 1편(`_one_per_series`).

## 5. 생성

- `generate_recommendation`: lora-server(EXAONE 3.5 2.4B LoRA, GGUF, 노트북 `:8200`)가 후보 `movie_id` 안에서만 3편을 고른다. 호출 실패 시 Gemini.
- 로그인 사용자는 `_rerank_by_taste_cosine`(취향 벡터 ↔ `movies.embedding`)으로 순서를 다시 매긴다.

## 6. 평가

| 평가 | 무엇을 재나 | 벡터만 → 리랭커(12-09) |
|---|---|---|
| 줄거리 58문항 `retrieval_eval_questions.jsonl` | 제목을 기억 못 하는 질문(모델이 줄거리 보고 씀) → 정답 1편, MRR@8 | 0.863 → 0.983 |
| 분위기 32문항 `retrieval_eval_mood.jsonl` | 운영 대화 기록·합성 질문, 판정(`judged`에 판정한 영화 전부), P@8 | 0.613 → 0.656 |
| 나중 평가 50문항 `retrieval_eval_holdout.jsonl` | 사람 말투(오타·반말·디테일·잘못 기억) 제목 찾기, MRR@8 — 방식 고를 때 안 보고 마지막에만 | 0.640 → 0.718 |
| 추상 질문 30문항 `retrieval_eval_holdout_mood.jsonl` | 감정·상황·분위기 질문(기준만, 판정 전) | — |
| 배우 37문항 | 참고값(운영은 태그 경로가 맡음) | 0.135 |
| 채팅 회귀 하네스 `eval_chat_queries.py`·`eval_chat_multiturn.py` | RAG 변경이 채팅 전체를 망치지 않았는지(안전망) | 단일턴 28/28, 멀티턴 18/20 |

- 검색 단계 실행: `scripts/eval_movie_retrieval.py`(명령은 RUNLOG "실행 표").
- 검색 평가는 질문 원문을 넣는다 — 운영은 `refined_query`를 넣으므로 채팅 효과는 하네스로 따로 본다.

## 7. 남은 과제

| 과제 | 지금 아는 것 | 상태 |
|---|---|---|
| 하이브리드(BM25 + 벡터, RRF) | 줄거리 질문 MRR 0.60 → 0.81, 분위기는 0.529 대 0.510 | 보류(12-06) |
| 포스터 이미지 검색(다국어 CLIP) | 영어 질문일 때 분위기 P@8 0.663, 한국어 그대로는 이득 없음 | 번역 단계 여부 사용자 결정 대기 |
| 데이터 보강 | 디테일(팽이·배구공·대사)·설정(트루먼 쇼)이 문서에 없어 리랭커도 못 찾음. 기사 요약 원문 덧붙이기(A)는 줄거리 0.863→0.813·분위기 0.613→0.547로 나빠짐(RUNLOG 12-09) | 정리된 요약 칸·별도 청크 후보 |
| 분위기 질문 | 리랭커로 소폭 개선(0.656), 문서에 '느낌' 말이 없음 | 방법 고민 중(사용자) |
| 요즘 말투(MZ) | 아직 안 잼 | 다음 측정 |
| 임베딩 문장에서 제목 빼기·뒤로 | 제목 낱말 편향(09-23) | 후보 |

## 변경 이력

| 날짜 | 바뀐 것 | 근거 |
|---|---|---|
| 2026-12-09 | 리랭커 추가(벡터 30 → bge-reranker-v2-m3 → 8, `RERANKER_URL`), 평가셋에 나중 평가 50·추상 30·분위기 `judged` | RUNLOG 12-09 |
| 2026-12-07 | 문서 시작. 문서 형식을 `movie_rag_content()` 하나로, 줄거리 맨 앞·출연 크레딧 순(#383, 운영 재색인 완료) | RUNLOG 12-07 |
| 2026-12-03 | HNSW → 정확 정렬(`+ 0`) | RUNLOG r3 |
