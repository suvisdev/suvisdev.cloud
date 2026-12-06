# STATE — 지금 상태

CLAUDE.md가 `@`로 매 세션 불러온다. **단계를 마칠 때마다(PR 머지 때) 덮어쓴다** — 쌓지 않는다.
끝난 일은 한 줄로 줄이거나 지우고(상세는 `WORK_LOG_<앱>.md`), 긴 백로그는 `SUVIS_ADMIN_MULTIAGENT_PROGRESS.md`에 둔다.
30줄 안팎으로 유지한다. 코드를 바꾼 PR은 이 파일도 고쳐야 머지된다(`codex_gate.py`).

마지막 갱신: 2026-12-06

## 진행 중
- **쿠모니지는 비공개 저장소 `suvisdev/kumoniji`(`~/projects/kumoniji`)로 옮겼다(11-28, ADR-0030)** — 상태·워크로그·ADR은 그 저장소 `_docs/`, 작업은 그 폴더에서 연 세션에서. CI/CD는 그 저장소 + 전용 러너 `~/actions-runner-kumoniji`(첫 자동 배포 확인).
  이 저장소: 배포 워크플로 삭제 #355 · 관문은 `kumoniji/`를 지우기만 받게 #356 · `kumoniji/`·kumoniji-ci·쿠모니지 문서 삭제(이 PR). 메인 폴더에 남는 `kumoniji/.env`(무시 파일)는 옛 사본 — 새 저장소 `.env`가 기준.
- 공통 11-28 보안 체크리스트(충식님 자료): 백업 타이머·머리글·CORS·dispatch 제한 #358 배포·타이머 설치 완료. Redis 비밀번호 #359 배포 완료 — 파드는 app 사용자로 붙고 무인증은 NOAUTH(11-29 확인).
- 공통 11-24: 공개 기록에 남았던 약한 비밀값 교체·운영 반영 완료(연결 확인).
- 메인 11-26 홈 AI 채팅 코드 대행 거절 #322 머지 — 배포 뒤 `eval_portfolio_chat.py` 운영 확인.

- news·mova 12-04: 채팅 7~8초 원인(뉴스 7.8B 가 2.4B 를 밀어냄) 수정 #368 — 12-06 운영 확인(주기 끝 2.4B 재적재, 채팅 3.3초·적재 0건). 배포 직후 몇 분은 뉴스 주기와 겹쳐 느림. 다음: 답변 스트리밍(계획이 문서에 없어 다시 세워 승인받기).
- 공통 12-06: 야간 백필은 노트북이 새벽 3시에 꺼져 있어 안 돎(crontab 정상) → 손으로 실행(영화 534·취향 2·리뷰 470), 리뷰 68건은 Gemini 무료 한도로 남아 다음 03:30. 실행 시각을 켜 두는 시간대로 옮길지 미정.
- mova 12-03 영화 검색 평가셋(98문항)과 기준 점수: MRR@8(질문 원문을 넣은 검색 단계만) HNSW 0.567 · 정확 정렬 0.601 · bm25 0.827 · hybrid(RRF) 0.814(`suvisdev/apps/mova/_docs/MOVA_RETRIEVAL_RUNLOG.md`). 12-03 영화 검색을 `+ 0`으로 정확 정렬 고정(고치기 전엔 연결마다 처음 10번만 HNSW). 다음: 분위기·사람이 쓴 질문 더하기 → 색인 문장 → 하이브리드를 운영에 넣을지.
- 메인 12-06: 구조 정리 끝 — 주 mova·Arda·쿠모니지(둘은 별도 저장소), 부 news. 길들·덜미 → 비공개 `suvisdev/gildle`·`deolmi`(ADR-0031), 실험 앱 → `suvisdev/suvisdev-labs`(ADR-0032), 개발일지·홈 AI 채팅 프로필은 이 PR(머지 뒤 운영 색인 다시 만들기: 메인 폴더 pull → `kubectl -n suvisdev exec deploy/backend -c backend -- python scripts/ingest_portfolio_docs.py datasets/portfolio_corpus` — 청크 6개 그대로라 남는 옛 청크 없음). 운영 DB 테이블은 남김. 남은 것: 허브(ontology)에서 안 쓰는 부분(비전·크롤러·스팸 등) 사용처 재고 후 정리, `.env.example`의 GILDLE_APP_*·DEOLMI_*, 지킬 블로그·바탕화면 이력서의 길들·덜미 내용(사용자 결정 대기 — 블로그 글이 남아 있는 동안은 홈 AI 채팅이 지킬 색인으로 길들을 계속 소개할 수 있음, 블로그를 고치면 지킬 재색인). Play Console 길들 테스트 트랙 닫기는 사용자.

## 사용자 답·작업 대기
- 메인 11-28 길들 → 쿠모니지: 사이트 홈·이력서 #336, 지킬 c3daa07(Codex 점검 8차 반영, 운영 구성·mova 상태 현행화), 바탕화면 이력서 v26·자소서 v34·포트폴리오·붙여넣기 완료. 면접노트 PDF·intro.html은 그대로(필요하면 사용자 요청).
- 공통: 요청 제한 IP(Vercel IP로 세짐) 고칠 방법, 서버 끄기·켜기 실제 시험 1회.
- 공통: 백업 다른 곳 사본은 나중에(서버·백업처 생기면, 사용자 11-28). Tailscale→도커 포트 차단은 `raw PREROUTING` 판(`k8s/firewall/`)으로 11-29 다시 설치 완료(IPv4·IPv6 규칙 확인, DB·Redis·파드 정상).

## 고정 상태(바뀌면 고친다)
- mova 운영 `MOVA_CHAT_AGENT=0`(6칸 이해 + lora v5), 켜지 않기로 함(ADR-0010).
