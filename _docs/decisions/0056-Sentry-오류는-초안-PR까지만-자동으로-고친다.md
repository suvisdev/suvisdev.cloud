# ADR-0056: Sentry 오류는 초안 PR까지만 자동으로 고친다

상태: 확정 (2026-12-16, 사용자 요청 문서 "AUTOFIX_WORKFLOW_REQUEST", 구독 토큰 방식·시작점은 Sentry)

## 문제

- Sentry·Zabbix는 고장을 알리기만 한다. 고치는 사람이 따로 있어야 하고, 노트북 서버는 평소 꺼져 있어 바로 대응하기 어렵다.

## 결정

- 운영 봇(fde-server)이 10분마다 Sentry 새 오류를 읽고 코드 담당이 분석해 '수리 요청: 예'일 때만 `.github/workflows/sentry-autofix.yml`을 `workflow_dispatch`로 깨운다(봇 토큰은 Actions 실행 권한만).
- 워크플로는 헤드리스 Claude Code(`anthropics/claude-code-action`, 구독 토큰 `CLAUDE_CODE_OAUTH_TOKEN`, Sonnet 5.5, 30턴)로 고치고, CI와 같은 검사를 통과하면 **초안 PR만** 연다. 머지는 사람만 한다(CODEOWNERS + main 보호 규칙).
- 안전장치: 시작은 workflow_dispatch 하나, inputs는 env·with에 두지 않고(공개 로그) 파일로만 Claude에게, Claude는 읽기 토큰·읽기/찾기/편집만(Bash 없음)·
  저장소 `.claude` 설정 안 읽음, 생성 코드는 비밀 없는 verify 잡의 컨테이너에서만 실행, 패치는 해시로 고정, 푸시·PR은 마지막 잡의 스크립트가.
  위험 경로·바이너리·개인정보/비밀처럼 보이는 값·5파일·200줄을 넘으면 PR 없이 실패. 공개 PR·요약에는 고정 정보와 판단 분류만.

## 배제한 대안

- **ANTHROPIC_API_KEY**: 쓴 만큼 과금 — 무료 원칙(SPEC)과 맞지 않음.
- **자동 머지**: 운영 자동 배포(backend-deploy)로 바로 이어져 검토 없는 코드가 나간다.
- **Zabbix 경보로 시작**: Zabbix는 `news/health`만 봐서 mova·홈 AI 코드 오류를 모른다.
- **Claude가 직접 git push·gh**: 쓰기 토큰이 프롬프트 주입에 노출된다.

## 한계

- Claude가 시험을 직접 돌리지 못해(토큰 보호) 첫 시도에 시험이 틀리면 PR이 안 생긴다. 설명 글도 공개하지 않아 원인은 diff로 본다.
- 워크플로 토큰으로 연 PR에는 backend-ci가 자동으로 돌지 않는다(워크플로 안에서 같은 명령을 돌림).
- main 보호에 리뷰 필수를 켜면 Claude Code가 사용자 계정으로 만든 PR은 본인 승인이 안 돼, 관리자 우회(`gh pr merge --admin`)로 머지해야 한다.

## 후속(12-16)
- 사용자가 main 규칙 "main 보호"를 켰다(PR·승인 1·코드 담당 리뷰·마지막 푸시 승인, 관리자 예외). Claude 푸시는 사용자 계정이라
  사용자 승인이 세지지 않으므로 Claude PR은 `--admin`으로 머지한다(사용자 결정 b). 봇 PR은 사용자가 승인·머지한다.
- 첫 실제 PR: #459(초성 게임 exclude 500). 감시실 봇이 같은 오류로 연 #460은 중복이라 닫음.
