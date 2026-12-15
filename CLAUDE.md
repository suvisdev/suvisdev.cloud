# 작업 지침

이 파일은 매 세션 자동으로 읽힌다. **늘 지켜야 할 규칙만** 둔다 — 지난 일은 워크로그·ADR에, 운영 사실(환경 변수·인프라·VRAM)은
[`_docs/OPERATIONS.md`](_docs/OPERATIONS.md)에, 특정 파일에만 걸리는 규칙은 `.claude/rules/`에 둔다. 150줄 안쪽을 유지한다.

## 응답 언어

**항상 한국어로만 답변한다.** 영어를 포함한 다른 언어는 사용하지 않는다.

## 1. Karpathy 원칙 (모든 영역)

[Karpathy의 관찰](https://x.com/karpathy/status/2015883857489522876): 모델은 잘못된 가정을 확인 없이 밀어붙이고, 코드를 과하게 키우고,
과제와 무관한 코드까지 바꾼다. 속도보다 신중함이 먼저다(명백한 오타·한 줄 수정은 상황에 맞게).

- **구현 전 사고**: 가정을 명시하고, 불확실하면 묻고, 해석이 여럿이면 대안을 제시하고, 더 단순한 길이 있으면 제안한다. 불분명하면 멈춘다.
- **단순성 우선**: 요청되지 않은 기능·추상·설정을 넣지 않는다. 발생 불가능한 시나리오의 예외 처리는 하지 않는다.
- **정밀한 수정**: 인접 코드를 임의로 "개선"하지 않는다. 기존 스타일을 따른다. 내 변경으로 불필요해진 import·변수만 지운다.
- **목표 중심 실행**: 모호한 지시를 `[단계] → 검증: [확인 사항]` 목록으로 바꾼다.

## 2. 작업 기본 (사용자 지시, 상시 적용)

- **모델의 판단 실수는 코드 규칙이 아니라 학습 데이터로 고친다(11-08).** 세부는 `.claude/rules/model-training.md`.
- **실사용 오류는 원인부터**(`systematic-debugging`). 그 문장만 고치지 말고 같은 유형 전체가 고쳐지는지 테스트로 보인다.
- **완료는 실제로 돌려 본 결과로만 말한다**(`verification-before-completion`). 못 돌려 본 것은 따로 적는다.
- **모델 판단 밖의 문제(인프라·설정·데이터 연결)는 코드·설정으로 먼저 본다.** 사용자 작업이 필요하면 기대 효과·근거·수고를 밝힌다.

## 3. 노트북 = 운영 서버 (자원 안전)

노트북 한 대가 사이트 전체(k3s 앱·DB·Redis·Ollama·lora-server·CD 러너)를 맡는다. 노트북이 멈추면 사이트도 멈춘다. 세부는 `_docs/OPERATIONS.md`.

- **메모리를 지킨다(12-10, ADR-0045)**: 무거운 작업(빌드·테스트·평가·임시 서버·브라우저)은 한 번에 하나만, 메모리 상한을 걸고 돌린다 —
  `systemd-run --user --scope -q -p MemoryMax=3G -p MemorySwapMax=0 <명령>`, 도커는 `--memory=3g --memory-swap=3g`.
  종료 코드 137(상한 초과)이 나오거나 예상 시간의 두 배를 넘기면 다음 단계로 가지 않고 멈춰서 보고한다. 프론트 운영 빌드(`next build`)는 CI에 맡긴다.
  `mem_guard.py` 훅이 막으면 안내대로 다시 실행하거나, "멈추세요"면 하던 무거운 작업을 끄고 사용자에게 보고한다.
- **실험·측정은 큐로 돌린다(12-09)**: 몇 분 넘는 평가·임베딩·리랭커·수집은 `python3 .claude/scripts/exp_queue.py add --res <자원> -- <명령>`.
  같은 자원은 하나씩, 겹치지 않으면 같이 돈다. 자원 이름·절차는 `.claude/rules/experiment-queue.md`.
- 운영 DB·Redis 볼륨을 지우는 명령(`docker compose down -v` 등)은 쓰지 않는다.
- VRAM은 운영 모델로 거의 꽉 차 있다. 학습·대량 생성은 코랩에서 하고, 노트북 GPU를 쓰기 전에는 `_docs/OPERATIONS.md` "VRAM"을 본다.

## 4. 저장소 구조와 문서 배치

```text
suvisdev/ (저장소 루트)
├── _docs/          공통 문서 — 인프라·워크스페이스, 상태 파일, 워크로그, ADR(decisions/)
├── suvisdev/       백엔드(FastAPI, Clean Architecture) — CLAUDE.md(SSOT), _docs/, apps/<app>/_docs/
└── suvis/          프론트엔드(Next.js) — CLAUDE.md(SSOT), _docs/
```

- 다른 저장소로 옮긴 것: 쿠모니지 → `suvisdev/kumoniji`(ADR-0030, 작업은 `~/projects/kumoniji` 세션에서), 길들·덜미 → `suvisdev/gildle`·`deolmi`(ADR-0031).

| 문서 성격 | 위치 |
|-----------|------|
| 공통·인프라·워크스페이스 설정 | `_docs/` |
| 결정 기록(ADR): 왜 그렇게 정했고 무엇을 버렸는지 | `_docs/decisions/` (형식·번호는 그 폴더 `README.md`) |
| 백엔드 아키텍처·API·ERD·FastAPI 규칙 | `suvisdev/_docs/` |
| 앱별 ERD·도메인 설계 | `suvisdev/apps/<app>/_docs/` |
| 프론트엔드 화면·컴포넌트·Next.js 규칙 | `suvis/_docs/` |

새 문서는 위 표에서 성격에 맞는 폴더에 둔다. 루트나 임의 경로에 두지 않는다.

## 5. 상태 파일과 기록 (ADR-0021)

@_docs/SPEC.md
@_docs/STATE.md

| 파일 | 내용 | 갱신 |
|------|------|------|
| `_docs/SPEC.md` | 앱별 목표·완료 기준 | 목표가 바뀔 때(사용자 결정) |
| `_docs/STATE.md` | 지금 상태·사용자 대기 | 단계를 마칠 때마다 **덮어쓰기**(30줄 안팎). **코드를 바꾼 PR은 이 파일도 고쳐야 머지된다**(`codex_gate.py`) |
| `_docs/WORK_LOG_<앱>.md` | 그날 한 일 상세(템플릿은 파일 상단, 최신 날짜 맨 위, 그날 항목이 있으면 보강) | 의미 있는 작업을 한 세션이 끝날 때 |
| `_docs/LESSONS.md` | 실패 → 극복 한 줄(같은 사건은 기존 줄 상태만 갱신) | 실패를 해결하거나 미결로 확정한 세션 |
| `_docs/INTERVIEW_QUESTIONS.md` | 그날 작업으로 면접 질문 5~10개("왜 그렇게"를 묻고 답은 `<details>`) | 워크로그와 함께 |
| `_docs/decisions/` | 되돌리기 어렵거나 대안을 버린 결정, 사용자가 정한 운영 방침 | 결정이 있을 때 |

- 워크로그는 앱별(ADR-0020): `WORK_LOG_MOVA.md`(mova), `WORK_LOG_MAINPAGE.md`(특정 앱에 속하지 않는 것 — 메인·어드민·인증·인프라).
  새 앱은 첫 작업 날 `WORK_LOG_<앱>.md`를 만든다. 여러 앱을 건드렸으면 각 파일에 그 앱 몫만. 읽기 전용 조사만 한 세션은 생략.
- 자동으로 읽히는 판은 메인 폴더 파일이라 main이 앞서 있으면 옛 판일 수 있다. 그때는 드리프트 훅 안내대로 `origin/main` 판을 따른다.

## 6. 브랜치 전략과 자동 마무리

- `main`이 기본·PR 대상이다(`develop` 없음). 메인 폴더(`~/projects/suvisdev`)는 **main에 고정**하고, `origin/main`에서 만든 worktree에서 작업한다.
- **자동 마무리(11-06 사용자 결정).** 코드·설정을 바꾼 작업은 PR 여부를 묻지 않고 머지까지 끝낸다. 질문·조사만 한 작업이나 사용자가 커밋을 원하지 않은 작업은 제외.
  1. `verification-before-completion`으로 실제 검증한다. 실패하면 고친다.
  2. 워크로그(결정이 있으면 ADR)를 갱신하고 `git add` 후 `python3 .claude/scripts/codex_gate.py review`(오래 걸리므로 백그라운드).
     위험 경로가 안 바뀌었으면 "리뷰할 위험 경로 변경이 없다"로 끝나고 4번으로 간다. Codex가 답하지 않으면(한도 등) 서브에이전트로 그 변경을 리뷰해
     지적을 고친 뒤 `codex_gate.py approve-fallback`으로 승인한다(Codex가 답하지 않았던 바로 그 변경만 된다, 워크로그에 적는다).
  3. 지적은 코드로 확인해 고치고 다시 리뷰받는다. 관문이 승인할 때까지(종료 코드 0) 묻지 않고 반복한다. 10회차부터는 보안·버그(`kind` security·bug)만 막고
     드문 경우(rare)만 남으면 승인한다 — 넘어간 지적은 워크로그에 적는다(ADR-0040). **보고는 변경 완료 때만 한다**(Codex 무응답은 대체 리뷰로 진행).
  4. 커밋·푸시·`gh pr create` 후 `gh pr checks <번호> --watch`. CI가 실패하면 고쳐서 2번부터 다시.
  5. `gh pr merge <번호> --merge --match-head-commit <SHA>`로 머지하고(다른 명령과 잇지 않는다) 결과만 짧게 보고한다.
- **머지 보류.** main 머지 = 운영 자동 배포이므로 **사용자 작업이 먼저 필요한 PR은 머지하지 않고 알린다** — 새 환경 변수(`.env`·Secret), DB 마이그레이션,
  그 밖의 수동 선행 단계. 위험 경로를 안 건드린 PR은 리뷰 없이 CI만 보고 머지한다. GitHub 자동 머지·main 보호 규칙은 쓰지 않는다.
- **Codex 리뷰는 위험 경로만 받는다(12-10 사용자, ADR-0046 — ADR-0034 대체)** — 보안·인증·결제, DB 마이그레이션·ORM, 배포·인프라(`k8s/`·워크플로·Dockerfile·`.env.example`),
  훅·관문(`.claude/scripts`·`githooks`·`settings.json`). 목록은 `codex_gate.py`의 `RISKY_PATHS`. 그 밖(일반 코드·문서·CLAUDE.md·규칙 문서)은 검증·CI만 보고 머지한다.
- `codex_gate.py`가 훅으로 이 절차를 강제한다. 선행 작업 PR은 사용자가 완료를 확인해 준 뒤에만 `codex_gate.py confirm-prereq <번호>`로 푼다.
- **커밋 메시지**: Conventional Commits(`feat:`·`fix:`·`docs:`·`refactor:`), 제목 50자 이내, 한국어. 예: `feat: 사용자 로그인 기능 추가`.

## 7. 명령어와 테스트

세 스택이 한 저장소에 있으므로 **어느 디렉터리에서 실행하는지**가 중요하다.

```bash
# 프론트엔드 (suvis/) — pnpm, npm 아님. 테스트 코드는 없고 검증은 type-check·lint
pnpm dev | pnpm build | pnpm lint | pnpm type-check | pnpm format

# 백엔드 (suvisdev/)
python main.py                               # uvicorn 127.0.0.1:8000, reload
pytest -m "not gpu and not ollama"           # 로컬 표준(CI와 같은 조건)
alembic upgrade head | alembic history
PYTHONPATH="$PWD:$PWD/apps" lint-imports     # 클린 아키텍처 의존 규칙
python scripts/check_env_drift.py            # .env.example 키가 .env에 다 있는지

# 인프라 (루트) — 상세 k8s/README.md, _docs/OPERATIONS.md
./k8s/deploy.sh --external-db [--build]
kubectl -n suvisdev get pods
```

## 8. 하네스 (`.claude/`)

- 훅이 막거나 알리면 그 안내를 따른다. 스킬 라우터가 첫 수정·커밋을 거부하면 **스킬을 읽고 같은 도구를 다시 호출한다** — 다시 하지 않으면 파일이 생기지 않는다(12-10).
- 스킬 연결 규칙은 `.claude/skill-routes.json`만 고친다. pstack 세션 강제 진입은 `~/.claude/pstack-models.md`의 `session hook: off`로 끈다.
- 경로가 한정되는 규칙은 이 파일이 아니라 `.claude/rules/`에 둔다. `paths:` frontmatter 필수, 저장소에서 실측한 관례만 적는다.
- 세션 간 메모리는 홈 `~/.claude/projects/-home-suteagy-projects-suvisdev/memory/` 하나만 쓴다(사실 하나당 파일 하나). CLAUDE.md에 있는 것은 메모리에 두지 않는다.
