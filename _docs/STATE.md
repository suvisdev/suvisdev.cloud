# STATE — 지금 상태

CLAUDE.md가 `@`로 매 세션 불러온다. **단계를 마칠 때마다(PR 머지 때) 덮어쓴다** — 쌓지 않는다.
끝난 일은 한 줄로 줄이거나 지우고(상세는 `WORK_LOG_<앱>.md`), 긴 백로그는 `SUVIS_ADMIN_MULTIAGENT_PROGRESS.md`에 둔다.
30줄 안팎으로 유지한다. 코드를 바꾼 PR은 이 파일도 고쳐야 머지된다(`codex_gate.py`).

마지막 갱신: 2026-11-28

## 진행 중
- **쿠모니지는 비공개 저장소 `suvisdev/kumoniji`(`~/projects/kumoniji`)로 옮겼다(11-28, ADR-0030)** — 상태·워크로그·ADR은 그 저장소 `_docs/`, 작업은 그 폴더에서 연 세션에서. CI/CD는 그 저장소 + 전용 러너 `~/actions-runner-kumoniji`(첫 자동 배포 확인).
  이 저장소: 배포 워크플로 삭제 #355 · 관문은 `kumoniji/`를 지우기만 받게 #356 · `kumoniji/`·kumoniji-ci·쿠모니지 문서 삭제(이 PR). 메인 폴더에 남는 `kumoniji/.env`(무시 파일)는 옛 사본 — 새 저장소 `.env`가 기준.
- 공통 11-28 보안 체크리스트(충식님 자료): 백업 타이머·머리글·CORS·dispatch 제한 #358 배포·타이머 설치 완료. Redis 비밀번호 #359 배포 완료 — 파드는 app 사용자로 붙고 무인증은 NOAUTH(11-29 확인).
- 공통 11-24: 공개 기록에 남았던 약한 비밀값 교체·운영 반영 완료(연결 확인).
- 메인 11-26 홈 AI 채팅 코드 대행 거절 #322 머지 — 배포 뒤 `eval_portfolio_chat.py` 운영 확인.

## 사용자 답·작업 대기
- 메인 11-28 길들 → 쿠모니지: 사이트 홈·이력서 #336, 지킬 c3daa07(Codex 점검 8차 반영, 운영 구성·mova 상태 현행화), 바탕화면 이력서 v26·자소서 v34·포트폴리오·붙여넣기 완료. 면접노트 PDF·intro.html은 그대로(필요하면 사용자 요청).
- 공통: 요청 제한 IP(Vercel IP로 세짐) 고칠 방법, 서버 끄기·켜기 실제 시험 1회.
- 공통: 백업 다른 곳 사본은 나중에(서버·백업처 생기면, 사용자 11-28). Tailscale→도커 포트 차단 11-29 첫 설치(DOCKER-USER 판). Tailscale ts-forward·IPv6 프록시로 우회될 수 있어 `raw PREROUTING` 판(`k8s/firewall/`)으로 다시 설치하고 `sudo iptables -t raw -S PREROUTING`·`sudo ip6tables -t raw -S PREROUTING` 둘 다 확인 — 사용자(sudo, 명령은 `k8s/README.md` "Redis 비밀번호").
- gildle: 최신 AAB(1.0.5) 실기기 확인·Play 업로드.
- 덜미: 사람 대조군을 붙일 예매처.

## 고정 상태(바뀌면 고친다)
- mova 운영 `MOVA_CHAT_AGENT=0`(6칸 이해 + lora v5), 켜지 않기로 함(ADR-0010).
