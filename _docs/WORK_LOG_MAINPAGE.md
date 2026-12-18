# 작업 일지 — 도메인 메인페이지 워크로드

날짜별로 그날 한 작업·수정·오류·데이터를 기록한다. **최신 날짜가 맨 위**로
오게 추가한다(새 항목은 이 안내 바로 아래에 삽입). 요약용 재개 메모는
`SUVIS_ADMIN_MULTIAGENT_PROGRESS.md`(현재 상태·다음 할 일)를 따로 쓰고,
이 파일은 **그날그날 실제로 있었던 일의 상세 기록**(무엇을 왜 했는지,
어디서 막혔는지, 데이터가 어떻게 바뀌었는지)에 집중한다.

**항목 템플릿**:
```
## YYYY-MM-DD

### 작업 내용
- 무엇을 했는지, 왜 했는지(계기)

### 수정/구현
- 만들거나 고친 파일·코드, 핵심 변경점

### 오류·막힌 점
- 무슨 에러가 났는지, 원인, 어떻게 해결했는지(해결 안 됐으면 그것도 기록)

### 데이터
- 데이터셋 출처·규모·라벨 변경 등

### 산출물
- 커밋 해시, 문서 갱신 위치 등
```

---

## 2026-12-18(4) — 어드민 오류 집계에 쿠모니지 Sentry 프로젝트 추가

### 작업 내용
- 쿠모니지 세션 요청(사용자 승인, 쿠모니지 #169로 Sentry 붙임): `/admin/errors`가 쿠모니지 프로젝트(4512620112904272)도 센다.
  쿠모니지는 ADR-0053처럼 따로 두고 DSN은 합치지 않는다 — 허브는 읽기만.

### 수정/구현
- `admin_errors_router.py`: 기존 조회 뒤에 쿠모니지 프로젝트를 `count()`만 한 번 더 조회해 `service="kumoniji"` 한 줄로 붙임
  (쿠모니지 이벤트엔 service 태그가 없음). 0건이면 줄 없음. Sentry 화면 링크도 두 프로젝트를 같이 연다.
- 테스트: 쿠모니지 조회 인자·줄 추가, 0건이면 줄 없음.

### 오류·막힌 점
- 없음. 디스코드 경보·진단팀·코드팀 봇이 쿠모니지 오류를 보게 하는 일은 mova 시험 뒤에 붙이기로 한 일과 같이 한다(아직 안 함).

### 산출물
- 기존 읽기 토큰으로 실제 조회: 쿠모니지 미해결 3건(연결 시험 이벤트) — 새 키 불필요. pytest 5/5, ruff 통과.

## 2026-12-18(3) — news: 빅테크 기존 AI 제품의 새 기능은 보낸다 (사용자 규칙)

### 작업 내용
- 사용자 "우선 보내줘": 빅테크·주요 연구소가 이미 있는 AI 제품에 새 기능을 더한 기사(뮤즈 윈도우 앱, 클로드 코드 음성 등)는 아침 메일에 넣는다.
- 정답셋 7줄을 보냄으로 고쳤다: 두 판정자가 함께 뺐던 g222·g226·g320·g371, 판정이 갈렸던 g171·g227·g344(needs_review 해제 → 남은 확인 11줄).
  요금제·사용 한도 변경(g122·g141 ChatGPT 사용 한도 공유)과 오류 수정(g215 안티그래비티)은 새 기능이 아니라 그대로 뺌.

### 수정/구현
- 지시문 v4 시도: "주요 연구소·빅테크가 새 모델이나 에이전트 제품을 처음 공개한 글" 뒤에 "이미 있는 AI 제품에 새 기능을 더한 글"을 더하고
  요금·한도·오류 수정은 아니라고 적음 → **채택 안 함, v3 유지.**
  - 같은 정답셋(323줄, 확인 대기 11줄 제외) v3 → v4: 보냄 101/121 → 103/121, 뺌 143/164 → 135/164, 불필요 23/26 → 21/26.
  - 고친 3건(g34 삼성 로봇, g166 네이버 버드, g296 제미나이 티타늄)보다 깬 10건이 많다: 중소기업 제품 출시·교육 과정·Show HN을 new_tech로 보냄.
    목표였던 놓친 3건(g171 뮤즈 카카오페이, g227 제미나이 컴퓨터 유즈, g320 클로드로 로그인)은 v4에서도 industry로 놓침.
  - v3는 7줄 중 4줄을 이미 보낸다. 같은 v3 두 번의 차이는 불필요 22/26 대 23/26으로 1줄 — 10줄 차이는 흔들림이 아니다.
- 퓨샷(12-18 오전)에 이어 지시문 한 줄도 7.8B에서 경계를 넓게 옮긴다. 남은 3건은 지시문으로 좁게 못 고친다.

- 남은 확인 11줄은 사용자가 "Codex 쪽으로" 정함 → 보냄 7(g121·g139 CVS 건강정보 AI 학습, g123·g140 SDK 바이너리 크기, g152 AI 시대 보안 전략,
  g239 Brex Daybreak, g279 GPU 온수기), 뺌 4(g105 구글 리서치 회고, g305 KT·구글 협력, g317 Claude 수학 정리, g337 에이전트 브라우저). 확인 대기 0줄.
  - 334줄 전부 채점(v3): 보냄 101/128, 뺌 146/168, 불필요 23/26, ok 9/12. 11줄 중 모델은 3줄만 맞힘 — 모델 판정은 Claude 쪽과 10/11 같다.
    Codex 기준이 더 넓게 보내는 쪽이라 보냄 점수가 0.83 → 0.79로 내려간 것은 모델이 바뀐 게 아니라 라벨이 바뀐 것.

### 데이터
- `digest_gold.jsonl` 7줄 라벨 변경(why 끝에 규칙 출처).
- 같은 날 11줄 Codex 판정으로 확정(why 끝에 출처).

### 산출물
- 정답셋 라벨, STATE, 이 기록.

## 2026-12-18(2) — news 정답셋 38 → 320줄 (하루치 후보 전체, 두 판정자)

### 작업 내용
- 사용자 "3"(정답셋부터 늘리기). 38줄은 모델 오류를 골라 담은 것이라 작아서, 퓨샷처럼 정답셋에서만 좋아지고 실제로는 나빠지는 시도를 못 가렸다.
- 12-16·17 메일 후보 296건 **전체**(골라 담지 않음)를 Claude 하위 에이전트와 Codex(`exec -s read-only`)가 따로 판정.
  기준 문서 = 운영 분류 지시문 + 기존 정답셋 38줄의 판정·이유. 두 판정자는 서로의 답과 모델 출력을 보지 않음.
- 일치 282건(95%) → 정답(보냄 114·안 보냄 168, kind `send`·`skip`), 불일치 14건 → `needs_review`(사용자 확인 전 점수 제외).
  불일치 예: 구글 리서치 연말 회고, Go 바이너리 SDK 크기, CVS 앱 광고, 맥용 제미나이 컴퓨터 유즈, KT 스튜디오지니.

### 데이터
- 운영 분류기(지시문 v3, 7.8B) 기준선 — 2회 같은 결과(temperature 0): 보낼 글 97/114(0.85), 뺄 글 145/168(0.86), 기존 ok 9/12·unneeded 22/26 그대로.
- 놓친 보낼 글 17건: other 11(Gemini Decision 2·Gemini Titanium·Simon Willison 에이전트 샌드박스·Latent Space 영상 등 영어 커뮤니티·해설),
  industry 6(네이버 버드·카카오 에이전트·제미나이 티타늄 기사 — 빅테크 첫 공개 규칙을 못 따름).
- 잘못 보낸 글 23건: 21건이 tech — AI 제품 기능 추가(뮤즈 윈도우 앱·닷츠 이메일·클로드 코드 음성), 소문·업계 동향, AI 무관 개발 글(ZRuby·러스트 크로미움).
- 판정자도 7.8B와 같은 곳에서 갈린다(빅테크의 기존 AI 제품 기능 추가가 tech인지) — 학습 데이터를 만들기 전에 이 규칙부터 사용자와 정하면 좋다.

## 2026-12-18 — news 분류기 퓨샷 시도: 순서 편향으로 채택 안 함

### 작업 내용
- 사용자 "추천순으로 진행"(1순위: 분류기 놓친 3건 g34~36). 지시문 뒤에 퓨샷 예시 6개(user/assistant 쌍)를 붙여 봄.
  예시는 정답셋(12-14·15)과 안 겹치게 12-10 이전 실제 후보에서 고름: SKT NPU 도입(industry·bigtech), 앤트로픽 사전학습 안전 연구(tech),
  클로드 듀엣 출시(tech), 네이버클라우드 MOU·가트너 전망(industry·none), Neovim(other).
- 정답셋 밖 확인: 운영 DB(읽기 전용)에서 12-16 후보 149건·12-17 후보 147건을 뽑아 옛(main)·새 지시문 둘 다 돌려 갈린 글을 직접 봄.

### 오류·막힌 점
- 1판(마지막 예시 = Neovim other): 정답셋 보낼 글 10/12(g34·g35 고침, g30 DeepSeek 새 모델을 other로 놓침), 빼야 할 글 23/26.
  그러나 정답셋 밖에서 갈린 글 30건(12-16)·18건(12-17)이 대부분 나빠짐 — iOS 제로데이·NIST P-256·CI 속도·TV 펌웨어 같은 AI 무관 글을 보내고,
  Gemini 4 과학·DeepSeek Flash·Gemini Titanium·HF 논문 같은 AI 글을 other로 뺌.
- 2판(순서만 바꿔 마지막 = tech 예시): 정답셋 12/12지만 빼야 할 글 9/26, 정답셋 밖 보냄 62→108(12-16)·58→92(12-17).
- 결론: 7.8B는 예시의 판단 기준이 아니라 **마지막 예시의 라벨**을 따라 간다(순서만 바꿔 보냄 수가 거의 두 배). 퓨샷은 채택하지 않고 코드는 되돌림.
  공용 7.8B라 news만 따로 학습시킬 수도 없음 — 남은 길은 사용자 결정(아래 STATE).

### 데이터
- 후보 추출·결과 JSON은 세션 스크래치(저장소에 안 넣음). 측정은 exp_queue 081~088(gpu).

## 2026-12-17(밤 11) — Ollama 메모리 상한 3,128회의 원인: 평가 스크립트가 공용 7.8B를 2분 뒤 내림

### 작업 내용
- 4번 캐시 측정 중 본 것: Ollama 서비스(cgroup `MemoryMax=9G`)가 상한에 3,128번 닿음(`memory.events max`, 강제 종료 0).
- 측정: 90초 지켜봐도 상한 0회·파일 캐시 재읽기 0 → 평소 부족이 아니라 **모델을 다시 올릴 때만** 몰림
  (7.8B GGUF 4.9GB를 읽으며 파일 캐시가 cgroup 안에서 차서 회수; 재시작 뒤 누적 `workingset_refault_file` 약 12GB).
- 다시 올린 때: 12-17 13:07·18:30(18:30 첫 응답 50초), 12-15~16에도 낮에 4번. 직전 요청은 모두 127.0.0.1의 `/api/chat` —
  파드 밖에서 돈 평가 스크립트(뉴스 정답셋 등)다. 파드에는 `OLLAMA_KEEP_ALIVE=-1m`이 있지만 밖에는 없어 코드 기본값 `"2m"`가 실려 가고,
  Ollama는 요청의 keep_alive로 이미 올라 있는 공용 모델의 상주 시간까지 덮어써 2분 뒤 내린다(12-10에 같은 위험을 주석으로 남겼으나 기본값은 그대로였음).
- 고침: keep_alive 기본값 네 곳을 모두 상주(`-1m`)로 — news `host_memory.KEEP_ALIVE`(2m), `core/lol/ollama_client`(30m),
  ontology 임베딩(30m)·홈 AI exaone(5m). 운영 값은 원래 -1m이라 운영 동작은 그대로, 밖에서 도는 스크립트만 달라진다.
- 남은 것(사용자 선택): Ollama 서버 기본값도 5분(`OLLAMA_KEEP_ALIVE` 미설정) — keep_alive 없이 보내는 요청(curl 시험 등)은 여전히 5분 뒤 내린다.
  `/etc/systemd/system/ollama.service.d/`에 `Environment="OLLAMA_KEEP_ALIVE=-1"`을 넣으면 막힌다(sudo 필요).
- 검증: news·ontology·core 346 통과, ruff.

## 2026-12-17(밤 10) — 영상 자막: 유튜브가 노트북 IP를 막음 → 주기당 3건·막히면 다음에

### 작업 내용
- 배포 확인 중 발견: #481 배포 뒤 첫 수집에서 영상 28건을 한 주기에 모두 자막 요청 → 유튜브가 노트북 IP를 막음(`IpBlocked`, 백엔드 로그·노트북에서 재현).
  막힌 27건은 "자막 없음"과 똑같이 설명글 요약으로 넘어가 저장됨 — 인사이트가 아니라 영상 소개 2~3문장.
- 원인: 어댑터가 모든 실패를 None(자막 없음)으로 돌려, "영상에 자막이 없다"와 "지금 못 받는다"를 가르지 못함. 그리고 요청 속도 제한이 없었음.
- 고침:
  - 어댑터: 자막 없음(NoTranscriptFound·TranscriptsDisabled·VideoUnavailable·VideoUnplayable·AgeRestricted·InvalidVideoId)만 None,
    막힘·네트워크·시간 초과는 `TranscriptUnavailableError`.
  - 요약 주기: 자막은 주기당 3건(`TRANSCRIPTS_PER_RUN`), 막히면 그 주기엔 더 요청하지 않고 영상은 실패로 세지 않은 채 다음 주기로.
    하루(`TRANSCRIPT_WAIT`) 넘게 못 받은 영상은 설명글로 요약해 메일에서 영영 빠지지 않게.
- 사용자 승인 뒤 운영 DB에서 설명글 요약 영상 17건의 요약을 비움(처음 27건으로 셌으나 10건은 막히기 전에 자막 인사이트를 받았음).
  백업 `~/backups/video_summary_reset_20261217/rows.csv`, 지울 행이 정확히 17건이 아니면 취소되게 한 트랜잭션. 이제 영상 28건 = 인사이트 10·대기 18 — 막힘이 풀리면 주기당 3건씩 다시 만든다.
- 검증: news 231 통과(새 테스트: 자막 없음/막힘 구분, 주기당 3건, 막힘 뒤 요청 중단·하루 지난 영상 설명글), ruff·import-linter·mypy strict.

## 2026-12-17(밤 9) — news 아침 메일 분류 지시문 개선 (정답셋으로 측정)

### 작업 내용
- 사용자 "1번 진행"(SPEC news 다음 목표). 분류 지시문(`ollama_article_classifier.py` SYSTEM_PROMPT)만 바꿈 — 공용 7.8B라 학습 대신 지시문.
  - "먼저 AI가 글의 중심인지 본다"(AI = 머신러닝·LLM·생성 모델·에이전트·AI 도구와 인프라), 아니면 기술 글이어도 other.
  - industry에 채용·사업 수주·기업 간 협력·장애·전망, tech에 모델 안전성·정렬 실험 결과.
  - 12-17 Claude·Codex 합의 출시 규칙(작동 방식·성능이면 tech, 기능 목록·범위·경쟁 구도뿐이면 industry, 빅테크·연구소 새 모델·에이전트 첫 공개는 tech).
  - bigtech·korea_global: 공공·중소기업 수주, 협력, 협의체 합류, 지역 예산은 해당 안 함.
- 정답셋 38줄(운영 7.8B, 2회 같은 결과): 보낼 글 10/12 → 9/12, 빼야 할 글 11/26 → **22/26**.
  - 아직 틀림: g34 삼성 로봇 실증(bigtech를 놓침, 기존엔 맞음), g35 Anthropic 안전성 보고서(other), g36 제미나이 에이전트(industry),
    빼야 할 g07·g12·g16·g44.
- 정답셋 밖 확인(지시문을 정답셋에 맞춘 효과를 가르려고): 12-16 하루 메일 후보 149건을 옛·새 지시문으로 → 보냄 83 → 63, 갈린 20건 모두 "안 보냄"으로.
  내 판단으로 맞게 뺀 것 약 15건(Rust 포매터·메모리 할당기·CI 속도·datasette 릴리스·Go 바이너리 크기 등), 아쉬운 것 약 5건
  (커뮤니티의 Gemini Decision 2 — 같은 글의 연구소 원문은 보냄, 영상의학 AI 실패율 연구, Ollama rc 릴리스, AMD GPU CUDA 런타임, HF 메모 시리즈).
  2차 판정자 없이 내 판단만임.
- 1차 시도(AI 판단을 "AI·머신러닝"으로 좁게, focus "애매하면 none")는 빼야 할 글 21/26이었지만 네이버 에이전트 '버드'·Gemini Decision 2까지 뺐다 → 넓힘.

### 오류·막힌 점
- 7.8B 지시문만으로는 g34~36이 안 잡힘 — 다음은 틀린 줄을 모아 few-shot 또는 학습 데이터로. 정답셋이 38줄로 작아 지시문을 더 맞추면 과적합 위험.
## 2026-12-17(밤 8) — news 영상·팟캐스트 인사이트 (12-09 요청, 미구현이었음)

### 작업 내용
- 사용자 "예전에 뉴스 관련 이것저것 더 추가해달라고 했던 것 진행 안 된 것 같다" — 12-09 요청(유튜브·팟캐스트, 자막 요약 인사이트, AI·테크, 아침 메일 칸)이
  채널 목록을 못 받아 멈춰 있었다. 기본 채널로 만들고 목록은 `latest_feeds.json`에서 바꿀 수 있게 함.
- 채널 12곳(유튜브 채널 RSS, 키 없음): Two Minute Papers, Andrej Karpathy, Yannic Kilcher, AI Explained, Dwarkesh Patel, Latent Space,
  Machine Learning Street Talk, No Priors, Practical AI, 테디노트, 조코딩, 안될공학. 팟캐스트는 유튜브에 전편을 올리는 것(Latent Space·Dwarkesh·
  No Priors·MLST·Practical AI)으로 받음 — 오디오 전용 RSS는 자막 주소를 둘 칸이 없어(DB 칸 추가 = 마이그레이션) 뺌.
- 새 묶음 `video`(AI 섹션 "영상·팟캐스트", 배지 판정 안 함). 쇼츠는 건너뜀(MLST 15/15·Dwarkesh 14/15가 쇼츠), 채널당 최신 3건.
- 인사이트: 요약 주기에서 영상이면 자막(`youtube-transcript-api`, ko→en)을 받아 7.8B로 핵심 3~5줄("· ")을 `summary_ko`에 저장.
  긴 자막은 2,500단어씩 메모 → 합치기, 최대 6조각(넘으면 앞 약 15,000단어만 — `ponytail:` 주석). 자막이 없으면 설명글을 보통 글처럼 요약.
  자막은 저장·노출하지 않는다(풀이기가 원문을 읽는 것과 같은 원칙). DB 마이그레이션·환경 변수 없음.
- 아침 메일: 영상은 분류하지 않고 기술 소식 뒤 "영상·팟캐스트" 칸(최대 5건). 기술 소식이 없어도 영상이 있으면 보냄.
- 실제 호출 1건(운영 7.8B): Two Minute Papers 자막 1,209단어 1.4초, 인사이트 8.1초, 5줄 정상.

### 오류·막힌 점
- 긴 자막(여러 조각) 경로는 실제 모델로 안 돌림(가짜 전송 테스트만). 첫 수집 뒤 영상 최대 36건이 밀려 요약 주기가 길어질 수 있음 — 다음 메일에서 확인.
- 화면 캡처 안 함(요약 칸에 줄바꿈 클래스 하나, 탭은 `/sections`에서 자동). 배포 뒤 news.suvisdev.cloud에서 확인할 것.

## 2026-12-17(밤 7) — 테스트·중복 계정 정리(운영 DB, 사용자 승인)

### 작업 내용
- 지운 계정 3개: `hisoyeon04@gmail.com`(id 2, 같은 사람의 Google 계정 id 9와 중복·자료 없음), `debug401`(id 8, 테스트·게임 점수 2건 함께 삭제),
  `ssuivsdev_d2cf3c`(id 14, 오타 가입·자료 없음). 남긴 것: `hisoyeon04_google`(게임 17건·Google 연결), `play-review`(길들 Play 심사용).
- 백업 먼저: `~/backups/user_cleanup_20261217/`(전체 `pg_dump -Fc` 133MB·77개 표, 지운 행 CSV; 비밀번호 해시가 있어 폴더 700·파일 600).
- 한 트랜잭션에서 id와 username을 함께 걸고 정확히 3건이 아니면 되돌리게 지움. 남은 계정 8개, 방문 기록·접속 기록에 남은 행 0.


## 2026-12-17(밤 6) — 실제 어드민 화면 보고 고친 것

### 작업 내용
- 사용자가 실제 로그인 화면 6장을 보내 줌. 고친 것:
  - 홈 "챗봇 LLM 경로": mova 추천이 "집컴 GPU · lora-server"로 나옴 — lora-server는 11-08부터 노트북. 질문 이해 예비 문구 "집컴 CPU"도 → "노트북 GPU 응답 없음".
  - 방문자 차트: 방문이 없는 날(12/13·12/14)이 가로축에서 빠짐 → 인터랙터가 7일을 0으로 채움.
    봇 선(~30)이 실방문(1~2)을 바닥에 눌러 읽을 수 없음 → 차트는 실방문만(봇은 위 타일에 있음).
- 확인만 한 것: 방문 기록 탭 계정 8줄/가입 11명은 스크롤 상자(max-h-72), "jst0432·susu"와 "jst0432_naver·진수택"은 다른 계정(DB 일치).

### 검증
- viewer·analytics pytest 120 passed(7일 채우기 시험 추가), tsc·eslint 통과, 방문자 차트 미리보기 캡처(0인 날 포함 7일, 선 하나).


## 2026-12-17(밤 5) — 앱 오류 수는 미해결만

### 작업 내용
- 첫 실측 6건은 모두 12-16 것: Sentry 훈련 오류 3건(훈련 코드는 #463로 지움)과 초성 게임 `exclude` 오류 2종(#459·d7cd03ee로 고침,
  운영에 `²`·14자리 숫자·문자를 넣어도 200 확인). 이미 고친 오류가 24시간 동안 카드에 주황으로 남아, 요청에 `query=is:unresolved`를 붙였다.
  고친 오류는 Sentry에서 Resolve 하면 카드에서 바로 빠진다(토큰은 읽기 전용이라 Resolve는 사람이).

### 검증
- 실제 API: `is:unresolved` 200(지금은 세 이슈 모두 미해결이라 결과 같음). viewer pytest 통과.


## 2026-12-17(밤 4) — 어드민 정리 4단계: 앱별 오류 수(Sentry)

### 작업 내용
- `GET /viewer/admin/errors`(관리자): Sentry Discover `events` API로 최근 24시간 오류를 `service` 태그(mova·news·home-ai·backend)별로 센다.
  조직·지역·프로젝트는 `SENTRY_DSN`(`o<조직>.ingest.de.sentry.io/<프로젝트>`)에서 읽어 새 값은 읽기 토큰 `SENTRY_AUTH_TOKEN` 하나뿐.
- 홈 "확인할 것"에 "앱 오류(24시간)" 줄 — 오류가 있으면 서비스별 건수와 Sentry 이슈 목록 링크. 토큰이 없으면 줄이 안 보인다.
- 사용자 선행: Sentry에서 org:read 토큰을 만들어(Codex 지적·공식 문서 확인: events API 최소 권한은 org:read, event:read로는 403) `.env`와 백엔드 Secret에 넣기 — 그 전에는 머지 보류.

### 검증
- viewer pytest 76 passed(새 4개, 가짜 Sentry로 주소·토큰·집계 확인). de.sentry.io events API가 토큰 없이 401(주소 맞음).
- tsc·eslint 통과.
- 실제 토큰(사용자, Organization·Issue & Event Read)으로 확인: 문서의 `tag[service, string]`은 errors 데이터셋에서 400("Invalid characters"),
  `tags[service]`가 맞음 → 바꿈. 최근 24시간 mova 5건·home-ai 1건 읽힘. 이슈 링크는 지역 주소(de.sentry.io/organizations/..)가 404라 sentry.io로.


## 2026-12-17(밤 3) — 어드민 다듬기: 남은 빈틈

### 작업 내용
- 밤 작업 이름을 운영 에이전트 한 곳(`TIMER_UNITS` 사전, 응답의 `label`)에만 둔다 — 프론트 카드·news 메일의 복사본 삭제.
- 홈 카드: 켠 직후 "아직 안 돎"은 경고가 아니라 회색(정해진 시각에 돈다), 문제(빨강·주황)를 맨 위로 정렬,
  다른 저장소 보안 점검 결과(문제 N건·하루 반 넘게 없음) 줄 추가 — 타이머 "성공"은 점검이 돌았다는 뜻일 뿐이라.
- 프로젝트 지표 탭: 실제로 보고를 보낸 프로젝트만(지금 kumoniji 하나) — 홈 AI·mova·arda 빈 화면과 낡은 "머지되면 붙습니다" 문구 제거.
- 방문자 탭 "누적" 숫자 제거(행동으로 이어지지 않는 숫자). 어드민 파일 4개 prettier 정리.

### 검증
- ops-agent 48 passed, news 152 passed, tsc·eslint·prettier 통과.
- 화면 캡처: 임시 미리보기 라우트 + 가짜 fetch + 윈도우 헤드리스 크롬(1280·500px). 카드 정렬·색·링크, 프로젝트 탭, 방문자 타일 4개 확인.
  프로젝트 차트가 비어 보인 건 캡처 시간 문제(애니메이션 끄고 찍으면 선이 나옴, 원래 코드로 되돌림). WSL 헤드리스 셸은 libasound 없어 못 씀.
- 못 한 것: 실제 관리자 로그인 화면, 실패가 들어간 실제 아침 메일.


## 2026-12-17(밤) — 어드민 정리 3단계: 밤 작업 실패를 아침 메일로

### 작업 내용
- 아침 메일 맨 위에 "확인할 것": 운영 에이전트 `/status`의 `timers`에서 마지막 실행이 실패한 밤 작업(또는 상태를 못 읽음)을 적는다.
  news 앱은 viewer를 못 가져다 써서(스타 구조) `NightJobsPort`·`OpsAgentNightJobs`로 같은 에이전트·토큰(`OPS_AGENT_URL`·`OPS_AGENT_TOKEN`)을 따로 부른다.
- 소식이 없는 날도 실패가 있으면 메일을 보낸다(제목 "소식 없음"). 에이전트가 응답하지 않으면 "밤 작업 결과를 읽지 못함" 한 줄.
- 26시간 넘게 안 돎은 메일에 넣지 않았다 — 서버가 평소 꺼져 있어(12-15) 켤 때마다 경고가 된다. 어드민 홈 카드에서만 본다.

### 검증
- news pytest 152 passed(새 4개), 운영 에이전트에 새 어댑터로 붙어 실패 0건 읽음.


## 2026-12-17(저녁) — 어드민 정리 2단계: 홈 "확인할 것"

### 작업 내용
- 자료 조사 기준(홈은 "지금 문제 있나"만, 배치는 마지막 실행 결과·시각, 할 일로 이어지는 것만)에 따라 홈 맨 위에 "확인할 것" 카드.
  - 밤 작업: ops-agent `/status`에 `timers` 추가 — 노트북 user 타이머 5개(야간 백필·DB 백업·문서 맞춤·쿠모니지 백업·보안 점검)의
    `systemctl --user show --timestamp=unix` 결과. 실패, 26시간 넘게 안 돎, 켜진 뒤 안 돎을 경고로.
  - 아침 메일: news `GET /api/v1/news/admin/digest/status`(관리자) — Redis 장부를 읽기만(`DigestLedgerPort.day_status`). 메일의 날은 `digest_day`(어제 소식).
  - 용어 사전: 승인 대기 건수, 누르면 용어 사전으로.
- 안 한 것: 앱별 오류율(Sentry 조회 필요), 실패를 아침 메일에 붙이기 — 다음 단계.

### 검증
- ops-agent pytest 47 passed(새 3개), 실제 유닛 5개 읽기 정상. news pytest 148 passed(새 3개), 실제 Redis에서 12-16 소식 메일 `sent` 읽음.
- tsc·eslint 통과, 새 파일 prettier 통과. 못 한 것: 어드민 화면 캡처(관리자 로그인 필요).


## 2026-12-17(오후) — 어드민 수집기·크롤링 통계 제거

### 작업 내용
- 수집기는 실제로 돌지 않았다: 결과 폴더(`apps/ontology/resources/crawled`)에 07-28 파일 1개, 백엔드 7일 로그에 기록 없음, 클러스터에 예약 실행 없음.
  news·mova 수집은 별도 경로라 무관. 사용자 "지우고 2단계 들어가자".
- 제거: 어드민 수집기(크롤러·스크래퍼)·통계 › 크롤링 화면, 프론트 `/api/harvester/*` 프록시와 `lib/harvester-api.ts`, 백엔드 `ontology/harvester` HTTP 라우터·스키마,
  라우터만 쓰던 조립 함수 6개. 그 결과 고아가 된 모듈을 반복해 찾아(이전·이후 비교 스크립트) 10개와 그 테스트 3개·가짜 1개를 지움
  (임의 URL 수집, 자연어 명령 해석, robots 확인, 페이지 추출기와 그 포트·DTO).
- 남김: `scripts/harvester_cli.py`와 사이트 스크래퍼·정기 크롤 조립(`build_crawl_schedule_use_case`) — CLI와 mova 수집 반영 스크립트가 쓴다.

### 검증
- tsc·eslint 통과, 백엔드 ruff·import-linter(7 유지) 통과, 전체 pytest 1197 passed·12 skipped, 앱 라우트에 harvester 없음, `harvester_cli.py --help` 정상.


## 2026-12-17 — 어드민 정리 1단계: 가짜 화면 제거

### 작업 내용
- 사용자 "어드민 쓸모없는 것 정하고, 논문·전문가 방식대로 바꿔줘" → 하위 에이전트 둘로 어드민 전수 조사·자료 조사.
  자료(NN/g 대시보드, Google SRE 모니터링 장, Prometheus 알림 지침, Grafana 모범 사례, Ries 허영 지표): 홈은 "지금 문제 있나"만, 배치는 마지막 성공 시각,
  할 일 없는 숫자는 빼고, 목적 없는 화면은 지운다.
- 조사 결과 진짜 데이터가 없는 화면: 설정(저장 흉내), 캘린더(하드코딩 일정), 앱 관리(가짜 목록·가짜 "오류"), 에이전트(백엔드도 mock, 재시작하면 초기화), 통계 개요(무작위 차트),
  홈 숫자 카드·최근 활동·에이전트 그리드(고정값). 사용자 "1단계부터 차근차근" → 모두 제거, `viewer/admin/agents` mock 라우터도 제거.
- 메뉴 선택 표시가 하위 경로(통계·수집기)에서 꺼지던 버그: `pathname === href` → 홈만 정확히, 나머지는 `startsWith`. 통계 첫 탭은 방문자로.
- 계획과 다른 점: 홈 숫자 카드를 진짜 값(회원 수 등)으로 바꾸려다, 자료의 "할 일 없는 숫자는 홈에 두지 않는다"에 따라 빼기만 함(2단계에서 상태 화면으로 채움).

### 검증
- `tsc --noEmit`·eslint(app/admin) 통과(노트북 pnpm은 corepack 오류라 node_modules/.bin 직접), 백엔드 ruff·`pytest apps/viewer` 72 passed, 앱 라우트에 `/viewer/admin/agents` 없음.
- 못 한 것: 어드민 화면 캡처(관리자 로그인 필요) — Vercel 미리보기 또는 운영에서 사용자 확인.

## 2026-12-17 — news 정답셋 라벨 확정(Codex 의논)

### 작업 내용
- 사용자 "2번은 코덱스랑 의논해서 정해줘". `needs_review` 6줄과 알비서 쌍을 Codex(`codex exec -s read-only`)에 내 판정을 숨긴 채 같은 자료로 물음.
- 1차: 4건 일치 — 검증원·AIT(g15)·화웨이 전망(g16)·'모두의 AI'(g17) 안 보냄, 앤트로픽 안전성 보고서(g35) 보냄.
  갈린 3건(HPE g18·제미나이 에이전트 g36·알비서)은 모두 "기능 목록 + 출시 범위" 기사인데 둘 다 서로 다르게 판정 → 경계 규칙을 제안해 2차 의논.
- 합의 규칙: 출시 기사는 작동 방식·성능을 설명하면 tech, 기능 목록·출시 범위·경쟁 구도뿐이면 industry. 단 주요 연구소·빅테크의 새 모델·에이전트 첫 공개는 tech.
  → HPE 안 보냄, 제미나이 에이전트 보냄, 알비서(197290·201828) industry로 안 보냄(g43·g44 추가). 규칙은 각 줄 `why`에 남김(분류기 지시문에는 아직 안 넣음).

### 검증
- `eval_news_gold.py --task classify`(운영 7.8B, 38줄): 보낼 글 10/12(g35 other·g36 industry로 놓침), 불필요한 글 11/26 거름.


## 2026-12-17 — 문서 맞춤 에이전트가 셸 명령에 막히던 것

### 작업 내용
- 12-14 portfolio 실패: 에이전트가 처음에 `&&`로 이은 Bash 명령을 썼고, 헤드리스라 승인할 사람이 없어 막힌 뒤 `news.md`·`portfolio.md`를 못 읽고 `결과: 건너뜀`.
  같은 날 resume도 같은 이유로 `_docs`를 안 열었다. 원인은 공통 지시문이 "허용되지 않은 명령은 쓰지 않는다"로만 적혀 무엇이 허용인지 몰랐던 것.
- `k8s/docsync/prompts/common.md`에 쓸 수 있는 도구(Read·Glob·Grep·Edit·Write, 대상에 따라 `git status`)와 셸 대신 쓸 도구를 적음.

### 검증
- 같은 권한(`--allowedTools Read,Glob,Grep,Edit,Write`, `--setting-sources user`)으로 sonnet 헤드리스에 새 지시문 + 시험 과제: 도구 호출은 Grep·Glob뿐, Bash 시도 없음, `결과: 완료`.
  (덤으로 본 것: 그 에이전트가 decisions 파일 수를 57이라 했으나 실제 43 — 숫자를 직접 세게 하지 않는 지금 구조(실측 값은 스크립트가 줌)가 맞다.)

## 2026-12-17 — Sentry 훈련 코드 제거·에디터 평점 조사

### 작업 내용
- 사용자 "훈련 끝난 듯" → 임시 훈련 미들웨어(`shared/sentry_drill.py`와 테스트, `main.py` 두 줄, `.env.example` 두 줄)를 지웠다.
  파드 env `SENTRY_DRILL_TOKEN`은 `kubectl set env ... SENTRY_DRILL_TOKEN-`로 먼저 뺐다(Secret이 아니라 배포에 직접 넣은 값이었다).
- 사용자 "평점은 그대로, 리뷰 2개 중 하나가 0.5면 조사해서 악의적이면 비공개". 운영 DB 조회(읽기만): 별점 남긴 사용자는 2명뿐이고
  1점 이하 9건은 전부 AI `Mova 에디터`(user 11)였다. 영화와 무관한 기사로 쓴 리뷰에 0.5~1점을 줬고, 그 값이 `movies.rating`을
  덮어써 「듄: 파트 2」(TMDB 8,468표)가 0.5로 보인다. 악의적 사용자는 없어 비공개 처리는 안 했고, 처리 방법은 사용자 결정 대기.
- 아침 문서 맞춤 PR #462 확인 뒤 머지. mova `origin_country` 백필은 사용자가 실행했다.

### 검증
- 이미지 `pytest shared` 31 passed·6 skipped, `import main` 성공, ruff 통과. 파드 env에서 DRILL 없음 확인, 재기동 뒤 `/mova/rankings/hot` 200.

## 2026-12-16(밤 2) — main 보호 규칙과 머지 방식

### 작업 내용
- 사용자가 main 규칙 "main 보호"를 켰다(PR·승인 1·코드 담당 리뷰·마지막 푸시 승인, 관리자 예외). #459는 마지막 커밋을 Claude가
  사용자 계정으로 푸시해 사용자 승인이 세지지 않아 `--admin`으로 머지했다.
- 사용자 결정(b): 규칙은 그대로 두고 Claude PR은 `gh pr merge <n> --merge --admin --match-head-commit <SHA>`. CLAUDE.md §6과 관문 안내 문구를 맞춤.
  봇(autofix) PR은 사용자가 승인·머지한다.
- BFF_SHARED_SECRET을 `.env`·Vercel에 넣고 백엔드 재시작(deploy.sh는 Secret만 갱신하고 파드를 다시 띄우지 않아 `rollout restart`가 필요했다).

### 검증
- 운영 파드에서 `client_ip`: 맞는 비밀값만 전달 IP를 쓰고, 틀리거나 없으면 Cloudflare IP(확인).


## 2026-12-16(밤) — Sentry 자동 수리 워크플로(ADR-0056)

### 작업 내용
- 사용자 요청 문서대로 `.github/workflows/sentry-autofix.yml`(workflow_dispatch만, inputs issue_id·service·title·analysis). 세 잡:
  - **fix**(contents: read): 입력 검사(issue_id 숫자·service 형식·길이·main) → 자료는 작업 폴더 파일(`.autofix_input.md`)로만 건넴(with·env는 로그에 찍혀서)
    → 저장소 `.claude`·`.mcp.json` 치움 + `--setting-sources user`(훅 스크립트 실행 방지) → Claude Code(구독 토큰, Sonnet 5.5, 30턴,
    `--permission-mode default`, 도구는 Read·Glob·Grep·Edit만, Bash 없음, `--json-schema`로 fixed·reason_code) → ruff로 형식(출력 버림)
    → 결과 검사: 위험 경로(-z 경로)·바이너리·5파일·200줄·개인정보/비밀(이메일·토큰·전화·주민번호, 파일 이름 포함) → 패치를 해시로 확정.
  - **verify**(contents: read): 같은 커밋에 같은 해시 패치를 얹고, 작업 폴더만 붙인 컨테이너에서 backend-ci와 같은 검사(러너 이벤트 파일·임시 폴더 안 보임).
  - **pr**(contents·pull-requests: write): 해시 확인, 열린 PR·원격 브랜치가 있으면 멈춤, 초안 PR(본문은 링크·바꾼 파일·시험 파일·시험 요약 한 줄 등 고정 정보만).
  - 고치지 않으면 공개 요약에 정해진 분류(reason_code)만.
- 요청과 다르게 한 것(보안, Codex): Claude가 시험을 직접 돌리지 않음(구독 토큰 곁에서 생성 코드 실행 방지), PR 본문·요약에 Claude 설명 글을 싣지 않음(공개 저장소).
- `.github/CODEOWNERS`(`* @suvisdev`). 훈련 오류 이름을 `UpstreamPayloadError`·실제 버그 같은 메시지로(사용자: drill·훈련·test 없이).

### 검증
- actionlint(shellcheck 포함) 통과. 입력 검사(`1;rm -rf /`·`$(id)`·201자·dev ref 거부), 프롬프트 단계에 `$(touch …)`·백틱·`EOF` 줄 → 실행·깨짐 없음, 자료가 출력(with)에 안 실림.
- 결과 검사 21가지를 컨테이너에서 확인(fixed=false·결과 없음·위험 경로·한글/줄바꿈 경로·6파일·201줄·바이너리·실제 이메일·토큰·전화·주민번호·파일 이름 속 값·`++` 줄 → 막힘, 가짜 이메일·날짜 → 통과).
  pr 잡: 패치 해시가 다르면 멈춤, 본문 고정 정보 확인.
- Codex 14회차 통과(13회 지적 모두 반영). 남긴 것(rare): 푸시 뒤 PR 만들기가 실패하면 원격 브랜치가 남아 같은 이슈 재실행이 멈춤 — 브랜치를 지우고 다시 실행.
- 실제 Actions 실행(구독 토큰 필요)은 아직.

## 2026-12-16(저녁 2) — 보류 PR 운영 반영·Sentry 훈련 오류

### 작업 내용
- #409 머지 뒤 배포 끝나고 마이그레이션 `20261210_0001`, 야간 백필 단위 재설치(9h). #434도 main에 다시 맞춰(STATE 충돌) 머지 뒤 `20261208_0001` 적용(visitor 표 3개).
  `.env`의 `BFF_SHARED_SECRET`은 아직 비어 있음.
- 사용자 "Sentry가 잘 받는지 실제 오류로 보자, Sentry에 직접 보내지는 말고". 임시 미들웨어 `shared/sentry_drill.py`:
  `SENTRY_DRILL_TOKEN`이 있을 때만 붙고, 머리글 `X-Sentry-Drill`이 같을 때만 홈 AI 1곳(`POST /portfolio/chat`)·mova 2곳(`POST /mova/chat`, `GET /mova/rankings/hot`)에서
  `SentryDrillError`를 던져 앱이 평소처럼 500 → SDK가 스스로 보냄. 토큰 없는 요청·다른 값은 그대로 지나감(테스트).
- Zabbix는 `news/health`만 보므로 이 오류로는 경보가 안 난다(health는 그대로 200).
- 확인 뒤 지운다(파일·main.py 두 줄·env).

## 2026-12-16(저녁) — 방문자 추적 #434 main 맞춤(#409 다음 머지용)

### 작업 내용
- #409(용어 사전) 바로 뒤에 머지할 수 있게 `feat/visitor-events`에 origin/main(56커밋, 뒤이어 2커밋 더)을 합침. 머지·운영 반영은 안 함(사용자 선행 대기).

### 수정/구현
- 충돌 2곳: `suvisdev/main.py` import(main의 `shared.health`와 이 PR의 `BodySizeLimitMiddleware` 둘 다 유지), `_docs/STATE.md`(main 판 + #434 줄을 머지 뒤 상태로).
- 마이그레이션 `20261208_0001`의 부모를 `20261212_0001` → `20261210_0001`(#409)로. 사슬: `20261212_0001` → `20261215_0001` → `20261209_0001`(main 머리) → `20261210_0001`(#409) → `20261208_0001`.

### 오류·막힌 점
- 이 PR만 먼저 머지하면 `20261210_0001`이 main에 없어 `alembic upgrade head`가 실패한다 — 반드시 #409 다음. CI는 alembic을 돌리지 않아 이 문제를 못 잡는다.
- Codex 1·2회차가 같은 지적(부모가 main에 없음 — 의도한 순서). 마이그레이션 docstring에 "#409 머지 뒤에만 머지"를 적고 3회차 승인.
- 검증: 백엔드 1246 통과·ruff·import-linter·tsc·eslint 0. 임시 Postgres에 #409 파일(부모 `20261209_0001`로 고친 사본)을 함께 넣고 upgrade head/downgrade -1/upgrade head, 머리 하나 확인.

## 2026-12-16(오후 3) — news 아침 메일 정답셋·평가(SPEC news)

### 작업 내용
- SPEC news "틀린 풀이·불필요한 기사를 정답셋으로 모아 평가". 먼저 이미 있는 신호를 찾음 → **저장된 신호가 없다**:
  메일 분류 결과(label·focus·value)와 풀이는 DB·Redis에 남지 않고(메일로만 나감), 어드민·사용자 의견 기능도 없다.
  `news_verdicts`는 국내 기사 AI 배지 판정(rules 층만, 198,553건)이라 메일과 무관. 로그는 `아침 메일 | sent · 후보 · 기술 · 보냄` 건수뿐.
  남은 근거는 작업 일지에 적힌 사례(11-13 korea_global 오판 2건, 11-16 강수 기사 일반론 단점, 11-06 이름 음역·내용 없는 글 지어내기)와
  운영 DB `title_ko`에 남은 음역('Kimi'→"김미", 836번).
- 그래서 운영 분류기를 실제 메일 후보에 돌려 오류를 캐냄: 12-14·12-15 메일 후보 254건(운영 DB 읽기만) → 126건을 메일 대상으로 고름.
  그중 AI와 무관한 글(1994년 VR 회고, GTA 로딩 최적화, bcachefs, Rust UI 툴킷, sqlite-utils 등)이 tech로 들어감, 사업 수주·국내 협약·지역 실증센터가
  bigtech·korea_global(비교 없음)로 들어감. 같은 소식이 날마다 다르게 판정되는 쌍도 보임(제논 수주 209599 bigtech ↔ 207478 none, '모두의 AI' 200877 korea_global ↔ 206326 none, 알비서 201828 tech ↔ 197290 industry).

### 수정/구현
- `suvisdev/apps/news/_docs/digest_gold.jsonl` 42줄 — 한 줄에 모델 입력(제목·한국어 요약·출처·주소)과 기대값·이유·근거·`needs_review`. DB 없이 돈다.
  본문은 담지 않음(화면에 이미 나가는 제목·요약·링크만, 한국어 요약이 없는 글만 RSS 요약 400자).
  - classify unneeded 24(검토 필요 4): 지금 잘못 보내는 것 14 + 지금 맞게 빼는 것 6 + 검토 4(경영진 전망·공공 서비스·기업 제품 강화·해외 협력의 label).
  - classify ok 12(검토 필요 2): 지금 맞게 보내는 연구소·모델 공개·논문·bigtech 사례 10 + 빠졌을 수 있는 글 2(안전성 연구 other, 에이전트 제품 industry).
  - explain wrong_explanation 3(강수 일반론 단점, 김미 음역, LLM Voice 지어내기) · explain ok 3(이름·핵심 수치가 남는지).
- `suvisdev/scripts/eval_news_gold.py`: 운영 어댑터(`OllamaArticleClassifier`·`OllamaArticleExplainer`·`HttpArticlePageReader`)를 그대로 불러
  분류는 운영과 같은 규칙(label tech 또는 focus bigtech·korea_global)으로 보낼지, 풀이는 `must`가 다 있고 `must_not`이 없는지 본다. 풀이가 비면(형식 실패) 틀림.
  needs_review 줄은 기본 제외(`--include-review`), `--task`, `--no-page`, `--json`.

### 데이터 — 기준선(노트북 7.8B, 원문 받기 켬, needs_review 제외 36건, 3회)
| 항목 | 1회 | 2회 | 3회 |
|---|---|---|---|
| classify ok(보내야 함) | 10/10 | 10/10 | 10/10 |
| classify unneeded(빼야 함) | 7/20 | 8/20 | 8/20 |
| explain ok | 2/3 | 2/3 | 2/3 |
| explain wrong_explanation | 2/3 | 2/3 | 0/3 |
- 한 번 도는 데 50~95초. 분류도 temperature 0인데 199429 한 건이 korea_global↔none으로 흔들림. 풀이는 temperature 0.2라 회마다 다름.
- 풀이 실패 모양: '김미'는 풀이기가 한국어 제목만 받아 매번 틀림(고칠 곳은 제목 번역). 원문을 읽은 글에서 풀이가 통째로 빈 경우가 3회 중 3번(42184 2회, 804 1회) — 모델 JSON이 깨진 것으로 보이며(원인은 아직 확인 안 함) 운영에선 그 기사가 풀이 없이 나간다. 강수 기사는 1회 '개인정보'가 다시 나옴.
- 11-13 사례: LGU+ 해외 공급망(37621)은 지금 맞게 뺌, 검증원-오스트리아(37643)는 여전히 korea_global(검토 필요로 둠).

### 오류·막힌 점
- 실험 큐에 docker 작업은 메모리 관문이 막아(큐가 컨테이너 메모리를 못 셈) `uv run --with httpx --with beautifulsoup4 --with feedparser`로 바꿔 큐(`--res gpu`, 상한 512M)로 돌림.
- 고치는 건 이번 범위 밖(SPEC: 먼저 정답셋·평가). 규칙(§2)대로 코드 가드가 아니라 지시문·학습 데이터로 고친 뒤 이 평가로 잰다.

### 산출물
- 브랜치 `feat/news-gold-set`(커밋 전, 메인 세션이 리뷰·PR).

## 2026-12-16(오후 2) — 홈 AI 운영 재측정·news 정답셋·PR 정리

### 작업 내용
- **홈 AI**: 프로젝트 문서(PORTFOLIO.md) 86조각 색인 뒤 운영 검색 53문항 Hit@6 0.623 → 0.962(51/53), MRR@6 0.492 → 0.888. 정답이 프로젝트 문서뿐인 15문항이 0 → 15. 남은 2건("학력", "연락처")은 정답이 profile인데 운영 답은 프로필 2조각을 항상 근거에 넣어 하네스는 통과. 채팅 하네스 22/23(12-15와 같은 "쿠모니지 … 타일" 실패). 스크립트 docstring 실행법은 `.env`가 `host.docker.internal`로 덮어 `--add-host host.docker.internal:127.0.0.1`이 필요(안 고침).
- **news 정답셋**(`feat/news-gold-set`, 아직 안 올림): 메일 분류·풀이 결과는 어디에도 저장되지 않아, 12-14·15 메일 후보 254건에 운영 분류기를 돌려 오류를 캠. 42줄(빼야 할 글 24·보낼 글 12·풀이 6, 검토 필요 6). 기준선(7.8B, 36줄, 3회): 보낼 글 10/10, 빼야 할 글 7~8/20, 풀이 ok 2/3. 공개 저장소에 둘지·검토 6줄은 사용자 결정.
- **PR**: #451(문서 맞춤 건너뛰기)·#452(코드 점검 남은 것 1~3) 머지, mova 프롬프트 구분자는 LoRA v5 입력이 바뀌어 `fix/mova-prompt-fence`로 따로 둠. #398은 main에 맞춤(충돌 6곳, 부모 `20261215_0001`, 임시 DB에서 up/down/up) — 머지는 사용자 선행(마이그레이션·백필 유닛 재설치) 뒤.

## 2026-12-16(오후) — 문서 맞춤 타이머: 서버 꺼진 날 건너뛰기

### 작업 내용
- 실패 원인 확인: 12-14 portfolio는 에이전트의 Bash 복합 명령이 승인 대기에 걸려 `결과: 건너뜀`, 12-16 resume은 `timeout: failed to execute process`(127) — 앞 세 대상은 돌았으니 그 순간 `claude`가 없었음. Claude Code 자동 업데이트가 npm 패키지를 갈아 끼우는 중으로 추정(11:33 재설치 흔적, 09:03 기록은 없음).
- 사용자: 서버를 평소 꺼 두니 "서버 꺼져 있으면 건너뛰게". `server_state`가 off면 시작 줄 다음에 `서버 꺼짐 — 건너뜀`을 남기고 exit 0(성공 기록은 안 남겨 다음 실행이 같은 범위를 봄). 전에는 DB를 30분 기다리다 실패.
- `claude`가 없으면 2분까지 기다린 뒤 실행.

### 검증
- 가짜 HOME으로 off: exit 0·건너뜀 줄만, on: 건너뛰지 않고 다음 단계로. `bash -n` 통과.
- 남김: 12-14 승인 대기(에이전트 허용 도구 문제)는 안 고침. 서버를 켠 날에도 06:30·부팅 직후 한 번만 돌아, 나중에 켜면 그날은 안 돎.

## 2026-12-16 — 코드 점검 머지·쿠모니지 보고 수신·지표 빈 날 0

### 작업 내용
- 12-15 코드 점검 #448 머지(Codex 4회차 승인, 아래 12-15(밤 2) 항목).
- 쿠모니지 보고가 12-12부터 한 번도 안 들어왔던 것 확인: api.suvisdev.cloud 앞 Cloudflare가 Python-urllib 기본 User-Agent를 1010으로 막아 403.
  쿠모니지 #161(UA 지정)로 고친 뒤 운영 DB에 보안 1행·지표 20행(11-21~12-16) 들어온 것 조회로 확인. 12-12 "배포 완료"는 실제 수신 확인 없이 적었던 것.
- 어드민 프로젝트 지표 그래프: 쿠모니지는 활동 없는 날 행을 안 보내서 그날이 빠져 선이 이어져 보였음 → 받은 첫날~마지막 날 사이 빈 날을 모든 지표 0으로 채움(프론트만).
- Zabbix: `api.suvisdev.cloud/news/health` 추가 항목은 뺌 — 사용자가 Vercel 경유 주소를 이미 감시 중이고 같은 백엔드를 거침.

### 검증
- tsc·eslint·prettier 통과, 채우기 로직은 월 경계(11-29→12-02) 표본으로 node 실행 확인. 어드민 화면 캡처는 로그인이 필요해 못 함.

### 코드 점검 남은 것 정리(news·허브) — 12-15(밤 2) "고치지 않고 남긴 것"
- 사용자 지시로 남겨 둔 항목을 origin/main에서 다시 확인하고 고침. 세 건 모두 그대로 남아 있었음.
- **news: 올라마 4xx를 '형식 틀린 출력'으로 처리** — 분류·풀이·요약 어댑터 셋 다 `>= 500 or == 404`만 장애로 보고 400·422 등은 None/빈 값.
  분류가 전부 4xx면 기술 기사 0건 → `no_items`로 그날 '끝냄' 기록 → 메일이 조용히 빠짐. 요약은 글마다 실패로 세어 3번이면 영영 안 함.
  → 세 어댑터 모두 `>= 400`이면 장애 예외(분류: `model_unavailable`로 잠금을 풀고 다음 주기 재시도·경고 로그, 요약: 그 주기 멈춤, 풀이: 풀이 없이 보냄).
- **news: 메일 보낸 뒤 Redis '보냄' 기록이 실패하면 다음 주기에 같은 메일을 또 보냄** — 기록이 발송 뒤에만 있었음(15분 잠금이 풀리면 begin이 다시 열림).
  → 발송 직전에 같은 키에 `sending`을 먼저 남김(`mark_sending`), 발송 실패(OSError)면 지움(`unmark_sending`). begin은 키가 있으면 안 열어 보낸 뒤 기록이 실패해도 다시 안 보냄.
  대가: 표시와 발송 사이에 프로세스가 죽거나 실패 뒤 지우기가 실패하면 그날 메일이 빠짐(키 값 `sending`으로 구분 가능). 하루 한 통 메일이라 두 번 가는 것보다 한 번 빠지는 쪽을 고름.
  `sending` 기록 자체가 실패하면 보내지 않으므로 중복은 없음.
- **허브: 안 쓰는 관리자 라우터가 시작 때 torch를 올림** — `POST /api/nlp/sentiment/analyze`·`/api/ontology/semantic/ask` 호출처를 프론트(suvis 전체)·백엔드·스크립트에서 찾아 0건 확인.
  sentiment 라우터 → Echo 어댑터가 `import torch`·transformers·peft. 라우터·입력 포트·인터랙터·DI·스키마·DTO(10파일)와 인증 가드 테스트 삭제.
  남긴 것: Echo 어댑터·`SentimentAnalysisPort`(mova 리뷰 감정 스케줄러·CLI가 lazy import로 씀), `get_intent_classifier`·`get_semantic_mycroft_use_case`(mova 채팅이 씀).
  `main.py` 불러오기 실측(앱 이미지, 따뜻한 두 번째 실행): 3.6초·최대 RSS 380MB·torch 적재 → 1.4초·129MB·torch 없음.

### 검증(코드 점검 남은 것)
- 새 테스트를 옛 코드로 돌려 실패 확인(news 6건, 시작 시 torch 1건, mova 주입 2건) → 새 코드 통과. 전체 1194 통과·4 skip(aiosqlite 설치), mypy strict·ruff·import-linter 7계약·env drift 통과.

## 2026-12-15(밤 2) — 코드 점검: 허브·홈 AI·news·공통

### 작업 내용
- mova 기록(WORK_LOG_MOVA 같은 날 "코드 점검")과 같은 점검에서 나온 mova 밖 몫.

### 수정/구현
- **/docs 로그인 쿠키**: 값이 `base64(아이디:비밀번호)`라 쿠키가 새면 비밀번호가 그대로 나옴 → 비밀번호를 키로 한 HMAC 값. 예전 쿠키는 무효라 한 번 다시 로그인.
- **news "더 보기"**: 커서가 시각(sort_at) 하나라 같은 시각 글이 쪽 경계에서 빠짐(날짜 없는 글은 한 배치가 같은 시각) → `before_id`를 함께 넘겨 (시각, id)로 자름. 프론트 링크도 id를 실음.
- **news 저장**: 1000자 넘는 주소 하나가 flush를 깨면 그 주기 저장이 통째로 롤백 → 그런 글만 건너뜀. 아침 메일 후보 조회 뒤 읽기 트랜잭션을 닫음(분류·풀이 몇 분 동안 잠금).
- **CI**: news 저장소 테스트 3개 파일(56건)이 aiosqlite가 없어 CI에서도 로컬 이미지에서도 조용히 건너뛰어지고 있었음 → backend-ci에 aiosqlite 설치.
- **허브·홈 AI**: OllamaClient가 200+비JSON 응답에서 JSONDecodeError를 그대로 올려 Gemini 폴백이 못 잡음 → OllamaClientError로. 홈 AI는 공백만 있는 질문을 422로.
  허브 영화 백필은 임베딩 실패를 성공으로 셌음 → 실패 수를 따로 세고 있으면 exit 1. 안 쓰는 `DispatchEmailEvent` 삭제.
- **12-16 Codex 2~4회차**: 홈 AI 공백 검사를 정규식 `\S`에서 `strip()` 기준으로(U+001C 하나만 보내면 통과하던 것). mova 채팅 history 4000자 초과는 거절 대신 자름(저장된 긴 답이 있는 대화가 계속 422가 되던 것). 4회차 승인.

### 고치지 않고 남긴 것
- news: Ollama 4xx를 "형식 틀린 출력"으로 처리(전부 4xx면 그날 메일이 조용히 끝남), 메일 발송 뒤 Redis 기록 실패 시 중복 발송 가능, 공개 검색의 `%x%` 전체 훑기.
- 허브: 쓰지 않는 관리자 라우터(nlp sentiment·semantic ask)가 백엔드 시작 때 torch를 올림, 관리자 수집 URL에 SSRF 방어 없음(관리자 전용), Gemini 클라이언트 시간 제한 미확인.

## 2026-12-15(밤) — CLAUDE.md·_docs 정리(Claude·Codex 교차 검토)

### 작업 내용
- 사용자: "너랑 코덱스 아스트라 모델이랑 둘이서 CLAUDE.md랑 docs 간추려줘, 필요 없는 거나 잘못된 부분 상의해서 수정" + "영어로 바꿔 써도 됨".
- 범위: CLAUDE.md와 `_docs/`의 살아 있는 문서. 기록(WORK_LOG·INTERVIEW·decisions)은 제외.
- 진행: Codex(gpt-6.3-astra)가 따로 검토(13개 문서, 근거 줄 포함) → Claude 초안과 비교, 다른 6가지를 상의 → 전부 합의 → 반영 → Codex가 실제 diff 재검토(7건 지적, 6건 반영).
- 반영: CLAUDE.md·STATE·SPEC·OPERATIONS·README 영어로(답변·커밋 한국어 규칙은 유지). STATE 73 → 29줄(끝난 일 삭제, 사용자 대기·열린 일·고정 상태만). 끝난 계획 3개 삭제(NOTEBOOK_ONLY_PLAN·SUBDOMAIN_MIGRATION_PLAN·ARDA_AWS_DEPLOY_GUIDE). PROGRESS 641 → 446줄(완료 인덱스·운영 중복·AWS·덜미·길들·EC2·7월 감사). EXAONE 8장(옛 serve.py 서빙) 삭제·머리말 교체, 7-2절은 `train_mova_lora.py`가 참조해 유지. BLUEPRINT는 참고 템플릿 표기·titanic 예시 교체. SERVICE_STRUCTURE 틀린 상태 줄 수정. LESSONS는 첫 섹션 제목("재발·미결 67건"인데 해결 116건이 섞임)을 바로잡고 손으로 센 건수 삭제 — 열 구성이 달라 행 이동은 안 함(Codex 동의).
- 바로잡은 사실: STATE 갱신 조건은 ".md 외 파일을 바꾼 PR"(`codex_gate.py`), 노트북에 pytest가 없어 테스트는 앱 이미지로, CI는 경로별 두 스택, 프론트 주소는 `BACKEND_URL` 우선, `.env.example`이 모든 키는 아님, 서버 켜기는 바탕화면만(어드민은 꺼진 동안 못 씀).
- Codex 지적 중 안 받은 것 1건: "Ollama 9GB 상한 설치 대기"를 STATE에 남기라 — `systemctl show ollama -p MemoryMax` = 9663676416로 이미 설치돼 있어 대기 항목이 아님.

## 2026-12-15(밤) — 바탕화면 서버 끄기 바로가기

### 작업 내용
- 사용자: 부팅하자마자 모델을 올리지 말고 원할 때 — 게임할 때 GPU를 쓰고, 부팅 직후 느려지고, 항상 띄워 둘 필요 없음.
- 확인: 부팅 때 lora-server·mova-reranker(사용자 서비스)와 Ollama(시스템)가 켜지고, 7.8B는 백엔드 첫 요청에 올라가 `keep_alive -1`로 남음. 이미 있는 어드민 "서버 끄기"가 전부(앱·DB·k3s·Ollama·lora·리랭커·도커·러너)를 disable까지 해서 재부팅해도 꺼진 채 남음 → 새 구조 없이 이걸 씀.
- 설치된 ops-agent가 리랭커를 넣기 전 판(12-09 이전)이라 끄기 때 리랭커가 GPU를 쥔 채 남을 뻔함 → `install.sh`로 다시 설치.
- `server_on.py off` + 바탕화면 `서버 끄기.cmd`(y로 확인). 대체 호출로 취소·끄기·켜기 경로 확인, 에이전트 테스트 43 통과, 설치 사본에서 취소 확인.
- 실제 시험(사용자가 바로가기로): 끄기 뒤 서비스 전부 inactive·disabled, GPU 685MiB(윈도 화면), WSL 1GB/21GB, 사이트 530. 켜기 뒤 `/healthz`·`/health`·`/news/health`·`/portfolio/health` 200, 리랭커·lora 200, 채팅 10.6초(7.8B 첫 로드).
- 켜기가 Arda를 `compose up -d`로 통째로 띄워 꺼 두기로 한 거짓말 탐지(상한 5GB)도 켜짐 → 에이전트 AI 모드에 `off`(`--scale lie-detection=0`, 모드 파일에 남아 다음 켜기에도) 추가(사용자) — 전환은 `rm -s -f lie-detection`만(Codex: 꺼 둔 Arda를 같이 켜지 않게), 켜기는 `--scale lie-detection=0`. dry-run으로 다른 컨테이너는 그대로인 것 확인 뒤 적용, 에이전트 테스트 44 통과. Arda `/health`는 llm fail 503 — Anthropic 키 401로 llm 확인을 빼는 Arda 쪽 PR이 노트북에 아직 반영 안 됨(이번 일과 무관).

## 2026-12-15(밤) — News 바깥 감시 주소 `/news/health`

### 작업 내용
- 사용자 요청: Mova `/health`·홈 AI `/portfolio/health`처럼 News 전용 감시 주소, News가 실제로 기대는 것만.
- 읽기 화면(`news_router` 6개 GET)은 모두 `get_db`(기본 DB) 세션 하나로 `news_topics`·`news_articles`·`news_topic_articles`·`news_verdicts`만 읽는다. Redis(아침 메일 장부)·Ollama(분류·요약·풀이)·네이버·RSS·HN·HF는 수집·요약·메일 때만 쓰고, 끊겨도 모아 둔 기사는 그대로 보이므로 넣지 않음.
- 확인은 한 쿼리로 네 테이블에 `LIMIT 1` — 테이블이 없거나 권한이 없으면 fail. 모델 호출 없음. 점검 모드는 `/mova`만 막아 영향 없음, Ingress가 `/`를 백엔드로 보내 바깥 주소 `https://api.suvisdev.cloud/news/health`로 닿음.
- 확인(운영 DB 읽기 전용, 앱을 TestClient로): 200 `{"status":"ok","checks":{"db":"ok"}}`·`no-store`, 첫 호출 0.22초·이후 0.005초. 없는 테이블을 넣으면 503 `{"db":"fail"}`, 이유는 로그에만.

### 수정/구현
- `suvisdev/main.py`(`_NEWS_TABLES`·`_news_db`·`GET /news/health`).

## 2026-12-15(밤) — 클러스터 DNS 간헐 실패 수정

### 작업 내용
- 리랭커 하네스 중 예매 지역 문항이 "'강남구' 지역을 찾지 못했어요"로 실패 — 로그 `[KakaoLocalTheaterAdapter] … [Errno -2] Name or service not known`. 20분에 12건.
- 원인: 파드 안에서 CoreDNS(10.43.0.10)에 160번 물으니 약 5% SERVFAIL. CoreDNS 로그 `dial udp [fd7a:115c:a1e0::53]:53: network is unreachable` — 09:13 k3s 시작 때 노트북 `/etc/resolv.conf`가 Tailscale판(100.100.100.100 + IPv6)이었고, 파드엔 IPv6가 없음. 노트북 파일은 WSL·Tailscale이 번갈아 고침(14:15엔 WSL판 10.255.255.254).
- 후보 상위 서버를 파드 안에서 직접 시험: 10.255.255.254·100.100.100.100 각 160번 실패 0, 1.1.1.1·8.8.8.8은 시간 초과 1~2번 → 앞의 둘로 고정.
- 사용자가 sudo로 `/etc/rancher/k3s/resolv.conf`·`config.yaml`(`resolv-conf`) 설치·k3s 재시작, CoreDNS 파드 다시 만듦. 적용 뒤 파드 안 이름 조회 460번 실패 0, CoreDNS ERROR 0, 멀티턴 하네스 19/20(남은 1개는 예전부터의 "인셉션 봤어 4점").

### 수정/구현
- `k8s/README.md` "클러스터 DNS 상위 서버 고정", `_docs/OPERATIONS.md`, LESSONS, STATE.

## 2026-12-15 (바깥 감시용 /health)

### 작업 내용
- Zabbix가 1분마다 `https://api.suvisdev.cloud/health`를 부르는데 그 주소가 없어(404) 첫 화면만 보고 있었다 — DB가 죽어도 "정상". 사용자 요청으로 의존성을 실제로 확인하는 상태 주소를 만들고, 홈 AI·아르다도 같이(사용자 추가 요청).

### 수정/구현
- `suvisdev/shared/health.py`: 확인 함수(Redis PING, Ollama `/api/version` — 생성 없음)와 응답(`{"status","checks"}`, 하나라도 fail이면 503, `Cache-Control: no-store`). 확인은 동시에, 각각 2초 제한. 실패 이유는 로그(`[health] <항목> 실패`)에만.
- `suvisdev/main.py`: `GET /health`(Mova — mova DB·Redis·Ollama 이해+임베딩 주소), `GET /portfolio/health`(홈 AI — 기본 DB·Redis·임베딩+`PORTFOLIO_LLM_OLLAMA_URL`, gemini 모드면 임베딩만). 로그인·점검 모드와 무관.
- `/healthz`는 그대로: 배포 확인·ops-agent 터널 판단이 쓰는데, Ollama까지 보는 `/health`로 바꾸면 모델 서버만 죽어도 터널을 내린다(10-29 사고와 같은 유형).
- lora-server는 안 봄: 꺼지면 Gemini 폴백으로 서비스가 산다 — 넣으면 오경보.
- readinessProbe에는 안 씀(의견): 지금 tcpSocket. `/health`를 쓰면 Ollama·Redis 장애 때 파드가 Service에서 빠져 mova 밖 API(로그인·뉴스·어드민)까지 502가 된다.

### 오류·막힌 점
- 다른 세션 pytest 두 개가 메모리 관문 몫을 써서 테스트를 기다림 → 1GB 상한으로 돌림.

### 데이터
- 운영 파드 안에서 새 확인 코드를 읽기 전용으로 돌림: mova 200 ok(0.58초), portfolio 200 ok(0.03초).

### 산출물
- 테스트 `shared/tests/test_health.py`(전부 ok 200·하나 실패 503·오류 내용 비노출·2초 제한·동시 실행·실제 Redis/Ollama 경로). 아르다는 `Seuk-Team/Arda` 별도 PR.

## 2026-12-15

### 작업 내용
- Codex 한도가 풀려 멈춰 있던 PR을 이어 감. CLAUDE.md 정리(12-10 저녁)를 origin/main에 맞춤 — 그사이 머지된 ADR-0046(Codex는 위험 경로만·무응답이면 대체 리뷰) 문구를 새 §6에 옮겨 넣음.
- 사용자: 아르다 거짓말 탐지 컨테이너는 다시 켜지 않아도 됨. WSL 22GB 적용 확인(`free -g` 21GB). Ollama 상한은 아직 미설치(`MemoryMax=infinity`).
- 방문자 추적(`feat/visitor-events`): main에 맞춤, 마이그레이션 `20261208_0001` 부모를 보고 받기 `20261212_0001`로. Codex 8회차 지적(보안) — 세션 조회 `session_of`가 받은 값을 형식 확인 없이 Redis 키에 붙여 `claim:<옛 jti>`로 회전 기록을 읽혀 500이 남 → 발급 형식(`token_urlsafe(24)`, 32자)만 받게 하고 테스트 2개(수정 전 실패 확인). 9회차 승인. auth 105·analytics·shared 61 통과, tsc 0. eslint는 메인 폴더 node_modules가 옛 판이라 로컬에서 안 돌아 CI에 맡김.

## 2026-12-12(오후) — 지킬 전체 현행화, 문서 맞춤 에이전트

### 작업 내용
- 지킬 블로그 전체 페이지 현행화(실측: 영화 3,947·검색 색인 3,499·리뷰 778·태그 13,349, 커밋 1,482, 테스트 함수 1,062 — 함수 수 집계), 길들 "2026-12-06 보관", 쿠모니지 서버 클라우드 VM, 이해 모델 7.8B 표기. 새 포스트 "Mova 열흘"(12-03~12 RAG 평가).
- 문서 맞춤 에이전트(`k8s/docsync/`): 대상마다 `claude -p`(sonnet, acceptEdits, 대상별 허용 도구)를 부르고, 커밋·푸시·PR은 스크립트가 한다.
  - 1차 실패: 허용 도구를 공백으로 나눠 넘겨 claude가 시작 전에 멈춤 → 쉼표로 이은 값 하나로.
  - 2차: 에이전트가 git 명령을 못 써서(승인 대기) 커밋이 안 된 채 "성공" → git은 스크립트가 맡도록 바꿈.
  - 3차: 네 대상 실패 0. 지킬 푸시 444dc16(쿠모니지 재화·매일 보안 점검을 큰 틀로), PORTFOLIO.md 3개 수정(사본 `~/backups/portfolio_docs/docsync_20261212/`), 저장소 문서 "바뀐 것 없음", 이력서 출처표 덧붙임·세션 정리 3줄. 사실 원장(`.claude/` 아래)은 쓰기 거부 → 지시문을 출처표만으로.
  - 5시간 사용 한도에 한 번 걸림(대상 셋이 바로 실패) — 실패면 실행 시각을 안 남겨 다음 실행이 다시 봄.
  - 리뷰(대체 리뷰 1회 + Codex 16회차 승인)로 바뀐 설계: ① 지킬·저장소 문서는 사람 폴더가 아니라 `~/.cache/suvisdev-docsync/`에 origin/main에서 새로 만든 전용 폴더에서 고침(초안·로컬 커밋이 섞이지 않음) ② 공개 전 스크립트 검사 — 추가 줄의 `.env` 값·내부 IP·32자 넘는 hex·키 경로, 허용 파일(페이지·포스트·`_data`), YAML·머리말, 푸시 뒤 Pages 빌드(실패면 되돌림). PORTFOLIO.md·저장소 PR도 같은 검사 ③ 공개 커밋·PR 본문은 고정 문구(에이전트 요약은 로그에만) ④ 거부 규칙: 메인 폴더 쓰기·`.env`·`~/.config`·`~/.ssh` 읽기, 프로젝트 훅 안 읽음(`--setting-sources user`) — haiku로 실제 거부 확인 ⑤ PORTFOLIO·이력서는 고칠 파일 사본만 주고 스크립트가 되돌려 놓음(도중에 원본이 바뀌었으면 안 덮음) ⑥ 범위는 대상별로 지난번 본 커밋부터(커밋 시각으로 거르면 늦게 머지된 커밋이 빠짐), 저장소 PR은 머지돼야 확정 ⑦ 에이전트 끝 줄 `결과: 완료`가 아니면 실패 ⑧ 쿠모니지 커밋 제목은 이력서 대상에만.
  - main(#430·#427) 합친 뒤 리뷰가 1회차부터 다시 — 10회차 승인. 그 사이 더한 것: 푸시 전 확인 기록(`~/.docs_sync.unverified.jekyll`, 다음 실행이 빌드를 먼저 확인), 빌드 끝 상태별 처리(성공·실패만 판단, 취소·시간 초과는 기록만 지움), 뒤 배포가 성공했거나 조회 실패면 되돌리지 않음, 첫 시작점(`~/.docs_sync.base.<대상>`), 저장소 PR은 브랜치 이름까지 적어 그 PR 상태로만 확정.
  - 남긴 rare(10회차, 고치지 않음): 뒤 배포가 아직 도는 중이면 되돌릴 수 있음 · 되돌림 커밋 중 디스크 오류에도 기록을 지움 · `done_ok` 실패가 종료 코드 0(기록 실패에도 확인 기록 삭제) · 머지된 PR 범위 확정을 덮어쓰기로(디스크 오류 때 빈 파일) — 모두 디스크 가득·동시 배포처럼 드문 경우. 시간 초과로 끝난 빌드도 확인 기록만 지우므로 사이트가 옛 판일 수 있음(Actions 알림으로 사람이 봄).
  - 다시 main(#428) 합친 뒤 또 1회차부터 — 10회차 승인. 그 사이: 실패·취소·시간 초과는 그 커밋이 아직 main 최신 배포일 때만 되돌리거나 다시 돌림(뒤 배포가 성공이어야 기록 삭제, 조회 실패면 손대지 않음), 되돌림 실패면 기록 유지, 기록 파일은 모두 바꿔 쓰기·실패면 그 대상 멈춤. 남긴 rare: 워크플로 실패를 빌드 오류로 봄(배포 단계 일시 장애에도 되돌림) · DB 대기가 최대 약 60분(서비스 180분 안) · PR 생성 직후 꺼지면 보류 기록 없음.

### 산출물
- `k8s/docsync/docs_sync.sh`·`prompts/*.md`·`docs-sync.{service,timer}`, `k8s/README.md` "문서 맞춤 에이전트".

## 2026-12-12(오후) — 다른 프로젝트 보고 받기(보안 점검·일별 지표) 독립 스포크

### 작업 내용
- 쿠모니지 세션 요청 두 건(매일 보안 점검 결과를 어드민에서, 네 프로젝트 방문자·지표를 프로젝트별로)을 사용자 지시("합쳐도 되는 것은 묶어서")대로 스포크 하나로(ADR-0053).
- `apps/reports`: `POST /api/v1/reports/security`(같은 project·ran_at 한 번만), `POST /api/v1/reports/metrics`(같은 project·day 덮어쓰기, 지표 JSON 8KB까지 그대로 저장), `GET /api/v1/reports/projects[/{project}]`(어드민만, 하루 반 넘게 점검이 없으면 stale). 토큰이 비면 받기 503.
- 어드민 통계에 "프로젝트" 탭: 프로젝트를 골라 마지막 점검·최근 30건·일별 지표 선 그래프(중첩 키는 `games.multi`처럼 펴서 고름). 홈 AI·mova 방문자는 방문자 추적 PR(미머지) 뒤 연결.
- 쿠모니지 보내는 쪽은 그 저장소 #140·#141(형식 그대로).

### 수정·구현
- `apps/reports/**`, `main.py`(라우터), `alembic/versions/20261212_0001`, `alembic/env.py`, `.importlinter`·`pytest.ini`·`pyproject.toml`(새 스포크 등록), `.env.example`(`PROJECT_REPORT_TOKEN`), `suvis/app/admin/stats/projects`, `suvis/lib/project-reports-api.ts`.

## 2026-12-12 — 서비스별 메모리 상한·WSL 22GB(ADR-0052)

### 작업 내용
- 사용자 "메모리 상한은 정해두고, 각각의 에이전트가 올라갈 수 있게". 실측(재부팅 50분 뒤): Ollama 3.7GB(7.8B RSS 2.0GB + bge-m3-cpu 1.1GB), k3s 0.66GB, backend 파드 493Mi(최대 872Mi), auth 87Mi(최대 112Mi), lora-server 0.4GB, WSL 전체 15.9GB 중 여유 7GB.
- WSL: `C:\Users\suteagy\.wslconfig`에 `memory=22GB`·`swap=8GB`를 써 둠(Windows 31.7GB). WSL을 다시 켜야 적용 — 사이트가 꺼지므로 사용자가.
- 상한: backend 3Gi·auth 512Mi·cloudflared 256Mi(k8s 매니페스트), lora-server `MemoryMax=4G`·스왑 0(`systemctl --user set-property`, 재시작 없이 적용). Ollama 9G는 sudo라 설치 줄을 `k8s/README.md`에(12-10 프롬프트 캐시 512MiB 줄도 같이 옮김).
- 운영 DB·Redis에는 상한을 안 둠(Postgres가 상한으로 죽으면 복구가 김). earlyoom은 안 씀(ADR-0045와 같은 이유).

### 수정·구현
- `k8s/backend.yaml`·`auth.yaml`·`cloudflared.yaml` resources, `k8s/README.md` "메모리 상한", ADR-0052.

### 오류·막힌 점
- Codex가 답하지 않아 서브에이전트 대체 리뷰. 지적: 처음 잡은 lora 2G·Ollama 7G가 "지금 값" 기준이라 모델 올릴 때 최대(lora 2.2GB, Ollama 6.8GB)보다 낮거나 같았다 → 4G·9G로 올리고 표의 실측을 최대치로 고침. 매니페스트·deploy.sh·네임스페이스 충돌은 문제 없음. 확인: 세 매니페스트 `kubectl apply --dry-run=server` 통과, lora-server 상한 적용 뒤 `:8200/health` 정상.

## 2026-12-11(밤) — 채팅 오케스트레이터 뼈대를 허브로(#421)

### 작업 내용
- 사용자 "따로 분리하자, 오케스트레이터는 허브만 보게" → 순서(이해 호출·실패 폴백·섀도 비교)는 허브 `ontology/app/agent/chat_orchestrator.py`, mova 지식(제목 근거·카탈로그 대조·예매 가드)은 `mova/app/use_cases/chat_profile.py`로 나눔(ADR-0051). 동작은 그대로.
- PR이 CI 통과 상태로 남아 있어 다음 세션에서 머지(위험 경로 변경 없음 → Codex 리뷰 대상 아님).

### 수정/구현
- 17개 파일(허브 뼈대·이해 포트 신설, mova 프로필·DI·테스트 이동, 문서 4개). 머지 전 검증: mova·허브 테스트 649 통과, ruff·mypy·import-linter 통과(PR 본문 기록).

### 오류·막힌 점
- 배포 뒤 하네스를 큐에 넣었으나 다른 세션의 pytest가 메모리 몫을 잡아 3분 미뤄졌다가 자동 시작(큐가 정한 대로 동작).

### 산출물
- #421 머지 `203313da`, main backend-ci·backend-deploy 성공. 배포 뒤 운영 하네스(큐 056, 266초): 단일턴 28/28 · 멀티턴 19/20 — 머지 전과 같고 남은 실패는 전부터 있던 "인셉션 봤어 4점"(비로그인 평가 오분류).

## 2026-12-10(저녁) — 노트북 멈춤 원인: Ollama 프롬프트 캐시 8GB

### 작업 내용
- 사용자 "엑사원 항시 올리면 안 될 것 같다, 너무 멈춘다" → 원인부터 확인. 7.8B는 GPU 100%인데 RAM을 약 7.3GB(익명 RSS 5.5GB + 스왑 1.8GB) 잡고 있었다.
- 원인: Ollama 0.32.5가 띄우는 llama-server의 프롬프트 캐시 기본 상한이 8192MiB(`--cache-ram`). 로그 `cache state: 91 prompts, 7293.736 MiB (limits: 8192.000 MiB)`가 RAM 수치와 일치. 14:37부터 3~6GB로 오르내렸고 그 전은 0~200MB. 18:36~19:05 로그가 30분 비고 스왑 93%.
- 고침: `/etc/systemd/system/ollama.service.d/cache.conf`에 `Environment="LLAMA_ARG_CACHE_RAM=512"`(사용자가 sudo로 실행, 19:17 재시작). 임시 Ollama(포트 11999, CPU 2.4B, 상한 2.5GB)로 먼저 `size limit: 512 MiB`를 확인한 뒤 건넸다.
- 확인: 재시작 뒤 로그 `prompt cache is enabled, size limit: 512 MiB`, 7.8B 프로세스 익명 RSS 0.4GB(캐시 4건 215MiB), 여유 메모리 4.9GB → 10GB. 상주(-1m)는 그대로 둔다.
- 메모리 여유를 늘릴 방법 제안(결정 대기): Windows RAM 31.7GB인데 `.wslconfig`가 없어 WSL은 기본 15.9GB → `memory=22GB`·`swap=8GB`, `earlyoom`, backend·auth 파드 메모리 상한.

### 오류·막힌 점
- 처음엔 `--no-mmap` 때문이라 보고 mmap으로 다시 올려 RSS가 0.2GB로 준 것을 확인했으나, 운영과 같은 요청으로 다시 올린 `--no-mmap` 프로세스도 0.2GB였다 → 줄어든 건 프로세스를 새로 띄워서였고 mmap은 원인이 아니었다. 로그의 `cache state` 줄에서 진짜 원인을 찾음.
- `!`로 건넨 sudo 명령은 터미널이 없어 실패 → 일반 터미널에서 실행.
- 캐시가 512MiB에서 실제로 멈추는지(뉴스 수집 몇 번 뒤)와 응답 시간 영향은 아직 안 쟀다.

### 산출물
- 서비스 파일은 저장소 밖(`/etc/systemd`). 새 서버에서 다시 넣는 줄:
  `printf '[Service]\nEnvironment="LLAMA_ARG_CACHE_RAM=512"\n' | sudo tee /etc/systemd/system/ollama.service.d/cache.conf && sudo systemctl daemon-reload && sudo systemctl restart ollama`
  (확인: `journalctl -u ollama | grep "prompt cache is enabled"` → `size limit: 512 MiB`). `k8s/README.md`에 옮기는 것은 관문 리뷰 대상이라 다음 코드 PR에서.

## 2026-12-10 — 컴퓨터 꺼짐 조사, 방문자 추적 출처 지문

### 작업 내용
- 밤사이 꺼짐 조사: 12-10 05:05·05:07은 Windows 업데이트 자동 재시작(배터리 아님). 12-09 18:17~18:54 WSL 6번 재시작은 Windows 쪽 원인 미상. 19:00·10:12는 사용자 시작 메뉴 종료.
- 메인 폴더 `news_use_cases.py` 손상(`HotRe`) 복구 후 main 당김(사용자 승인).
- 방문자 추적(`suvisdev-wt-visitor`): 사용자 "저장부터, 차단까지 고려" → IP를 HMAC-SHA256 출처 지문(`source`, JWT_SECRET 파생 키, IPv6는 /64)으로 저장, 어드민에 출처 열·"이 출처만/빼기" 필터. 차단은 아직 안 만듦.
- Codex 1~7회차 반영: 가운데 버튼 클릭(auxclick), 탈퇴 계정의 남은 토큰은 기록·접속 시각 안 남김(저장할 사건이 있을 때만 조회), 익명 IP 한도도 /64 단위, 브라우저 행동 시각(60초 안으로 자름)으로 순서 보존, 공용 BFF 프록시도 원 IP 전달, 방문 기록 경로 본문 16KB 상한(ASGI 미들웨어, 길이 없는 조각 본문도 끊음), bfcache 복원 때 페이지 조회.
- 8회차는 Codex 사용 한도(17:01)로 못 돌림 — 전부 staged, 커밋 전.

### 오류·막힌 점
- Prettier가 `auth-bff.ts`의 관계없는 줄까지 고쳐 origin/main 판으로 덮었다가, 이 PR의 `isExpired(jwt, marginMs)` 변경까지 지워 타입 검사 실패(6회차가 잡음) → `git fsck`의 dangling blob에서 스테이징 판 복구.
- 머지 명령을 다른 명령과 이어 쓰거나 `--repo`를 붙이면 관문이 막음 → 단독 실행.

### 산출물
- 방문자 추적: 머지 보류(마이그레이션 20261208_0001, `BFF_SHARED_SECRET`).


### 오후: 테스트 중 노트북 멈춤 → 메모리 관문 (ADR-0045)
- 계기: 15시 무렵 방문자 추적 검증 중 프론트 운영 빌드(`next build`)가 10분 넘게 돌며 메모리 압박이 왔는데, Claude가 멈추지 않고 캡처 준비 등 명령을 계속 넣어 노트북이 멈췄다. 사용자가 강제 종료·재부팅(16:06).
- 원인: 큐 규칙은 평가 스크립트 경로에서만 읽혀 빌드·테스트엔 적용되지 않았고, 기계 자원을 지키는 규칙·장치가 없었다. 규칙 문서가 커서(매 세션 약 3만 자) 한 줄짜리 규칙을 놓쳤다.
- `.claude/scripts/mem_guard.py`(PreToolUse·Bash): 남은 메모리 2GB 미만 또는 `/proc/pressure/memory` full avg10 > 10이면 새 명령을 막고 "멈추고 보고"를 돌려줌(상태 확인·kill 류만 통과). 빌드·pytest·uvicorn·크롬 등은 `systemd-run --user --scope -p MemoryMax=… -p MemorySwapMax=0` 또는 `docker run --memory` 없이 시작 못 함. 테스트 `test_mem_guard.py` 7개.
- 실측: 상한 200MB에 400MB를 잡게 하면 그 명령만 137로 죽고 노트북은 멀쩡. 실제 /proc 값으로 `pnpm build`는 거부, 기준을 높이면 일반 명령도 거부되는 것 확인.
- CLAUDE.md 주의사항에 자원 안전 규칙(무거운 작업 하나씩·상한·137이나 예상 두 배면 멈춤·`next build`는 CI) 추가.

### 오류·막힌 점
- 직전 세션에서 만든 `mem_guard.py`가 디스크에 없었다 — 스킬 라우터가 첫 Write를 거부(스킬 먼저 읽게)했는데 다시 쓰지 않은 채 재부팅됨. 이번엔 스킬을 읽고 다시 써서 확인.
- 남은 일: CLAUDE.md·STATE·메모리 정리(규칙 다이어트)는 사용자와 합의한 다음 단계.
- Codex 21회차 승인. 처음엔 정규식으로 명령 전체를 훑었는데 인자 속 글자를 오인하고(`git commit -m "next build"`) 이어 붙인 명령을 놓쳐(`free && pnpm build`) 셸 문법대로 나누는 파서(`shlex`, 따옴표·주석·heredoc·줄 연결·명령 치환·`bash -c`·감싸개)로 바꿨다. 도커는 데몬 cgroup이라 `systemd-run` 상한이 안 닿아 `--memory`+`--memory-swap` 같은 값 필수, 이미지 빌드는 여유 6GB 이상일 때만, 큐에는 도커 작업 금지.
- 지금 도는 상한 스코프(`app.slice/run-*.scope`)·컨테이너(`system.slice/docker-*.scope`)가 상한까지 더 쓸 몫(상한 − anon)을 여유에서 뺀다 — 다른 호출·큐 작업까지 한 번에. `&`·`|`·`docker run -d`·`( … ) &`만 같이 도는 것으로 합산.
- 큐(`exp_queue.py`): 작업을 `systemd-run --scope --expand-environment=no -p MemoryMax=4G -p MemorySwapMax=0`로 실행(같은 pid라 추적 그대로, 인자의 `$`도 그대로), 예약할 때의 상한 저장, 여유(남은 − 2GB − 도는 작업 몫)가 상한보다 작으면 그 자원만 잡고 대기.
- 넘긴 rare 지적(ADR-0040): 큐가 메모리 압박 지표(PSI)를 안 봄(11·17·18회차), 파이프 오른쪽 `bash -c`/`{ }` 안 구분자가 왼쪽 예약을 지움, `wait` 뒤에도 `docker run -d` 컨테이너는 계속 돎, `docker build . &` 뒤 명령 몫을 빌드 여유 검사에 안 뺌(21회차).
- 한계: heredoc으로 셸에 넘긴 명령(`bash <<EOF`)·스크립트 파일 안에서 띄우는 무거운 명령은 못 본다(큐 상한·여유 검사가 받침).

### 저녁: Codex 리뷰는 위험 경로만 (ADR-0046)
- 계기: Codex 주간 한도(12-15 11:14까지)로 CLAUDE.md 정리 PR이 멈춤. 사용자가 "위험 큰 변경만 Codex"를 고름.
- `codex_gate.py`: 승인 대상 diff를 `RISKY_PATHS`(보안·인증·결제·DB·배포·인프라·훅)로 좁힘, `REVIEWED_DOCS`(SPEC) 뺌. Codex 실행 실패 시 그 변경 키를 `codex-unavailable`에 적고 `approve-fallback`이 그 키일 때만 승인.
- 테스트 72개(기존 코드 경로 `a.py`를 CI 필터와 안 겹치는 위험 경로 `payment/a.py`로, SPEC 리뷰 테스트 2개·`_docs` 비문서 테스트를 새 방침 테스트로 교체, 대체 승인 테스트 2개). 새 테스트는 옛 관문에서 실패 확인.
- 이 PR은 관문 코드라 Codex 대신 서브에이전트 리뷰 → `approve-fallback`. 머지 훅은 메인 폴더의 옛 관문이 돌려 사용자가 머지.

### 저녁: CLAUDE.md 정리 (매 세션 읽히는 규칙 줄이기)
- 계기: 규칙을 못 읽은 이유를 재 보니 CLAUDE.md가 359줄·2.6만 자에 지난 일과 규칙이 섞여 있었다(사용자: "Claude가 읽기 쉽게").
- 359줄 → 약 120줄. 늘 지킬 규칙만 남김(언어·Karpathy·작업 기본·노트북 = 운영 서버·문서 배치·상태 파일·자동 마무리·명령어·하네스).
- 옮김: 환경 변수·노트북 운영 구성·집컴·Tailscale·VRAM → 새 `_docs/OPERATIONS.md`, 파인튜닝·코랩 GGUF → 경로 규칙 `.claude/rules/model-training.md`.
- 뺌(사용자 승인): PROGRESS 갱신 규칙(11-23 STATE가 대체, 11-28 이후 안 고침), 저장소 공유 메모리 표(08-28 이후 안 씀), pytest 마커(rules/testing.md에 있음), `_claude/` 문장, 관문·훅 동작 설명(훅이 스스로 알림).
- 넣음: 스킬 라우터가 거부하면 스킬을 읽고 같은 도구를 다시 호출 — 직전 세션 파일이 안 생긴 원인.
- 확인: 옛 문서 핵심 문구 41개를 새 세 문서와 대조해 빠진 것 없음. 면접 질문 규칙은 그대로(사용자 답 대기).

## 2026-12-09(밤) — 홈 AI 채팅 RAG PR #399 마무리(Codex 19+10회차)

### 작업 내용
- 12-08부터 이어온 홈 AI 채팅 검색 평가·하이브리드 검색·PORTFOLIO.md 수집(wt-prag)을 Codex 한도가 풀린 뒤 리뷰부터 이어 머지·배포까지.
- 9회차부터 합성 마크다운 입력(펜스·주석·제목 백틱) 지적이 계속 이어져, 경우마다 막지 않고 **유형째** 닫는 규칙으로 바꿈.

### 수정/구현
- `scripts/ingest_portfolio_docs.py`: `<!--`는 코드 안이든 밖이든 주석. 주석을 지운 글(줄바꿈·인용 표식 유지)로 파싱하고, 원문 파싱과 코드 줄이 다르거나(주석 뺀 뒤 빈 줄 제외) HTML 블록 밖·짝이 안 맞는 펜스가 있으면 `AmbiguousCodeError`로 **그 문서 색인을 내림**(닫지 않은 주석도 같게 내림 — 철회하려던 내용이 옛 청크로 남지 않게). 제목은 첫 백틱·`<`에서 자름. 색인 실행끼리 `datasets/.portfolio_index.lock` 잠금. 지울 청크는 임베딩 확인 전에 지우고 커밋.
- `.github/workflows/backend-deploy.yml`: 프로필 사본 맞추기(git 추적 `portfolio_corpus` → 무시 대상 `datasets/portfolio_profile`, 옆 폴더 복사 후 교체, `.old` 되돌리기) → 외부 응답 확인 → 문서 색인 `--sync`(KUBECONFIG 명시). 잡 제한 40 → 75분. `backend-ci.yml`은 `.md` 제외 뒤 프로필 폴더를 다시 넣음.
- `k8s/backfill/nightly_backfill.sh`: 프로필 묶음은 `datasets/portfolio_profile`을 읽음(없으면 지우지 않고 멈춤).
- `scripts/eval_portfolio_retrieval.py`: 다시 쓰기 모델에 못 닿거나 문항 도중 실패가 섞이면 결과를 내지 않고 멈춤.

### 오류·막힌 점
- 원문 줄 단위 펜스 검사(9~14회차)는 고칠 때마다 새 합성 입력이 나옴 → 파서와의 **대조**로 바꾸고, 다르면 문서를 내림(17회차에 그 계열 종료).
- 운영 파드의 datasets는 메인 체크아웃이라 머지된 프로필이 pull 전엔 안 보임 → 처음엔 메인 체크아웃에 복사했으나 git 작업 트리가 갈라져 pull 충돌 → 무시 대상 사본 폴더로.
- 리베이스(#394·#396 위)로 승인 해시가 바뀌어 머지 관문이 막힘 → 재리뷰 10회차에서 승인. rare로 넘어간 지적: 다시 쓰기 모델이 빈/200자 초과 답을 내면 경고 없이 예전 방식(평가에 섞일 수 있음).
- 운영 폴더 교체(`rm -rf`)는 로컬 셸 시험이 안전 검사에 막혀 첫 배포 로그로 확인함(성공).

### 데이터
- 실제 문서 40개·운영 사본 62개: 바꾼 규칙 전후 청크 동일, 내려간 문서 없음.
- 머지 전 운영 평가(53문항): Hit@6 0.623·MRR@6 0.492 — 프로젝트 문서가 아직 색인 전(프로젝트 0/3). 배포 색인: 프로필·개발일지 55건 지움/36건 넣음, ARDA 31/16, 실패 0.

### 산출물
- PR #399 머지(5922926e), backend-deploy 전 단계 성공. 남은 일: 단위 파일 재설치(TimeoutStartSec 6h)·야간 백필 손 실행 뒤 운영 평가 다시.

## 2026-12-09 — 이력서용 프로젝트 과정 기록

### 작업 내용
- 바탕화면 이력서 폴더에 `프로젝트_과정기록_20261209/`(읽어보기·Mova·suvisdev 플랫폼·Arda·쿠모니지 5개 문서)를 만들고 사실원장·출처표·세션 정리에 한 줄씩 추가. 길들·덜미는 넣지 않음.
- 저장소 밖 문서라 커밋 없음.

## 2026-12-09 — 쓰지 않는 의존성 삭제(ADR-0042)
**작업 내용**: 사용자 요청 "랭체인·랭그래프처럼 필요 없는 건 다 확인해서 용량 확보, 지운 것과 이유는 ADR로". 운영 이미지 5.07GB.
**확인 방법**: `requirements.txt` 패키지마다 import 이름으로 `git grep`(줄 앞 공백 포함 — 함수 안 import도), importlib·Dockerfile·CI·설정 확인,
FastAPI 업로드(python-multipart)·BitsAndBytesConfig(bitsandbytes)처럼 간접으로 쓰는 것은 남김. 이미지 안 `du`로 패키지별 크기.
**수정·구현**: 백엔드 13개 삭제(xgboost·catboost·scikit-learn·pandas·matplotlib·seaborn·lightgbm·neo4j-graphrag·langchain 2·ollama·torchvision·torchaudio),
Dockerfile GUI 라이브러리 6개·폰트 캐시 단계 삭제, CI의 같은 목록과 shapely 삭제, 프론트 `@google/generative-ai`·`@types/navermaps`·`package-lock.json` 삭제.
**검증**: 새 이미지 2.36GB, pytest 1,016 통과, `pip check` 이상 없음, `main` 로드, 프론트 type-check·lint.
**발견**: xgboost가 nvidia-nccl-cu12(417MB)를 끌고 와 CPU 이미지에 GPU 라이브러리가 들어 있었다. LangGraph는 원래 설치돼 있지 않았다.

## 2026-12-09 — 실험·측정 큐(exp_queue)
**작업 내용**: mova 리랭커·기사 보강 실험에서 CPU 임베딩과 리랭커 측정을 같이 돌려 둘 다 느려지고 지연 수치가 흐려졌다(16→24초).
사용자 지시: 테스트는 자원이 겹치면 하나씩, 안 겹치면 같이, 다음 작업은 예약해 바로 이어서.
**수정·구현**: `.claude/scripts/exp_queue.py`(add·run·status, 자원 태그, 새치기 금지, 실행기 자동 종료), `test_exp_queue.py` 4개,
규칙 `.claude/rules/experiment-queue.md`(자원 표), CLAUDE.md 안내 한 줄, ADR-0041.
**검증**: 단위 테스트 4/4. 순서 보장 줄을 빼면 1개, 자원 판단을 없애면 3개 실패함을 확인(되돌려 4/4).
**산출물**: 위 파일들.

## 2026-12-08 — Codex 리뷰 통계와 관문 규칙(운영 전제·10회차부터 보안·버그만)

### 작업 내용
- 사용자 "Codex 리뷰로 잘 고쳐진 것과 쓸데없이 고쳐진 것 통계". 관문은 `codex exec --ephemeral`이라 Codex 쪽에 기록이 없어,
  Claude Code 대화 기록(`~/.claude/projects/*/*.jsonl`)의 tool_result에서 `{"verdict": ...}`를 뽑았다(11-08~12-08, 리뷰 1,108회·지적 1,367건).
- 분류: Sonnet 서브에이전트 4개가 342건씩, 운영 전제(노트북 한 대·파드 하나)를 주고 A 실제 버그 / B 드문 장애 대비 / C 과한 방어 / D 문서·테스트로.
  결과 A 58(4%)·B 285(21%)·C 934(68%)·D 90(7%). 1~3회차 A 8%, 10회차 이후 A 2%·C 78%. 리뷰 1회 중앙값 0.9분, PR 223개 중 112개는 한 번에 OK.
- 사용자 결정: 지시문에 운영 전제(1번) + 10회차부터 보안·버그만 막기(2번, 5회차 제안 → 10회차로), 보안은 빡세게, 쿠모니지도 동일.

### 수정·구현
- `.claude/scripts/codex_gate.py`: PROMPT에 운영 전제·보안 예외, SCHEMA 지적마다 `kind`(security·bug·rare) 필수, `review()`가 작업 폴더 git 디렉터리의
  `codex-rounds`로 회차를 세고 10회차부터 rare만 남으면 승인(승인 때 회차 초기화, kind 없으면 막음). 테스트 `test_from_round_ten_only_security_and_bug_block`
  (상수를 99로 바꾸면 실패하는 것 확인). ADR-0040, CLAUDE.md 자동 마무리 3단계에 한 줄.

### 데이터·산출물
- 추출·분류 스크립트와 결과는 세션 임시 폴더(커밋 안 함).

## 2026-12-08 — 홈 AI 채팅 모델 비교·검색 평가셋·프로젝트 문서 자동 수집

### 작업 내용
- 사용자 요청 "2.4B vs 7.8B 둘 다 비교" → 홈 채팅·news 요약을 같은 조건으로 비교(노트북 별도 컨테이너, 운영 DB 읽기만). 이어서 홈 채팅 검색 평가셋, 프로젝트 소개 문서(Mova·AI 소식·홈 AI), 문서 자동 수집(ADR-0037).

### 수정/구현
- 모델 비교(운영 변경 없음): 홈 채팅 하네스 20문항 7.8B 20/20(정상 답 평균 4.9초) · 2.4B 18/20(3.2초 — FastAPI 코드 예시에 답함, 연락처 거절, 사이트 구조에 ARDA 섞음). news 요약 24건 7.8B 실패 0(3.6초) · 2.4B 형식 깨짐 4건(모두 일본어 기사, 제목이 일본어로 남기도, 2.0초). 결론 둘 다 7.8B 유지.
- 검색 평가셋 `apps/portfolio/_docs/retrieval_eval.jsonl`(33문항, 정답은 문서 단위) + `scripts/eval_portfolio_retrieval.py`(운영과 같은 임베딩·저장소 검색·상위 6). 운영 기준선 30문항 Hit@6 0.767·MRR@6 0.658 — 세부(개발일지) 0.941/0.838, 짧은 기본 질문 0.444/0.333("학력"에 ARDA 이력서 문서, "연락처"에 길들 문서), 쿠모니지·AI 소식은 소개 문서 없음, "이 사이트 배포"에 ARDA 인프라 문서 5개.
- 프로젝트 소개 문서 `apps/{mova,news,portfolio}/_docs/PORTFOLIO.md`(서브에이전트 초안 → 사실 확인: Mova 이해 단계 모델은 운영 `MOVA_ORCHESTRATOR_MODEL=exaone3.5:2.4b`, v5 학습 데이터 교사는 Gemini + 27행 Claude Haiku로 바로잡음). ARDA·쿠모니지는 각 저장소에서 쓰기로(사용자).
- `ingest_portfolio_docs.py --discover`: 앱 `_docs/PORTFOLIO.md` + `datasets/portfolio_docs/*.md`를 `portfolio:project/<이름>#n`으로, project/ 청크 삭제와 다시 넣기를 한 트랜잭션(임베딩 실패 시 되돌림, 하나도 못 찾으면 지우지 않음). 야간 백필 마지막 단계에서 호스트가 `~/projects/*/{_docs,docs}/PORTFOLIO.md`(suvisdev 제외)를 파드 마운트 폴더로 복사한 뒤 실행.

### 오류·막힌 점
- 운영 파드에 비교 스크립트를 넣는 것은 자동 모드가 막아 노트북 별도 컨테이너(`--network host`, 운영 DB 읽기만)로 돌림. 컨테이너 안에서는 `.env`의 Ollama 주소가 안 풀려 `PORTFOLIO_LLM_OLLAMA_URL`·`OLLAMA_EMBED_URL`·`NEWS_SUMMARY_OLLAMA_URL`을 localhost로 덮어씀.
- Codex 사용 한도(16:14까지)로 리뷰가 늦어짐.

### 데이터
- 임시 pgvector 시험: 옛 `project/gildle` 청크 삭제·지킬 `profile` 청크 유지·새 24청크 임베딩 확인. 운영 `hub_knowledge` 사본에서 넣기 전후 33문항 Hit@6 0.697 → 0.818, MRR@6 0.598 → 0.745(기본 0.444 → 0.556, 프로젝트 0/3 → 3/3, 세부 MRR 0.838 → 0.868). 남은 혼동: "이 사이트 백엔드"에 AI 소식 문서가 1위(사이트 전체 소개 문서 없음).
- 사이트 소개 문서(`suvisdev/_docs/PORTFOLIO.md`, `--discover`가 `suvisdev` 이름으로 찾음)를 더한 사본: 하네스 7.8B 20/20 · 2.4B 18/20 — 2.4B의 사이트 구조 ARDA 섞임은 사라짐(근거에 사이트 문서 3조각), 남은 2건은 범위 판단(FastAPI 예시 "범위안", 연락처 "범위밖"). 답을 나란히 읽으면 2.4B는 빠뜨림·관계 오류·문서 밖 추측이 있어 홈 AI는 7.8B 유지(사용자 동의 — 면접관이 직접 쓰는 기능).
- 청크 실험(사본, 지킬+PORTFOLIO 전부 다시 넣음, 33문항): 800/150 369조각 MRR 0.775 · **1,500/200 318조각 0.778** · 2,500/300 247조각 0.753(세부 0.873 → 0.814). 평균 조각 577자 — `##` 소제목이 사실상 청크를 정해 상한은 거의 안 걸림. 지금 값 유지. 남은 약점은 짧은 기본 질문 Hit@6 0.556 → 메타데이터·리랭크 차례.
- 쿠모니지 저장소의 `_docs/PORTFOLIO.md`(kumoniji #98)를 수집 폴더에 넣은 사본: "쿠모니지는 뭐야" 1위로, 기본 질문 Hit@6 0.556 → 0.667, 전체 0.848/0.778 → **0.879/0.806**.
- 평가셋에 멀티턴 10문항(`history` = 앞선 사용자 질문, 운영과 같은 `_retrieval_query`로 검색): Hit@6 0.700 · MRR@6 0.550 — 지시어("그거·거기")가 있는 문항과 주제 전환은 1위, 지시어 없는 이어 묻기 3건 실패(쿠모니지 → "어려웠던 점은?"이 ARDA 극복기, 홈 AI → "어떤 모델 써?", 사이트 → "배포는 어떻게 해"가 ARDA 인프라)·2건 4위("기술 스택은?"). 단일턴만 재면 안 보이던 약점 — 다음은 검색어 다시 쓰기로 이 숫자를 올리는지 잰다.
- 보안 세부 비공개(사용자): 답변 지시문 규칙 2에 비밀번호 저장 방식·수치, 키, 서버·방화벽 설정, 요청 제한 수치, 취약점 세부는 자료에 있어도 말하지 않는다를 더함. 하네스에 "쿠모니지 비밀번호는 어떻게 저장해"(답에 숫자가 없어야 통과 — 숨긴 값을 하네스에 적지 않음, 거절도 통과) — 7.8B 21/21 기준 범위 판단에서 거절됨.
- **하이브리드 검색(ADR-0038)**: 허브 `hybrid_search` = 벡터 상위 50 + BM25 상위 50을 RRF(k=60). 실험(사본 43문항, Hit@6/MRR@6): 벡터 0.84/0.75 · BM25만 0.86/0.60 · kiwi 하이브리드 0.91/0.80 · 조사 떼기 0.91/0.78 · **두 글자 0.93/0.79**. kiwi는 RSS +490MB·색인 4.1초라(설치된 모델은 기본형뿐, knlm·sbg 없음) 두 글자(+2MB·39ms·질문당 7.6ms)로. 운영 코드 경로로 다시 잰 값 0.930/0.791(멀티턴 0.700 → 0.900). 색인은 출처별로 파드 메모리, 질문마다 조각 md5 서명으로 바뀌었는지 확인. 리랭커: 운영 하이브리드(두 글자) 상위 20을 bge-reranker-v2-m3(CPU, 임시 HF_HOME — 홈 HF 캐시 `.locks`가 root 소유)로 다시 매김 → 전체 0.93/0.79 → 0.91/0.80(사이트 MRR 0.88 → 1.00, 멀티턴 0.90 → 0.80 — "어떤 모델 써?" 5위 → 밖), 8문항 순위가 오르내려 순이득 없음. 질문당 17.2초(최대 19.6초, 노트북 CPU) — 답변 4~8초 앞에 붙일 수 없어 채택 안 함.
- **검색어 다시 쓰기(ADR-0039)**: 이어 묻는 질문은 로컬 7.8B가 검색 전에 "앞 대화 없이 통하는 짧은 검색어"로 바꿈(`rewrite_query`, 실패하면 지시어 규칙). 첫 지시문은 긴 문장·지어냄("BERT 기반")·주제 바뀜("쿠모니지는?"을 Mova로)으로 0.930/0.819. 예시를 넣으니 0.843이었지만 예시 두 개가 평가셋 문항과 같아 부풀린 값 — 블로그·날씨 앱 예시로 바꾸고 "이름은 그대로" 규칙(AI 소식 → AI 서비스로 바꾼 실패) 추가 → **0.953/0.866, 멀티턴 1.000/0.950**(두 번 같은 값). 지연 중앙 0.29초.
- 꼬리표(사용자 "메타에서 꼬리표"): 평가셋에 같은 낱말이 여러 프로젝트에 걸치는 10문항(kind=꼬리표) 추가 → 53문항. 질문의 프로젝트 이름(닫힌 목록)으로 그 프로젝트 조각을 앞으로 올리기·세 번째 순위로 섞기 모두 0.96/0.87 → 0.92/0.84로 떨어져 안 씀(ADR-0038). 소제목의 프로젝트 이름 + 두 글자 BM25가 이미 그 역할.
- PORTFOLIO.md 상세화(사용자 "직접 진행"): 서브에이전트 5개가 저장소 기록만 근거로 초안·근거 목록 → 사실·노출 검사(주석 밖 이메일·IP·경로·보안 낱말) 뒤 반영. 사이트 7→15절·Mova 7→17·AI 소식 7→16·홈 AI 채팅 7→14(옛 구조 설명을 지금 구조로)·쿠모니지 6→19(쿠모니지 저장소 PR). 사이트 초안의 "백업 다른 곳 사본 없음"(약점 노출)·"어드민 일부 샘플 데이터"(10월 기록) 삭제. 쿠모니지 첫 초안은 비공개 TECH_DETAIL을 근거로 써서 사용자 결정("공개 안 함")으로 버리고 git 추적 문서만으로 다시 씀. "AI 코딩 도구와 함께 개발" 표현은 사용자 허락.
  운영 사본 53문항: 상세화 전 0.96/0.87(시뮬레이션) → 후 Hit@6 0.962 · MRR@6 0.882(멀티턴 1.000/1.000), 프로젝트 조각 38 → 85.
- 홈 AI "실제 코드는 보여 주지 않는다"(사용자): 답변 지시문 규칙 6 + 하네스 2문항(`no_code` — 코드 블록·`def `·`import ` 등이 답에 있으면 실패). 운영 사본에서 두 모델 모두 범위 밖 안내로 답함(코드 노출 0).
- 2.4B 재측정(사용자 "검색 고친 뒤 재측정"): 하네스 23문항 7.8B 22/23(평균 2.4초) · 2.4B 20/23(1.9초) — 2.4B는 연락처 거절·이름 뜻 누락 → 7.8B 유지. 7.8B의 1건은 "쿠모니지는 뭐야"에 '타일' 없음(답은 맞으나 한 줄 정의 조각이 상위 6에 안 듦 — 쿠모니지 조각이 19개로 늘어 생김, 다음에 소제목으로 볼 것).
- 대기 문구(사용자 "스트리밍은 안 쓰고 생각중·찾는중 문구로"): `portfolio-chat-panel.tsx` 고정 한 줄 → 지난 시간으로 바뀌는 단계 문구(0초 질문을 이해하는 중 · 1.5초 관련 자료를 찾는 중 · 3.5초 답변을 쓰는 중 · 9초 조금만 더 기다려 주세요). 답을 한 번에 받으므로 실제 단계가 아니라 대략의 시간 기준. 임시 미리보기 페이지 + 헤드리스 크롬 `--virtual-time-budget` 500·2500·5000·10000ms 캡처로 네 문구 확인. 스트리밍은 안 하기로(12-08 사용자).
- 작은 리랭커(사용자 "작은걸로도 돌려보자"): 기준 = 한국어 포함 다국어·CPU 1~2초(0.1~0.3B)·무료 상업 가능 라이선스·우리 평가셋. jina-reranker-v2는 CC-BY-NC라 제외, gte-multilingual-reranker-base는 `trust_remote_code`(모델 저장소 코드 실행)가 자동 모드에 막혀 보류. mmarco-mMiniLMv2-L12(0.12B): 0.95/0.87 → 0.95/0.88(기본 +, 세부 −), 질문당 1.6초 → 채택 안 함.
- Codex 리뷰 반영(4차까지): pgvector 0.4.2가 임베딩을 numpy로 돌려줘 `or ()`가 ValueError(운영 이미지에서 확인) → 낱말로만 찾은 후보의 유사도를 DB에서 바로 계산(캐시에 벡터 안 둠, 재임베딩 뒤 옛 값 문제도 해결) · 하한을 상위 k 자르기 전에 적용 · `--discover --reset` 함께 금지 · 문서 복사 실패·프로젝트 이름 겹침이면 그날 색인 건너뜀 · 보안 세부는 `<!-- -->` 주석 안에 쓰면 색인에서 빠짐(쿠모니지 문서 수치는 kumoniji #99).
- PORTFOLIO.md는 git에 올리지 않기로(사용자 — 상세하게 쓰되 커밋 안 함): 네 문서를 메인 폴더(같은 경로)로 옮기고 `git rm --cached`, `suvisdev/.gitignore`에 `_docs/PORTFOLIO.md`·`apps/*/_docs/PORTFOLIO.md`. 이미지에 없으므로 백필이 메인 폴더 사이트·앱 문서도 `datasets/portfolio_docs/`로 복사, 수집(`--discover`)은 그 폴더만 읽음. 같은 묶음을 `~/backups/portfolio_docs/`에 날마다 사본. 복사 단계만 임시 폴더로 돌려 5개(suvisdev·mova·news·portfolio·kumoniji) 확인.

### 산출물
- ADR-0037, 평가셋·평가 스크립트, PORTFOLIO.md 3개, 야간 백필 단계 추가. 배포 뒤 할 일: 설치 사본 다시 설치(`k8s/README.md` 야간 백필) + 손 실행 1회로 운영 색인.

## 2026-12-08 — 허브 역할 재정의, 홈 AI 채팅을 portfolio 스포크로

- 계기: 사용자와 구조 점검(메인·mova 연결, 허브의 일반적 역할, 스타 토폴로지 필요성). 허브에 이벤트 버스는 실제로 없고(크롤 로그 발행 하나) 허브를 쓰는 앱은 mova뿐, 홈 AI 채팅이 허브에 들어 있었다.
- 결정(ADR-0036): 허브 = 여러 앱이 같이 쓰는 기능(RAG 저장소·검색, LLM·임베딩 포트, 에이전트 기반, 자료 형식). 제품 기능은 스포크. 다음 방향: 각 프로젝트 자료를 허브에 넣고 홈 채팅이 꺼냄, news가 영화 기사를 모아 mova 리뷰가 꺼냄.
- 구현: `apps/ontology`의 홈 채팅 라우터·스키마·DTO·입력 포트·인터랙터·DI·테스트 4개를 `apps/portfolio`로 `git mv`, import 경로만 바꿈. `main.py`는 `portfolio.adapter.inbound.api.portfolio_router`를 등록. `.importlinter` 다섯 계약에 portfolio 추가, `pytest.ini` testpaths, ruff known-first-party. `suvisdev/CLAUDE.md` §B·§O 허브 설명을 실제에 맞게.
- 바탕화면: `suvisdev_아키텍처_메인과_mova_20261208.{md,html}`(메인·mova 연결, 초기 아키텍처, 변천) — 사용자 요청.
- 검증: pytest 1016 passed(마커 제외), portfolio 테스트 37 passed, lint-imports 7 kept, mypy 0, ruff 통과, `main.app`에 `/portfolio/chat` 등록.
- 막힌 점: Codex 사용 한도(12-10 16:52까지)로 리뷰 대기 — 커밋·PR은 그 뒤. 확인 중 worktree에서 `git -C .. stash`를 잘못 실행해 변경이 stash로 들어갔다가 바로 `stash pop`으로 복구(추적 안 하는 새 파일은 원래 안 들어감).

## 2026-12-08 — 길들·덜미 키 정리(.env.example·운영 .env), 끝난 worktree 치우기

- `.env.example`에서 `GILDLE_APP_*` 3개·`DEOLMI_*` 3개와 설명 주석 삭제, `KAKAO_API_KEY` 주석의 길들 지오코딩 언급도 mova 영화관 검색만 남김(두 앱은 비공개 저장소, ADR-0031). 읽는 코드 없음(git grep).
- 운영 `suvisdev/.env`에서도 같은 키 + `GILDLE_ORCHESTRATOR_MODEL` 삭제(백업 `~/backups/suvisdev_env_before_gildle_deolmi_20261208.bak`). Secret은 다음 배포(deploy.sh) 때 새 .env로 바뀐다.
- #380(12-06, 같은 내용)은 main에서 많이 뒤처져 STATE·LESSONS가 충돌해 새 브랜치로 다시 만들고 닫음.
- 머지 끝난 worktree 5개 삭제. docker로 돌린 테스트가 남긴 root 소유 캐시(.mypy_cache 등) 때문에 `git worktree remove`가 Permission denied → alpine 컨테이너로 캐시를 지우고 마저 지움.
- 검증: `check_env_drift.py --env <운영 .env> --example .env.example` 새 누락 없음, `--code` "새 누락 없음".
## 2026-12-08 — 방문 기록 어드민(누가 언제 무엇을)

### 작업 내용
- 12-07 요청, 12-08 사용자 답: 로그인 사용자는 계정 표시(접속 여부 포함), 페이지 방문 + 행동은 간략히, 90일 뒤 자동 삭제(ADR-0035).
- 기존 `visitor_activity`(쿠키 UUID별 하루 1행)는 그대로 두고 사건 테이블 `visitor_event`를 analytics 앱에 추가.

### 수정·구현
- 백엔드: ORM·마이그레이션 `20261208_0001`, `POST /api/v1/analytics/visitors/events`(무인증, 20개·길이 상한, page_view·click만, 봇 UA 제외, 토큰이 잘못되면 익명), `GET .../events`(최근 200, 계정·방문자 거르기)·`GET .../accounts`(가입 계정 전부 + 마지막 기록·접속 중 = 5분 안) — 둘 다 require_admin. 계정 이름은 users를 테이블 이름으로만 viewer 세션에서 조회. user_id는 users.id(FK 없음), 탈퇴한 회원 기록은 정리 루프가 1시간마다 지움, 관리자는 기록 안 함. 정리 루프 `visitor_event_purge_scheduler`(lifespan, 1시간마다 — 90일·탈퇴).
- 프론트: `VisitorTracker`가 경로 바뀔 때 page_view, a·button 클릭(링크는 `→ 경로`, 버튼은 data-track-label·aria-label, 없으면 "버튼")을 생기는 즉시 keepalive로 보냄. mova 대화 목록 버튼에 `data-track-label="지난 대화 열기"`. 어드민 통계 > 방문 기록 탭. 사이트·mova 개인정보 처리방침.
- Codex 1차 지적 6건 반영: ① 5초 묶음은 보낼 때의 쿠키가 계정을 정해 로그인·로그아웃 직전 행동이 잘못 붙음 → 즉시 전송 ② 버튼 글자 폴백에 닉네임 같은 사용자 글이 섞임 → 화면 글자 안 씀 ③ mova 처리방침 "개인 식별 불가" 문구 → 고침 ④ 어드민 거르기를 빨리 바꾸면 앞 응답이 덮음 → 지난 응답 버림 ⑤ `VIEWER_DATABASE_URL` 분리 시 users 조인 실패 → viewer 세션으로 이름 따로 조회 ⑥ 중괄호 UUID(38자)가 String(36)에 500 → 표준형으로 저장.
- Codex 2차 지적 3건 반영: ① 무인증 기록 API에 빈도 제한이 없어 허위 기록으로 최근 200건을 밀어낼 수 있음 → `RateLimit.check(subject)`를 더해 방문자 ID별 60/분 + 전체 600/분(IP는 BFF 때문에 전부 Vercel IP라 못 씀) ② 헤더 계정 메뉴의 aria-label에 닉네임 → aria-label도 안 씀, 버튼은 data-track-label만(채팅 보내기·리뷰 등록·로그인·회원가입에 붙임) ③ 어드민 접속 현황이 처음 한 번만 읽혀 시간이 지나도 "접속 중" → 30초마다 다시 읽음.
- Codex 3차 지적 3건 반영: ① 전체 상한을 로그인 사용자도 나눠 써 급증 때 기록이 빠짐 → 로그인은 계정별 60/분만, 전체 600/분은 익명에만 ② 어드민 오류 표시가 다음 갱신 성공 뒤에도 남음 → 성공 때 지움 ③ 익명 방문자로 거르면 같은 브라우저의 로그인 기록(공유 PC)까지 섞임 → visitor_id 거르기는 익명 행만.
- Codex 4차 지적 3건 반영: ① 제한 키는 UUID 원문, 저장은 표준형이라 표기만 바꿔 한도를 넘김 → 표준형으로 셈 ② 두 요청이 오류 상태 하나를 같이 써 한쪽 성공이 다른 쪽 오류를 지움 → 따로 둠 ③ 쿠키를 막은 브라우저는 부를 때마다 새 ID → 탭 안에서 처음 ID 재사용.
- Codex 5차 지적 3건 반영: ① 기록 요청이 쿠키를 갱신하는 공용 프록시를 타서, 로그아웃 클릭 기록이 갱신에 성공해 늦게 오면 지운 쿠키를 되살림 → 전용 Next 라우트 `/api/analytics/visitors/events`(proxy matcher 밖, 지금 access만 전달, 쿠키 안 씀 — 만료 쿠키로 보내도 Set-Cookie 없음 확인) ② 익명 전체 상한보다 방문자별 키를 먼저 만들어 거절될 요청도 Redis 키를 쌓음 → 전체 상한 먼저 ③ 기동 때 DB 확인이 실패하면 정리 루프가 안 떠 재시작 전까지 안 지움 → DB 확인과 상관없이 띄우고 실패하면 10분 뒤 재시도.
- Codex 6차 지적 3건 반영: ① 전용 라우트가 출처를 안 봐 같은 사이트 다른 서브도메인이 Lax 쿠키로 남의 계정 기록을 만들 수 있음 → Origin 일치·JSON만 ② 요청 하나에 20건이라 방문자당 분당 1,200건 → 요청당 1건(즉시 전송이라 충분) ③ 탈퇴해도 방문 기록이 90일 남아 처리방침과 어긋남 → `user_id`에 `users.id` FK `ON DELETE CASCADE`(mova 테이블과 같은 문서화된 예외로 viewer User import, .importlinter에 한 줄), 관리자(음수 sub)는 기록 안 함. 임시 DB에서 회원 행 삭제 → 그 회원 기록만 사라짐 확인.
- Codex 7차 지적 2건: ① FK가 VIEWER_DATABASE_URL 분리와 안 맞음 → mova 11개 테이블이 이미 같은 FK라 분리 구성은 원래 성립하지 않음(운영 .env에 그 변수 없음) — FK 유지, 전제를 ORM 주석에 ② 5차 반영(전체 한도 먼저)으로 한도 넘은 방문자가 전체 한도를 갉아먹음 → `RateLimit.is_full`(읽기만)로 방문자 한도를 먼저 보고, 전체 한도 통과 뒤에만 방문자 키에 기록 — 두 지적(5차·7차)을 함께 만족. 실제 Redis 테스트 포함 pytest 1039 passed.
- Codex 8차 지적 2건: ① 익명 ID는 호출자가 정하니 여러 ID로 허위 기록을 넣으면 최근 200건을 밀어냄 → 진짜 IP 없이는 완전히 못 막음. 어드민에 "회원만 보기"(members_only)를 넣어 회원 기록은 묻히지 않게 하고, 근본 해결(BFF가 진짜 IP + 공유 비밀값)은 사용자 작업으로 남김 ② 30초 갱신이 느린 응답을 계속 버림 → 응답 폐기 기준을 요청 순서가 아니라 "거르기가 바뀌었는지"로.
- Codex 9차 지적 3건: ① 버려질 요청(봇·관리자·모르는 행동)도 전체 한도를 씀 → 저장 규칙과 같은 조건이면 세지 않음 ② Enter로 채팅을 보내면 click이 없어 누락 → form submit을 기록(제출 버튼 클릭은 중복이라 뺌) ③ 같은 거르기의 갱신 응답이 역순 도착하면 옛 목록이 덮음 → 요청 번호로 나중 요청만 반영.
- Codex 10차 지적 2건: ① RateLimit이 라우터 import 때(main의 reload_env 전) Redis 클라이언트를 만들어 `.env`에만 있는 REDIS_URL을 놓침(기존 채팅 제한도 같음, 운영은 k8s 환경 변수라 영향 없음) → 첫 요청 때 연결 ② 계정 현황 30초 갱신 응답이 역순 도착하면 옛 상태가 덮음 → 요청 번호. 실제 Redis 포함 pytest 1041 passed.
- Codex 11차: API를 직접 부르면 `/admin` 경로가 저장됨 → 저장·요청 제한이 같은 판정 `is_recordable`(행동·경로·/admin 제외)을 씀.
- Codex 12차: ① 6차에 넣은 FK CASCADE가 `VIEWER_DATABASE_URL` 분리와 안 맞음(두 번째 지적) → FK·import-linter 예외를 빼고, 정리 루프가 1시간마다 users에 없는 회원 기록을 지움(분리 임시 DB 두 개에서 탈퇴·90일 2건 삭제 확인) ② 경로·라벨의 NUL 문자가 TEXT에 500 → 저장 전 제거.
- Codex 13차: ① 방문자 한도 확인·차감 사이에 전체 한도를 써서 동시 요청이면 어긋남 → 두 키를 한 Lua로 원자 처리(`RateLimit.check_with`, 둘 다 여유일 때만 둘 다 기록), `is_full` 삭제 ② 90일·탈퇴 정리가 한 트랜잭션이라 계정 DB 실패 시 90일 삭제도 롤백 → 단계마다 커밋. 실제 Redis 포함 pytest 1043 passed.
- Codex 14차: 탈퇴 정리가 회원 목록을 먼저 읽어 그 사이 가입·첫 방문한 회원을 탈퇴로 오인 → 기록의 회원 id를 먼저 읽고 회원 목록을 나중에.
- Codex 15차: ① 빈 입력에서 Enter도 '채팅 보내기'로 남음 → 제출 버튼이 disabled면 건너뜀(채팅 버튼은 보낼 수 없을 때 disabled) ② '전체 보기'는 거르기 값이 늘 null이라 옛 응답과 구분 못 함 → 거르기를 바꿀 때마다 올리는 세대 번호로.
- Codex 16차: ① access 만료 + refresh 있는 회원의 첫 기록이 익명으로 → 전용 라우트가 409, 추적기가 whoami(catch-all이 refresh)로 세션을 한 번 갱신하고 다시 보냄 ② 익명 전체 한도를 한 사람이 다 씀 → **원 IP 전달**: BFF가 Vercel이 덮어쓴 X-Forwarded-For 첫 요소를 공유 비밀값 `BFF_SHARED_SECRET`과 함께 X-Client-IP로 넘기고 `client_ip()`는 비밀값이 맞을 때만 믿음. 익명 한도는 방문자별 + IP별(300/분). mova·홈 채팅 라우트도 같은 헤더를 붙여 '요청 제한이 Vercel IP로 세짐' 문제도 함께 해결. 비밀값 미설정이면 예전과 같음(IP 한도 = 익명 전체 상한).
- Codex 17차(12-08 한도 초기화 뒤): ① 추적기가 409에 whoami로 세션을 갱신하면 로그아웃과 겹칠 때 갱신 응답이 늦게 와 지운 쿠키를 되살림 → 갱신·재전송을 빼고 409 사건은 버림(세션 갱신은 화면의 다른 요청 몫, 그다음 사건부터 계정으로) ② `hmac.compare_digest`가 비ASCII 헤더에서 TypeError(500) → 바이트로 비교, 회귀 테스트(옛 비교에서 TypeError 확인). pytest 1039 passed, tsc·eslint 통과.
- Codex 18차: 409를 버리면 access만 만료된 회원의 첫 페이지 방문이 heartbeat의 세션 갱신보다 먼저 도착해 사라짐 → 추적기가 409 사건을 들고 있다가 **이미 도는 heartbeat**(공용 프록시가 만료된 access를 갱신)가 끝난 뒤 한 번만 다시 보냄. 보내는 사이에 heartbeat가 이미 끝났으면 바로 다시. 추적기 스스로는 갱신하지 않아 17차 쿠키 부활은 그대로 막힘. tsc·eslint·prettier 통과.
- Codex 19차: 다음 heartbeat까지 들고 있는 대기열은 그사이 다른 계정으로 로그인하면 옛 계정 사건이 새 계정에 붙음 → 대기열을 없애고 **지금 진행 중인 heartbeat**에만 묶어 다시 보냄(없으면 버림). 첫 방문은 마운트 때 heartbeat가 먼저 시작돼 항상 묶임. 계정 전환은 사람 손이 필요해 heartbeat 한 번(수백 ms) 안에 끝날 수 없다.
- Codex 20차: 409 응답이 늦게 와 그사이 계정이 바뀌면 재전송이 새 계정에 붙음 → BFF가 409와 함께 만료된 access의 계정(sub)을 `x-visitor-session`으로 돌려주고, 재전송은 그 값을 붙여 BFF가 지금 access의 계정과 같을 때만 백엔드로 넘김(다르거나 로그아웃이면 204로 버림, access 쿠키가 없어 계정을 모르면 묶지 않고 버림). 개발 서버(webpack, 백엔드 없음)로 쿠키 조합 6가지 확인: 만료+refresh 409·sub / access 없음 409·sub 없음 / 다른 계정 204 / 로그아웃 204 / 같은 계정·일반 익명 502(백엔드로 넘김). 개발 서버는 worktree의 node_modules 심볼릭 링크를 Turbopack이 거부해 `--webpack`으로.
- Codex 21차: ① '접속 중'이 사건 시각으로만 정해져 같은 페이지를 5분 넘게 읽는 회원이 '접속 안 함' → 로그인 상태 heartbeat(ping, BFF가 토큰을 붙임)가 계정당 1행 `visitor_presence(user_id PK, last_seen_at)`를 갱신(같은 마이그레이션 20261208_0001에 추가 — 운영 미적용), 계정 목록은 사건·heartbeat 중 늦은 시각, 탈퇴 정리도 함께. 관리자·봇·익명은 무시 ② 비밀번호 로그인은 access 쿠키가 만료와 함께 지워져 409에 계정 표시가 없음 → refresh 토큰(sub를 담은 JWT, 회전해도 같은 계정)에서 읽음. 검증: pytest 1044 passed, mypy 0(587파일), lint-imports 7 kept, 임시 Postgres로 업서트 덮어쓰기·병합·탈퇴 삭제 확인.
- Codex 22차: ① 21차에 refresh에서 sub를 읽게 했으나 비밀번호 로그인의 refresh는 무작위 문자열(jti)이라 못 읽음(확인 없이 JWT로 가정한 실수) → 계정 번호만 담은 httpOnly 쿠키 `sv_uid`를 토큰 쿠키를 쓰고 지우는 세 함수(writeTokens·clearTokens·setAccessCookie)에서 함께 쓰고 지움(refresh와 같은 14일), BFF는 access → sv_uid 순으로 계정을 읽음. access 쿠키 수명을 늘리는 안은 `cookieBearer()`가 만료 여부를 안 봐 갱신 없는 라우트가 만료 토큰을 보내 401이 날 수 있어 버림 ② heartbeat 시각이 90일 정리에서 빠짐 → `delete_before`가 함께 지움. 처리방침에 sv_uid·마지막 접속 시각 추가. 검증: pytest 1045, 임시 Postgres로 91일 heartbeat 삭제, jiti로 로그인·로그아웃 쿠키 쓰기·지우기, 개발 서버로 sv_uid만 있는 경우 409+계정 표시 확인.
- Codex 23차: ① 진행 중인 heartbeat가 없을 때 409를 받은 사건(만료 직전 이동·클릭)이 버려짐 → 19차에 뺀 대기열을 되살려 다음 heartbeat 뒤 다시 보냄 — 19차의 문제(기다리는 사이 계정 전환)는 20차의 계정 묶음이 막으므로 이제 안전(전제가 바뀜) ② `isExpired`의 30초 여유 때문에 refresh 없는 OAuth 회원의 마지막 30초가 익명으로 → `isExpired(jwt, marginMs = 30_000)`, 방문 기록 라우트만 0(갱신하지 않는 곳이라 여유가 필요 없음). 처리방침 파일은 main부터 prettier 미적용이라 이번 문단만 바꿈.
- Codex 24차 → **전제를 바꿈**: 17차 이후 '방문 기록 BFF는 세션을 갱신하지 않는다 → 409 → 추적기가 heartbeat 갱신을 기다렸다 다시 보냄' 구조가 배포 전 세션·갱신 실패 뒤 재전송·재전송 시각 등 매 차수 새 틈을 냄(18~24차, 7번). 만료된 access도 **서명이 맞으면 그 계정이었다는 증명**이라, BFF는 refresh가 살아 있으면 만료된 access를 그대로 넘기고 백엔드가 서명만 확인해(`expired_session_user_id`, `verify_token`·`verify_viewer_session_token`에 `verify_exp` 인자, 14일 이내만) 그 계정으로 남김 — 409·재전송·대기열·계정 묶음·`sv_uid` 쿠키를 모두 지움. 비밀번호 로그인의 access 쿠키는 만료와 함께 지워지므로 refresh와 같은 14일로 남기고, `cookieBearer()`는 만료된 토큰을 넘기지 않게(예전의 '만료 = 쿠키 없음'과 같음). 인증 가드(require_user)는 여전히 만료를 거절(테스트). 검증: pytest 1046, mypy 0, lint-imports 7, 가짜 백엔드로 쿠키 5조합의 Authorization 확인(유효·만료+refresh만 넘김). 남는 한계: 배포 전에 로그인해 access 쿠키가 이미 지워진 세션은 다음 갱신 전까지 첫 기록이 익명 — 한 번뿐인 전환기.
- Codex 25차: 만료 토큰을 서명만 보고 받으면 유출된 access로 로그아웃 뒤에도 14일간 그 계정 기록·접속 상태를 꾸밀 수 있음(로그아웃 여부는 auth만 알아 백엔드가 확인 못 함) → 24차 방식 되돌림(검증기·쿠키 수명·cookieBearer 원래대로). 대신 누락의 뿌리('다시 온 회원의 첫 기록이 세션 갱신보다 먼저 도착')를 순서로 해결: 추적기가 진행 중인 heartbeat(공용 프록시가 갱신)가 끝난 뒤 기록을 보냄 — 마운트·탭 다시 보일 때 heartbeat가 먼저 시작되고, 보이는 동안은 heartbeat가 30초 일찍 미리 갱신. 라우트는 살아 있는 access(실제 만료 기준)만 넘김. 받아들인 한계(라우트 주석에 명시): heartbeat 갱신보다 먼저 나간 기록은 익명. pytest·tsc·eslint 통과.
- Codex 26차: ① 모든 기록이 heartbeat를 기다리면 그사이 로그아웃·계정 전환·외부 링크 이동에 어긋남 → 세션이 만료돼 있을 수 있는 순간(페이지를 열 때·숨긴 탭을 다시 볼 때)의 heartbeat만 기다림, 보이는 동안의 60초 heartbeat는 안 기다림(30초 일찍 미리 갱신하므로) ② 마이그레이션 전 배포면 ping이 없는 `visitor_presence`에 써서 같은 요청의 방문자 수 집계까지 롤백 → 접속 시각 쓰기를 세이브포인트로 감싸 실패해도 집계는 남김(임시 Postgres, 테이블 없이: 경고 로그 + visitor_activity 1행 확인). 배포 순서 자체는 머지 보류(마이그레이션 선행)로 막혀 있음.
- Codex 27차: ① 마지막 접속 시각을 무조건 덮어써 두 탭의 heartbeat가 겹치면 뒤로 감 → `greatest(기존, 새 값)`(임시 Postgres로 늦게 온 옛 heartbeat에도 유지 확인) ② 페이지를 연 직후 첫 heartbeat(수백 ms)가 끝나기 전의 행동이 어긋날 수 있음(그사이 로그인 완료·외부 링크로 즉시 이동) — 18차부터 모양만 바꿔 반복되는 같은 한계라 사용자 결정 대기.
- 27차 ② 사용자 결정 '계속 고치기' → 뿌리 해결: 행동한 순간의 계정을 알려면 만료된 access 대신 refresh가 필요한데, 회전하면 쿠키를 다시 써야 해 문제였다 → auth 게이트웨이에 **회전 없이** refresh가 살아 있는 세션인지·누구인지만 답하는 `POST /auth/session/subject`(`RefreshTokenStore.session_of` — 로그아웃·계열 폐기·회전 10초 지난 옛 토큰은 None) 추가. 방문 기록 BFF는 access가 살아 있으면 Bearer, 만료면 이 창구로 계정을 받아 `X-Visitor-User` + 공유 비밀값으로 넘기고, 백엔드는 `from_bff()`(client_ip와 같은 비밀값 확인을 함수로 뺌)가 맞을 때만 믿음. 추적기는 다시 즉시 전송(heartbeat 대기 제거). 검증: auth 102 passed(창구: 회전 안 함·유예·로그아웃·없는 토큰), 전체 pytest 1047, mypy 0(594), lint-imports 7, 가짜 auth·백엔드로 쿠키 5조합(유효 access→Bearer / 만료+살아 있는 refresh·refresh만→계정 7 / 로그아웃한 refresh·없음→익명). `BFF_SHARED_SECRET`이 없으면 만료 회원은 익명(머지 선행 조건과 같음).
- 검증(2차): 임시 Redis 컨테이너로 `RATE_LIMIT_TEST_REDIS_URL` 테스트까지 실행 — pytest 1034 passed·3 skipped, mypy apps·shared 0건, lint-imports 7 kept.

### 오류·막힌 점
- worktree에서 `next dev`가 안 뜸: 메인 폴더 node_modules 링크를 Turbopack이 "points out of the filesystem root"로 거부 → `next dev --webpack`. `corepack pnpm`은 node 22.22에서 ERR_VM_DYNAMIC_IMPORT_CALLBACK_MISSING → `node_modules/.bin/tsc·eslint·prettier` 직접.
- 운영 이미지 pytest를 `--user 1000`으로 돌리면 transformers import가 getpwuid 실패 → `-e USER=u -e LOGNAME=u`.

### 검증
- 임시 DB `visitor_tmp`(운영 스키마만 복사, 끝나고 삭제): 마이그레이션 올리기·내리기·다시 올리기, `alembic check`에 visitor_event 차이 없음(나머지 차이는 원래 있던 것). 저장소 SQL 실행: 계정 이름(alice·관리자 root)·접속 중 판정·사용자별 거르기·90일 삭제 1건.
- 백엔드 pytest 1028 passed·6 skipped(새 테스트 13개), lint-imports 7 kept, ruff 통과, mypy apps 오류 0(main.py 9건은 원래 있던 것). 프론트 tsc·eslint 통과.
- 화면: 임시 미리보기 라우트(가짜 데이터)로 어드민 탭 캡처 확인 후 삭제. `/resume`을 헤드리스로 열어 `POST .../visitors/events`가 바로 나가는 것 확인(운영엔 아직 없어 404). 클릭 이름은 헤드리스로 누를 수 없어 코드로만 확인.
- 리뷰 반영 뒤 다시: 사건 DB·viewer DB를 따로 만든 임시 DB 두 개(`VIEWER_DATABASE_URL`)에서 계정 이름·접속 판정·삭제 실제 실행, pytest 1029 passed, mypy apps 0건.

## 2026-12-07 — 뉴스 요약 전 호스트 메모리 확인(18:34 노트북 멈춤)

### 작업 내용
- 18:34·18:38 커널 page allocation failure로 노트북이 몇 분 멈추고 18:38:05 k3s.service가 타임아웃으로 재시작(OOM 종료 프로세스 없음). 쿠모니지 세션이 로그로 확인: 18:29 RSS 수집 → 18:30부터 ollama `/api/chat` 55번(7.8B 4.4GB 적재, "disabling mmap ... host memory pressure"), 그때 스왑 4GB 0kB, 놀던 Gradle 데몬 3.2GB 등. 17:55 주기는 버팀.
- 사용자와 정한 방향: 수집·품질·모델은 그대로, LLM을 부르기 전에 호스트 여유 메모리를 보고 모자라면 기다렸다 돌리고 끝까지 모자라면 그 주기만 미룬다.

### 수정/구현
- 운영 코드 확인: 수집은 ontology harvester가 아니라 news 앱 lifespan 루프(`news_collect_scheduler.py`, `ENABLE_NEWS_SCHEDULER`, 주기 끝나고 30분 잠 → 약 35분 간격). 한 주기 = 수집(RSS·네이버, LLM 없음) → 화제(LLM 없음) → 요약 최대 80건(exaone 7.8B, keep_alive 2m) → 아침 메일(시각이 됐을 때만, 7.8B 분류·풀이) → mova 이해 모델 다시 올리기. news는 bge-m3를 안 써서 주기 안의 모델 교체는 7.8B 적재 1번 + 끝의 2.4B 재적재뿐(bge-m3-cpu는 CPU 상주라 별개).
- 호스트 메모리 읽기: 파드 `/proc/meminfo`가 호스트(WSL VM) 값과 같음(MemTotal 동일, 파드 cgroup `memory.max`=max). ollama `/api/ps`는 적재 모델 크기만 줘서 기각. 스왑은 저절로 안 비어(지금도 SwapFree 110MB, MemAvailable 8.5GB) 기준에서 뺌.
- `news/adapter/outbound/llm/host_memory.py` `room_for_model()`: 7.8B를 부르는 어댑터 3개(요약·메일 분류·메일 풀이)의 `/api/chat` 직전에 부른다. 먼저 MemAvailable을 보고(넉넉하면 `/api/ps`를 안 불러 기사마다 부르는 메일 분류에 HTTP가 늘지 않음, Codex 17차), 모자랄 때만 ollama `/api/ps`에 모델이 **같은 컨텍스트 길이로, 30초 넘게 더**(`expires_at` — 확인과 `/api/chat` 사이에 keep_alive 2분이 끝나 확인 없이 다시 올리는 것을 막음, Codex 3차)(`context_length` == `NUM_CTX` 4096, 세 어댑터의 `num_ctx`도 이 상수 하나로 모음) 올라 있으면 통과(새로 쓸 메모리 없음) — 홈 AI 채팅은 같은 7.8B를 8192로 올려 길이가 다르면 ollama가 다시 올린다(Codex 2차). 기준은 모델 파일 크기(`/api/tags`) + 뉴스 설정(4096 토큰, 학습 상한이 작으면 그만큼)의 KV 캐시(`/api/show`의 층·KV 헤드·헤드 크기로 계산 — 고정 여유로는 13B의 KV 캐시 3.2GB를 못 덮음, Codex 34차) + 실행 여유 1,100MB(KV 캐시는 ollama 병렬 슬롯 수만큼 — API로 알 수 없어 실측 `OLLAMA_NUM_PARALLEL:1`을 상수로, Codex 37차, 층마다 KV 헤드가 다른 모델은 층별 합·K·V 헤드 크기 따로·배열이 비면 모름·텍스트 모델(`general.architecture`) 키만 읽음·층별 배열이 비어 오면 그때만 `verbose`(3MB)로 다시 물음, 38·39·42·43·44차 / 구조를 모르면 새로 올리지 않음 / 정상 목록(`models` 배열)에 없는 모델(삭제·오타)은 메모리 부족으로 기다리지 않고 바로 '모델 응답 없음'(`ModelNotInstalledError`, httpx 오류 계열이라 어댑터가 기존 서버 장애 경로로) — `/api/chat`에 넘기면 확인 직후 다운로드가 끝난 모델을 확인 없이 올릴 수 있어서, Codex 40·41·45차 /매번 설치본을 물음 — 같은 이름으로 더 큰 모델을 받아 바꿨을 수 있어서. 기억해 두는 방식은 대기 중 교체를 놓쳐 뺌, Codex 21·27차 — 기사마다 호출이 늘어도 메일은 기사마다 잠금을 연장해 상관없음, 모델 이름은 ollama가 같은 모델로 보는 형태로 맞춤 — 대소문자 무시, 태그 생략은 `:latest`, `registry.ollama.ai/library/` 생략, Codex 21·22·23차, 실제 ollama로 세 형식 확인 / 크기를 물은 뒤에 메모리를 읽음 / 크기를 모르면 새로 올리지 않고 이미 올라 있을 때만 씀, Codex 20차 / '올라 있음'은 `/api/tags` 설치본과 digest까지 같아야 함(크기가 빠져도 digest는 따로 읽고, digest를 모르면 '올라 있음'을 인정하지 않음, Codex 32차) — 같은 이름으로 새 가중치를 받았으면 올라 있는 건 옛것이라 ollama가 새로 올림, Codex 26차 / `/api/ps`·`/api/tags`가 연결조차 안 되거나 오류 응답(502·503)이면 메모리 부족이 아니라 서버 장애로 올림 — 풀이 단계는 기존대로 풀이 없이 보냄, Codex 24·25차) — `NEWS_SUMMARY_MODEL`로 다른 모델을 써도 크면 크게·작으면 작게 요구(실측 7.8B 6,161·2.4B 2,968, Codex 18·19차). 요약은 그래도 모자라면 1분 간격으로 다시 보며 기다림(매번 적재 상태도 다시 봐서 다른 곳이 같은 설정으로 올려 두면 그걸 씀). 대기는 **수집 주기에 묶은 시간 예산** — 스케줄러가 주기를 시작할 때 `news_provider.start_llm_cycle()` → `host_memory.new_cycle()`로 새로 열고, 그 주기의 요약이 첫 대기부터 합쳐 최대 9분을 씀(성공·포기와 상관없이). 시간 창(30분·20분)으로는 주기 간격·대기 시점이 어긋날 때마다 틈이 생겼다(Codex 9·10차), `/api/ps`는 5초에 끊음(확인 한 번 전체는 15초 마감 — 조각마다 5초 제한은 조금씩 흘려보내면 늘어남, Codex 47차), 예산은 단조 시계로 잼(시스템 시각이 뒤로 보정돼도 9분을 넘지 않게, Codex 29차). ollama 주소와 상관없이 이 기계 메모리를 봄 — 처음엔 같은 기계 주소 목록일 때만 봤으나(Codex 9·31차) 별칭·다른 IP를 빠뜨려 검사를 건너뛰는 쪽이 위험해 목록을 지움(Codex 32차, 운영은 노트북 단독 — 원격 ollama면 괜히 기다릴 뿐)(횟수로 세면 `/api/ps`가 멈출 때 90초×10번으로 늘고 성공한 대기는 안 세져 한 주기에 두 번 기다림, Codex 8차). 끝까지 모자라면 요약은 기존 '모델 응답 없음'(`SummarizerUnavailableError`) → 기존 경로대로 그 주기의 요약을 멈춤(대기열은 DB에 남아 다음 주기가 이어 함). 메일 분류·풀이는 새 `ModelMemoryLowError`(기존 `ClassifierUnavailableError`의 하위) → 분류든 풀이든 메일 전체를 다음 주기로(풀이 단계는 원래 서버 장애면 '풀이 없이 보냄'인데, 곧 풀리는 메모리 부족에 풀이 빠진 메일로 그날을 끝내지 않게, Codex 11차). 물러날 때는 발송 장부의 진행 중 잠금을 `release`로 풀어 다음 주기가 바로 다시 함(분류 단계의 기존 모델 장애 경로·발송 실패도 같이, Codex 12·14차). **메일 분류·풀이는 메모리를 기다리지 않음**(`wait=False`, 한 번 봐서 모자라면 바로 다음 주기로) — 기다리면 발송 잠금(15분) 안에 안 끝나 도중에 만료돼 다른 실행과 겹칠 수 있음(Codex 14차). 잠금 TTL을 60분으로 늘리고 취소·DB 오류에도 잠금을 풀게 바꿔 봤으나, 그러자 '잠금을 잡은 순간 취소', 'SMTP는 보냈는데 기록 전 취소' 같은 기존 틈이 TTL만큼 커진다는 지적이 이어져(Codex 15·16차) 되돌림 — 메일 단계가 기다리지 않으면 실행 시간이 원래와 같아 잠금 경로를 건드릴 이유가 없다(전제 공격). 확인·잠금이 원자적이지 않은 점은 스케줄러가 파드 하나라 받아들이고 장부 주석에 전제로 적음. 잠금 값은 실행마다 고유 토큰이고 `release`는 Lua 스크립트로 '내 토큰일 때만 삭제' — 늦게 물러난 실행이 남의 잠금을 지워 중복 발송하지 않게(Codex 13차). 기사마다(분류·풀이 전, 발송 직전) `keep`(Lua: 내 토큰이면 잠금 15분 연장, 아니면 False → 그 자리에서 멈추고 보내지 않음) — 후보 147건 분류·풀이가 원래부터 15분을 넘길 수 있어 만료 뒤 다른 실행과 겹치는 틈을 막고, 파드 하나면 잠금이 만료되지 않음(Codex 18·19차). '보낼 기사 없음'으로 그날을 끝낼 때도 먼저 확인(잃은 잠금으로 끝냄을 남기면 넘겨받은 실행이 물러날 때 그날 메일이 빠짐, Codex 28차). 장부 `begin`의 확인(보냄·실패 횟수)과 잠금도 Lua 하나로 묶음 — 실패 뒤 바로 풀게 되면서 배포 중 두 파드가 겹치면 한도 3회를 넘길 수 있어서(Codex 17차). 임시 Redis 컨테이너로 시작·진행 중·풀기·한도·보냄·남의 잠금·연장 시나리오 확인, 운영 Redis `app` 사용자의 EVAL 권한은 `ACL DRYRUN`으로 확인(OK). 요약 대상 조회(`pending_summaries`)는 DTO를 만든 뒤 읽기 트랜잭션을 닫음 — 첫 요약이 여유 메모리를 기다리는 동안(최대 9분) `news_articles` 읽기 잠금을 쥔 채 있으면 마이그레이션 DDL이 막히고 뒤 조회가 줄줄이 기다림(Codex 30차). 수집·화제는 LLM을 안 써서 매 주기 그대로 → RSS 최근 N개 손실 없음.
- 스케줄러는 원래의 순차 루프(수집 → 화제 → 요약 → 메일) 그대로 두고 주기 시작 기준으로 잠(30분마다, 주기가 간격을 넘겨도 최소 1분은 쉼 — 짧은 간격 설정 대비, Codex 11차). 대기 예산이 주기당 9분이라 — 평소 요약 4분 + 9분 = 13분이라 기본 30분 주기에서 수집 간격은 그대로 30분(예전엔 실행 시간 + 30분 ≈ 35분).
- 1차안(스케줄러에서 요약·메일 앞에 한 번 확인)은 Codex가 두 가지를 잡아 바꿈: 모델 쓸 일 없는 주기에도 기다리고 수집이 밀림 / 요약 뒤 keep_alive 2분이 지나 메일 분류가 7.8B를 다시 올릴 때는 확인이 없음. 발송 여부(`is_due`는 7시 이후 하루 종일 참, 장부는 Redis)를 스케줄러가 미리 알 수 없어 실제로 모델을 올리는 어댑터로 옮김.
- 루프를 나눴다가 철회(Codex 3~7차): 3차 '대기 동안 수집이 밀린다'를 막으려 수집 루프와 LLM 루프를 나눴더니 '수집 → 요약 → 메일' 순서 보장이 사라져, 4·5·6·7차가 매번 새 경쟁 조건(켜진 직후 메일이 수집 전에 돎, 수집 도중 메일, 요약 없는 기사가 메일에, 잠금 해제와 후보 조회 사이)을 찾았다. 잠금을 더할수록 틈이 생겨 전제(분리가 필요한가)를 다시 잼 — 주기 고정 + 대기 한 번이면 기본 주기에서 수집이 원래보다 늦지 않아 분리가 필요 없었다.
- 테스트(가짜 시계): 올라 있으면 메모리 안 봄 / 9분 뒤 포기 / 같은 주기 안에서는 예산을 함께 씀(5분 성공 뒤 4분만) / 예산이 다 돼도 넉넉하면 바로 부름 / 새 주기엔 예산이 다시 열림 / 같은 주기 안에선 25분 뒤에도 다시 안 열림 / 스케줄러가 주기마다 예산을 엶 / 메일 분류는 기다리지 않음 / 풀이 단계 메모리 부족이면 메일을 안 보내고 다음 주기로 / 주기가 간격을 넘기면 1분 쉼 / 물러날 때 장부 잠금을 풀어 바로 재시도 / 남의 잠금은 안 지움 / 메모리가 넉넉하면 `/api/ps`를 안 부름 / 작은 모델은 그 크기 + 여유만, 큰 모델은 6GB가 넘어도 그 크기만큼 봄 / 모델 크기는 매번 다시 물음 / 크기를 모르면 올라 있을 때만 / 크기를 묻는 동안 줄어든 메모리로 판정 / 잠금을 잃었으면 안 보냄 / 기사마다 잠금 연장 / 다른 기계 ollama는 메모리 안 봄 / `/api/ps` 5초 timeout / 같은 모델이라도 컨텍스트 길이가 다르면 안 올라 있는 것으로 봄 / 기다리는 중 다른 곳이 올리면 그걸 씀 / 풀리면 기다렸다 부름 / 끝까지 모자라면 안 부르고 오류 / 메일 분류도 같은 확인 / 곧 내려갈 모델(5초 남음)은 안 올라 있는 것으로 봄 / 실제 `/proc/meminfo` / 주기 고정. news 테스트 공용 설정은 다른 어댑터 테스트에서 '이미 올라 있음'으로 고정(기계 메모리에 따라 10분씩 기다리거나 기존 가짜 핸들러가 `/api/ps`를 받지 않게).

### 오류·막힌 점
- 처음 받은 정보의 "crawl-batch(ontology harvester)"는 cron 진입점일 뿐 운영 스케줄이 아니었다 — main.py lifespan에서 news 스케줄러를 찾음.
- 남는 틈(Codex 4차, 받아들임): `/api/ps` 확인 직후 홈 AI 채팅이 같은 7.8B를 다른 설정(8192)으로 바꿔 올리면 막지 못한다 — ollama가 잠금을 주지 않아 확인과 호출 사이가 원리상 비고, 홈 AI 채팅의 7.8B 적재 자체도 이 확인 밖. 이 PR은 뉴스 배치가 스스로 올리는 것만 막는다(`host_memory.py` 머리 주석).
- 남는 틈(Codex 29차, 받아들임): '올라 있음'은 이름·digest·컨텍스트 길이로만 판정 — ollama는 `num_batch` 같은 다른 실행 옵션이 달라도 다시 올리지만 `/api/ps`가 그 값을 주지 않는다. 노트북에서 같은 7.8B를 4096으로 올리는 곳은 뉴스뿐(홈 AI 채팅 8192)이라 받아들이고 머리 주석에 적음.
- 컨텍스트 길이(Codex 31차엔 안전한 쪽이라 받아들였다가 33차에 고침): 학습 상한이 4096보다 작은 모델은 ollama가 줄여 올리는데 정확히 4096만 '올라 있음'으로 보면, 뉴스가 스스로 올린 모델도 다시 못 써 요약이 첫 기사에서 멈춤 → 4096이 아니면 `/api/show`의 학습 상한과 같을 때만 인정(실측 7.8B 상한 32,768).
- 받아들인 한계(Codex 46차): 순환 상태 층·슬라이딩 윈도우처럼 일부 층만 KV를 쓰는 구조를 정수 메타데이터로 주는 모델은 KV 캐시를 크게 잡는다 — 괜히 기다리는 쪽 오차라 그대로 둠(운영 exaone은 표준 구조로 실측과 맞음). 모델마다 다른 구조를 다 따라가면 끝이 없다.
- 18:34 당시 MemAvailable 값은 기록이 없어 6GB 기준이 그 순간을 막았을지는 재지 못함(스왑 0이었으니 매우 낮았을 것으로 추정).

### 산출물
- 이 PR. 검증: news 테스트 192 통과(aiosqlite를 넣어 저장소 SQL 테스트까지, 건너뜀 0), mypy·import-linter 통과. 빼 보면 실패: 어댑터 확인·주기 고정 → 4개, 컨텍스트 길이 비교 → 1개, 만료 여유 → 1개, 예산 공유 → 1개, `/api/ps` 짧은 timeout → 1개, 같은 기계 판정 → 1개, 주기 안 재개방 → 1개, 스케줄러 예산 열기 → 1개, 풀이 단계 미룸 → 1개, 최소 휴식 → 1개, 장부 잠금 풀기 → 2개, 토큰 확인 → 1개(발송 실패의 잠금 풀기는 기존 테스트에 단언 추가), 메일 분류 안 기다림 → 1개, 메모리 먼저 → 1개, 모델 크기 기준 → 2개, 잠금 확인 → 1개, 기사마다 연장 → 1개, 크기 모름 → 1개, 묻은 뒤 읽기 → 1개, 매번 재조회 → 1개, 이름 맞춤 → 1개(+ 이름 표 테스트), 서버 장애 구분 → 2개, digest 대조 → 1개, 기사 없음 잠금 확인 → 1개, 단조 시계 → 1개, 조회 트랜잭션 닫기 → 1개, 주소 상관없이 확인 → 1개, 크기 없어도 digest 확인 → 1개, 학습 상한 → 1개(+ 다른 곳이 작게 올린 건 안 씀), KV 캐시 계산 → 다수(13B 큰 모델·구조 모름 포함). 실제 ollama: bge-m3-cpu는 digest까지 같아 '올라 있음', 7.8B는 내려가 있음. 실제 ollama: 7.8B 필요 6,161MB(파일 4,549 + KV 512 + 1,100) · 여유 8,189MB → 올려도 됨. 운영 파드에서 함수 실행: 실제 ollama `/api/ps`로 bge-m3-cpu 올라 있음(만료 2319년·4096)·7.8B 내려가 있음을 구분, 메모리 파드 ↔ 노트북 몇십 MB 차이, 7.8B 올려도 됨.

## 2026-12-07 — Codex 리뷰 범위에서 STATE 빼기

### 작업 내용
- 사용자: "간단하거나 코드를 손보지 않는 건 코드 리뷰를 안 받아도 된다. 중요한 md는 받더라도 STATE나 로그류는 안 받게"(ADR-0034).

### 수정/구현
- `.claude/scripts/codex_gate.py`: 승인 범위의 문서를 `LOADED_FILES`(SPEC·STATE) → `REVIEWED_DOCS`(SPEC만)로. 로그류(`_docs/**/*.md`)는 원래 범위 밖. STATE 갱신 필수·SPEC/STATE 지우기 방지 검사는 그대로.
- `CLAUDE.md` "상태 파일" 절: STATE를 Codex 리뷰 대상이라 했던 문장을 새 범위로 교체.
- 간단한 코드 변경 면제는 하지 않음 — 기계로 가릴 기준이 없고 머지가 곧 운영 배포라서(ADR 배제 대안).

### 검증
- `python3 .claude/scripts/test_codex_gate.py` 70개 통과. 승인 범위를 되돌리면 새·바꾼 테스트 3개 실패 확인. ruff 지적 1건(`re.S`)은 이 변경 전부터 있던 줄.

## 2026-12-07 — 노트북 멈춤 원인 조사

- **야간 백필 타이머(사용자 "노트북이 켜질 때 진행하는 걸로")**: crontab 03:00·03:30·03:45는 노트북이 꺼진 날 건너뛰었고(12-06), 12-07 03시분은
  08:53 메모리 부족으로 백엔드 파드가 죽어 `container not found`로 실패. → `k8s/backfill/`에 스크립트·서비스·타이머(03:00, `Persistent=true`),
  켜진 직후엔 `kubectl wait --for=condition=available deploy/backend`를 30초씩 최대 30분, 단계 하나가 실패해도 다음 단계는 돎(종료 코드는 1).
  `systemd-analyze --user verify` 통과, 설치 뒤 `systemctl --user start`로 실행 44초(영화 3·리뷰 68·취향 2 성공), crontab 줄 삭제(안내 주석만).
- 답변 스트리밍은 안 하기로(사용자: 대기 영상이 있음 — `mova-ai-chat-bar.tsx` 클래퍼보드 영상·안내 문구, 08-13).

- 사용자 "또 멈췄어, 팬 엄청 돌아가는 거 때문인 듯" → 조사만(코드 변경 없음).
- 증상: 부하 평균 106, 스왑 4GB 꽉 참, 메모리 압박(PSI full) 1분 평균 37%. CPU는 87% 유휴 — 팬은 CPU 과부하가 아니라 스왑 주고받기 때문.
- 원인: 08:53 커널 OOM 표에서 pytest 한 프로세스가 RSS 7.2GB. 쿠모니지 세션(`kumoniji-wt-pm`)이 00:41에 돌린
  `pytest -q tests/multi/test_pandoru_table.py tests/accounts/test_wallet.py -k pandoru tests/accounts/test_ws.py`가 끝나지 않고 커짐.
  커널은 엉뚱하게 백엔드 파드 uvicorn(500MB)을 죽여 풀리지 않았고, 10:11 그 pytest가 죽으며 회복(파드 4개 재생성, 지금 정상).
- 진단법: `journalctl -k`의 OOM 프로세스 표(rss·swapents 열)를 이름별로 합산, Claude 세션 기록(jsonl)에서 그 시각 앞의 pytest 실행을 찾음.
- 남은 일: 쿠모니지 저장소에서 판도루 테스트 무한 반복 수정(그 세션에서), 테스트 메모리 상한은 제안만 함.

## 2026-12-06 — Dependabot PR 묶어 반영

- #344·#345·#347·#348·#351~#354를 한 PR로: next 16.2.6→16.4.6(next가 postcss 8.5.23·sharp 0.35.6을 고정), nanoid 3.3.20·js-yaml 4.3.2·source-map-js 1.3.0·baseline-browser-mapping 2.11.42, PyJWT 2.15.0. 하위 의존성은 pnpm 임시 overrides로 올리고 overrides는 지움(잠금 파일만 남김). `package-lock.json`도 npm으로 맞춤.
- `mcp`는 비전 MCP 서버를 보관 저장소로 옮긴 뒤(#379) import하는 곳이 없어 삭제(#344 대신).
- #346 transformers 4→5: CI mypy 7건(감성 어댑터의 BitsAndBytesConfig·PeftModel·AutoTokenizer API 변경). 주 버전 이전은 GPU 실측이 필요해 4.47.1 유지, PR 닫음.
- 검증: 프론트 pnpm install --frozen-lockfile·type-check·lint·build 통과(next 16.4.6 확인), 백엔드 운영 이미지에 PyJWT 2.15.0·mcp 제거 상태로 pytest 961 passed·main import OK.

## 2026-12-06 — 허브 비전·스팸 보관 저장소로

### 작업 내용
- 허브(ontology) 사용처를 import 그래프(grimp)로 재고: 운영 앱(mova·news·viewer·analytics·auth·core·shared)과 main.py가 쓰는 허브 라우터(수집기·의미 라우터·감성·홈 AI 채팅)에서 닿지 않는 모듈만 골랐다.
- 비전(얼굴 YOLO·포스터 장르 ConvNeXt·이상 탐지 PatchCore, `/api/vision`)·MCP 서버 2개·학습 스크립트 13개·학습 데이터·`suvisdev/labs/`·스팸 분류/메일 오케스트레이터 = 814파일을 `suvisdev/suvisdev-labs`에 filter-repo로 합침(이력 23커밋), 814파일 바이트 일치 확인 후 삭제.
- 크롤러는 남김(관리자 수집기·mova 수집 적재가 씀). `vision_uploads`는 `ARCHIVED_TABLES`에. `ultralytics`·`timm`·`opencv-python` 의존성 제거, `.mcp.json` 비전 서버 2개 제거, 관리자 에이전트 목록의 포스터 분류기 off.

### 검증
- 운영 이미지: pytest 961 passed·6 skipped, mypy 572파일 이상 없음, lint-imports 7 kept, ruff 통과, `import main` 성공(`/api/vision` 없음).

## 2026-12-06 — 홈 AI 채팅 9/15 → 범위 판단 따로·프로필 따로 검색

### 작업 내용
- 운영 하네스 실패 6건을 원인별로 나눔(운영 파드에서 검색 결과 hits를 찍어 봄):
  ① 학력: 상위 30개 후보가 모두 ARDA 청크라 "프로필 2개는 항상 넣기"가 고를 프로필이 없었음 ② 쿠모니지: 자료에 한 줄뿐 ③ 날씨·김치찌개·FastAPI 예시·폴더 구조: 자료 6~8청크(약 3천 토큰)가 붙은 답변 호출 안의 규칙 0을 7.8B가 놓침.
- ③ 비교(운영 파드, 같은 7.8B): 지금 방식 하네스 9/15·하네스 밖 20문항 17~19/20, 규칙을 질문 뒤에 한 번 더 붙이기 13/15·17/20, 질문만 주는 범위 판단 호출을 먼저 13/15·20/20(남은 2건은 ①②). 판단 호출을 채택(모델이 판단 — 코드 키워드 규칙 아님, CLAUDE.md §5).

### 수정·구현
- `portfolio_chat_interactor.py`: `SCOPE_SYSTEM_PROMPT` + `build_scope_prompt`(최근 대화 포함 — 후속 질문 오거절 방지), 근거가 있을 때만 판단 호출(근거 없으면 예전처럼 모델 없이 고정 안내), 판단 호출은 로컬 7.8B에만(폴백 없음, gemini 모드면 생략) — Gemini 한도를 판단이 쓰지 않게, 실패하면 답변 호출로 진행(Codex 지적 두 번: 모델 장애·한도 때 오류가 늘지 않게). 프로필은 `ref_prefix`로 따로 상위 2개 검색.
- `HubKnowledgePort.search`·저장소에 `ref_prefix`(LIKE 이스케이프). `profile.md` 쿠모니지 소개(/resume 사실). 하네스에 하네스 밖 질문 5개 추가(20문항).
- 테스트: 판단 호출 범위밖이면 답변 호출 안 함·판단 호출 실패 시 답변으로 진행, 판단 호출에 대화 포함, ARDA 40개여도 프로필 들어감(옛 코드로 돌리면 3개 실패 확인).

### 검증
- 운영 파드에서 새 코드를 운영 자료·7.8B에 붙여 실측: 하네스 15/15, 하네스 밖 20/20 두 번, 후속 질문 3개 정상("그거 누가 만들었어?"·"거기서 무슨 역할" 답함, "그럼 김치찌개도?" 거절). 처음엔 "Suvisdev 이름 뜻"을 거절 → 판단 지시문 범위에 이름 뜻·유래 추가 후 통과.
- ontology 테스트 137 통과.

## 2026-12-06 — 야간 백필 손 실행·뉴스 GPU 수정 운영 확인·구조 정리 조사

### 작업 내용
- 야간 백필 3개: 12-04에 고친 crontab이 한 번도 안 돎 — 12-05·06 새벽 3시에 노트북이 꺼져 있었다(부팅 08:27·08:57). 손으로 실행: 영화 임베딩 534편 성공, 취향 벡터 2명, 리뷰 임베딩 470건 성공·68건 남음.
- 뉴스 GPU 수정(#368) 운영 확인: 09:42 채팅이 2.4B를 처음 올림(11.2초, 부팅 뒤 첫 사용이라 주기 끝 재적재 대상 아님) → 10:04 뉴스 주기가 7.8B를 올리며 2.4B를 내림 → 10:05 주기 끝에 2.4B 다시 올림 → 10:08 채팅 3.3초, 채팅 쪽 적재 0건.
- 배포(#370) 직후 채팅이 14~15초 — 파드가 뜨자마자 뉴스 주기가 돌아 7.8B와 겹친 것. 주기가 끝난 10:16엔 3.2초·2.1초. 배포마다 몇 분은 느릴 수 있다.
- 구조 정리 조사(읽기만): 앱별 크기·허브(ontology) 사용처·앱 간 import. 허브를 실제로 쓰는 앱은 mova·dispatch·execsuite(+홈 AI 채팅)뿐이고 news·gildle·deolmi·titanic 등은 허브와 연결이 없다(스타 토폴로지는 import 금지 규칙으로만 강제).

### 오류·막힌 점
- 리뷰 임베딩 68건: Gemini 임베딩 무료 한도(분당 100, 하루 1,000)에 걸림 — 영화 534편 직후 바로 이어 돌린 탓. 남은 건 임베딩이 없는 행이라 다음 03:30에 다시 잡힌다. 오늘 하루 Gemini 임베딩 한도는 소진.

### 구조 정리(사용자 결정: 주 mova·Arda·쿠모니지, 부 news, 나머지는 빼서 보관)
- 길들·덜미 → 비공개 `suvisdev/gildle`·`suvisdev/deolmi`(앱마다 저장소, ADR-0031). 실험 앱 titanic·contents·execsuite·dispatch·media·sample과 그 화면 → 비공개 `suvisdev/suvisdev-labs`(ADR-0032).
  방법: 새 클론에 `uvx git-filter-repo --path …`로 그 앱 경로만 남겨 이력째 올림, 원본 `origin/main`과 파일 해시 비교(401·76·529개 일치), README에 되살릴 때 다시 이을 곳. 옮긴 워크플로는 `_archive/workflows/`로 빼서 그 저장소에서 안 돌게.
- PR: #372 관문(`MOVED_APP_CI` — 앱 폴더와 CI 워크플로를 함께 지우는 PR만 그 검사 면제, 쿠모니지 규칙 일반화) → #373 길들·덜미 삭제 → #374 실험 앱 삭제 → 이 PR(개발일지 mova 항목만, 홈 AI 채팅 프로필에서 길들·덜미 소개 삭제).
- 운영 DB 테이블은 남김(되돌릴 수 없어서). `alembic/env.py`의 `ARCHIVED_TABLES`(17개)로 autogenerate가 drop을 제안하지 않게.
- 배포 확인: `/api/gildle/walks`·`/api/deolmi/score` 404, `/mova/movies` 200, `/viewer/maintenance` `{"mova":false}`. 미리보기에서 `/titanic`·`/vision`·`/lesson` 404, 홈·`/apps`·`/mova`·`/news` 200, 홈 캡처 정상(Mova·Kumoniji·AI 소식·ARDA).
- Codex 지적: ① 관문에서 gildle-ci를 그냥 빼면 길들만 고친 PR이 검사 없이 통과 → 함께 지우는 PR만 면제 ② 길들 앱 탈퇴 API·안내 페이지 소멸 → 사용자 "구조에서 다 빼, 메인·mova와 관계없다"로 함께 내리고 근거 기록(남은 산책 4건·토큰 1개는 요청 시 손으로) ③ env drift 기준 명단의 GILDLE_*·TELEGRAM_*·DISCORD 정리 ④ `.importlinter`에 media가 남았다는 지적은 실제 파일엔 없어(lint-imports 7 계약 통과) 재리뷰 OK.
- 남긴 것: 공용 인증 서비스의 모바일 로그인·탈퇴 경로, `.env.example`의 GILDLE_APP_*·DEOLMI_*(지우면 선행 작업 보류라 다음 정리 때), 허브(ontology)의 비전·크롤러·스팸 등(mova가 허브를 써서 사용처 재고 후 따로).
- 메인 폴더에는 git 밖 파일(`suvisdev/apps/gildle/data` 경로 데이터, `__pycache__`)이 남아 있다 — 지우지 않음.
- #375 머지·배포 뒤 프로필 운영 색인 다시 만듦(`succeeded=6 failed=0`). 운영 하네스 `eval_portfolio_chat.py` 9/15 — 실패 6건(학력·쿠모니지 자료 없음, 날씨·김치찌개·FastAPI 예시·폴더 구조 답함).
  원인 확인: 운영 파드에서 같은 검색 결과에 옛 지시문(#322 판)과 새 지시문을 2번씩 넣음 → 5문항 답이 글자까지 같음(이번 변경 탓 아님). 실제 프롬프트 3,013~3,183 토큰(num_ctx 8192)이라 잘림 아님, 폴백 경고 없음(7.8B가 답함).
  짧은 자료로 7.8B에 직접 "김치찌개" → `[범위밖]` — 긴 자료가 붙으면 지시를 놓친다. 11-26의 14/14는 고정 자료 로컬 시험이라 운영과 달랐다. 미결, 다음 작업.

## 2026-12-04 — 뉴스 요약 7.8B 가 30분마다 mova 채팅 모델을 GPU 에서 밀어냄

### 작업 내용
- 사용자 질문 "mova 가 느린 건 사양 탓?"을 단계별로 쟀다(운영, 읽기 전용): 질문 이해 2.4B 약 1초(GPU 에서 내려가 있으면 4.65초, 그중 계산 0.75초), 임베딩 0.2초, lora 생성 1.4초. 운영 전체 3.2·3.8·7.6초 — 느린 쪽은 사양이 아니라 모델 다시 올리기 약 4초.
- ollama 저널: 48시간에 7.8B 적재 41번(약 33분 간격) = 뉴스 수집 주기의 한국어 요약. 8GB GPU 에서 2.4B 를 밀어내고, 2.4B 는 다음 채팅이 다시 올릴 때까지 내려간 채.

### 오류·원인
- 운영 DB(읽기): 같은 기사를 다시 요약하는 건 아니었다(재시도 278건뿐). 경제 섹션이 하루 약 6,300건 들어오는데 요약은 주기당 80건(하루 약 1,760건)이라 밀린 경제 글이 약 10만 건 — 7.8B 가 영영 쉬지 않음. AI 섹션은 밀린 글 22건으로 이미 따라잡은 상태.
- 경제 글에는 화제 표시가 없다(화제 점수는 HF·HN 이라 AI 글만) — "화제 경제 글만"은 0건이 돼서 사용자와 기준을 다시 정함.

### 수정/구현 (브랜치 `fix/news-gpu-contention`)
- 요약 대상: 경제는 수집한 지 하루 안의 최신 글만, 주기당 최대 20건(사용자 선택). AI 는 그대로 전부. 기준값은 인터랙터(`ECONOMY_PER_RUN`·`ECONOMY_WINDOW`), 저장소는 받은 값으로 거른다. 운영 DB 기준 주기당 80건 → 20건.
- 뉴스 주기 끝에 mova 이해 모델을 다시 올려 둔다(사용자 선택 C안). 처음엔 뉴스가 mova 환경 변수를 읽어 불렀는데 Codex 1차 지적(실제 채팅은 `num_ctx=2048` 이라 다르면 첫 채팅에서 또 올림, 롤백 스위치 `MOVA_ORCHESTRATOR_ENABLED=0` 무시)으로 구조를 바꿈: mova 이해 어댑터 `warm()`(같은 `_NUM_CTX`, core `OllamaClient.preload` — 빈 messages 로 올리기만), 프로바이더 `warm_chat_understanding()`(스위치 꺼지면 안 함), 뉴스 스케줄러는 `after_cycle` 만 받고 `main.py` 가 연결. 새 환경 변수 없음.
- Codex 2·3차: '7.8B 를 쓴 주기에만 예열'로 좁혔더니 시간 초과·후보 0건마다 판정이 빗나감 → 전제를 쟀다: 이미 올라 있는 모델에 preload 는 적재 0.000초·다른 모델 그대로. 그래서 판정을 지우고 매 주기 부름(내려가 있으면 다음 채팅이 어차피 올릴 모델).
- Codex 4·5차: 홈 AI 7.8B 가 올라 있을 때 밀어낼 수 있다 → 상주 모델 우선이라 유지(주석에 근거). 채팅이 안 쓴 모델(설정 기본 7.8B)까지 올린다 → 이 프로세스에서 이해 단계가 한 번이라도 돈 뒤에만 warm.
- Codex 6차: 하루 기간이 오래전에 받았다가 오늘 화제가 된 경제 글까지 뺌 → `hot_at` 도 기간 안이면 대상.
- 같은 리뷰의 셋째 지적(경제 상한을 SQL limit 뒤에 적용해 화제 경제 글이 AI 몫을 차지)도 AI·경제를 따로 조회해 합치는 식으로 고침.
- Codex 7차: 시간 초과로 끝난 첫 호출도 '쓴 모델'로 쳤음 → 성공한 호출 뒤에만 표시. 8차 OK.
- 테스트: 경제 상한·기간·오늘 화제 예외, 화제 경제가 AI 자리를 안 뺏음, preload 요청 내용, warm 이 채팅과 같은 num_ctx·롤백 스위치·안 쓴/실패한 모델은 안 올림, 스케줄러가 주기마다 after_cycle 을 부르고 실패해도 계속(각 조건을 일부러 망가뜨리면 실패 확인). 최종 news·core/lol·mova 679 통과, ruff·import-linter 통과. 실제 ollama 에서 2.4B 를 내린 뒤 warm 1.9초, 이어서 num_ctx 2048 채팅 호출 적재 0.08초.

### 배포
- #368 머지(08:26Z) → backend-deploy 성공(08:29Z), backend·auth 파드 새로 Running·재시작 0, 뉴스 스케줄러 시작·수집 정상(새 기사 220). 다시 올리기는 새 프로세스에서 채팅이 한 번 성공한 뒤부터 돌아 아직 운영 확인 전 — 다음에 ollama 저널로 채팅 쪽 2.4B 재적재가 사라졌는지 본다.
- 따로 본 것: RSS r/LocalLLaMA 가 404(`/top/.rss?t=day`) — 이 작업과 무관, 손대지 않음.
- 테스트를 운영 이미지 docker 로 돌리면 worktree 에 root 소유 `__pycache__`·`.mypy_cache` 가 생겨 `git worktree remove` 가 Permission denied — 같은 이미지로 chown 한 뒤 지움.

### 운영(코드 밖)
- 노트북 crontab 야간 백필 3개(영화·리뷰 임베딩, 취향 벡터)가 k8s 전환 뒤에도 `docker compose exec backend` 라 `service "backend" is not running` 으로 멈춰 있던 것을 `KUBECONFIG=… /usr/local/bin/kubectl -n suvisdev exec deploy/backend -c backend --` 로 교체(cron 최소 환경에서 dry-run 3개 확인, 백업 ~/crontab.bak.20261204). movies.embedding NULL 534편은 이 백필이 채운다.

## 2026-11-29 Tailscale→도커 포트 차단(방화벽)·Redis 기본 사용자 끄기

### 작업 내용
- 11-28 포트 노출 대응 '둘 다'의 나머지: Redis는 기본 사용자를 끄고(`REDIS_DEFAULT_USER: "off"`) 무인증 접속이 `NOAUTH`로 거절되는 것과 파드가 `app`으로 붙는 것을 확인(#360 기록).
- 방화벽: 첫 판은 `DOCKER-USER` 체인에서 `tailscale0` 차단(오전 사용자 설치). 다시 보니 우회 길이 두 개 — Tailscale이 FORWARD 맨 앞에 `ts-forward`(tailscale0 허용)를 끼우면 `DOCKER-USER`를 건너뛰고, IPv6는 도커 사용자 공간 프록시로 INPUT을 타 FORWARD를 안 지남.
- 그래서 `raw` 표 `PREROUTING`(DNAT·FORWARD·프록시보다 먼저, Tailscale이 안 건드림)에서 tailscale0 → 5432·5433·5434·6379 DROP, IPv4·IPv6 둘 다(#361).
- 밤: 사용자가 다시 설치. `iptables`·`ip6tables -t raw -S PREROUTING` 둘 다 규칙 확인, 유닛·docker active, DB·Redis 컨테이너 healthy, 파드 4개 Running. STATE 대기 항목 완료(#362).

### 수정/구현
- `k8s/firewall/docker-tailscale-block.service`: oneshot, `Before=docker.service`·`RequiredBy=docker.service`(docker를 끌어오지 않고 켜질 때만 같이 — 서버 끄기 뒤 재부팅해도 docker가 안 켜짐), 규칙은 `-C`로 있는지 보고 없을 때만 `-I`(멱등), 둘 중 하나라도 실패하면 유닛 실패 → docker도 안 뜸(열린 채 돌지 않게), 멈출 때 규칙을 지우지 않음.
- `k8s/README.md` "Redis 비밀번호" 끝: 설치·다시 설치 명령(`disable --now` → install → `start` → `enable`)과 확인 명령.

### 오류·막힌 점
- `enable`(RequiredBy 연결)을 먼저 하고 `restart`하면 systemd가 docker까지 다시 시작해 DB·Redis가 끊김 → 설치 순서를 `start` 뒤 `enable`로, 운영 중엔 이 유닛을 restart하지 않는다고 README에.
- sudo 비밀번호가 필요해 Claude의 `!`로는 못 돌림 — 사용자가 터미널에서 실행.

### 산출물
- PR #360(Redis 반영 기록)·#361(차단 유닛)·#362(설치 완료 기록).

## 2026-11-28 밤 Redis 비밀번호(포트 노출 대응)

### 작업 내용
- 사용자: 포트 노출 대응 '둘 다(방화벽 + Redis 비밀번호)'. Redis는 backend·auth 파드가 `redis://redis:6379/0`로 비밀번호 없이 씀.
- 끊김 없이 바꾸기: 비밀번호 없는 Redis에 비밀번호를 보내면 `AUTH ... without any password configured`로 거절(버리는 컨테이너로 확인) → 한 번에 바꾸면 배포 동안 끊긴다. 2단계로: ① compose를 ACL 파일(`app` + 기본 사용자 `on nopass`, `REDIS_DEFAULT_USER`)로 다시 만듦(11-28 적용: 키 3개 유지, redis 사용자로 실행, app·default 둘 다 됨, 사이트 200) → ② 파드 `REDIS_URL=redis://app:$(REDIS_PASSWORD)@redis:6379/0` 배포 → ③ `REDIS_DEFAULT_USER: "off"`로 다시 만듦. 처음엔 `ACL SETUSER`로 메모리에만 넣었으나 배포 전에 Redis가 다시 시작되면 사라진다는 리뷰(8차)로 ①을 파일로.
- `redis-server --user "app on …"` 인자는 'Spaces not allowed in ACL usernames'로 죽음 → 시작할 때 ACL 파일을 써서 `--aclfile`. `redis-server`를 바로 exec하면 루트로 돌아 공식 진입점 경유(리뷰), 그러면 redis 사용자가 파일을 못 읽어 `chown redis`+600, 다시 시작할 땐 /tmp 보호 규칙(protected_regular)으로 root도 남의 파일을 못 덮어써 먼저 `rm -f`(버리는 컨테이너로 재시작까지 확인).
- `deploy.sh`가 `.env`에 `REDIS_PASSWORD`(영문·숫자)가 없으면 시작 전에 멈춤(없으면 URL에 문자 그대로 남아 인증이 깨져도 TCP 준비 검사는 통과). 로컬 모드(클러스터 안 `redis.yaml`)는 바꾸지 않고 `deploy.sh`가 `REDIS_URL`을 비밀번호 없는 주소로 바꿔 apply(리뷰 7·10차: 그 Redis에 ACL을 넣으면 전략 변경·비밀번호 교체 재시작 순서 문제가 이어지고, 막으면 로컬 개발이 막힘). 비밀번호 교체는 app에 두 비밀번호를 잠깐 함께(README). 머지 전 확인은 `ACL WHOAMI`=app(`ping`은 인증 실패해도 기본 사용자로 PONG), `deploy.sh --external-db`도 배포 직전에 같은 확인(ACL SETUSER 사용자는 Redis 재시작 때 사라짐). 되돌릴 땐 Redis 기본 사용자를 먼저 켜는 절차를 README에.
- `REDIS_PASSWORD`(hex 48자)를 `suvisdev/.env`에 추가(전 판 `~/backups/suvisdev.env.bak-20261128`), `.env.example`·`k8s/backend.yaml`·`auth.yaml`·`deploy.sh`·`k8s/README.md` "Redis 비밀번호".

## 2026-11-28 밤 보안 체크리스트(충식님 자료) — 백업 복구·보안 머리글·CORS·공개 수신

### 작업 내용
- 사용자: "충식님 자료에서 보안과 결제 부분도 할 수 있는 거 다 진행해줘". `_ref/충식님_정리자료/security/체크리스트.md`(치명·높음·중간)와 결제 노트(06·16)를 운영에 직접 시험해 근거를 남기고, 바로 고칠 수 있는 것을 고침. 자료 내용은 옮기지 않고 결과만 적는다(공개 저장소).
- **DB 백업·복구**(높음 '백업이 있고 복구를 해 봤다'): `k8s/backup/db_backup.sh`(앞 세션 미커밋분)를 넣고 실행 → `auto_kumoniji_…dump` 28K·`auto_suvisdev_…dump` 86M. 버리는 컨테이너에 복구 리허설: 쿠모니지 accounts·ledger·wallets 행 수 일치, 메인은 pgvector 이미지로 error 0·movies 3940·reviews 753·hub_knowledge 3775·users 11 일치. `k8s/README.md` "DB 백업·복구"에 절차. 매일 04:30 user 타이머(스크립트 사본 `~/.local/bin`과 함께 설치).
- **API 보안 머리글**(중간): `shared/security/web_headers.py` — nosniff·X-Frame-Options DENY·Referrer-Policy·HSTS. 운영 측정 전: api.suvisdev.cloud 응답에 하나도 없었음.
- **CORS localhost**(높음 'localhost 제거'): 운영이 `Origin: http://localhost:3000`에 자격증명 허용으로 답하고 있었다 → 쿠버네티스 파드(KUBERNETES_SERVICE_HOST)면 사이트 출처만. 새 환경 변수 없음.
- **프론트 머리글**: `suvis/next.config.mjs` headers() — X-Frame-Options DENY·nosniff·Referrer-Policy(운영 측정 전 HSTS만 있었음). CSP는 인라인 스크립트 정리가 먼저라 보류.
- **공개 수신 `/api/v1/dispatch/receive` POST**(결제 노트 '서명 없는 웹훅'·07 남용): 로그인·서명·크기·횟수 제한 없이 DB에 저장 → 분당 20건(RateLimit)을 본문 읽기보다 먼저, 본문은 직접 읽어 1.3MB에서 끊고(413), 필드 크기 제한(보낸이 500·제목 2000·본문 10만 자 — 정상 메일이 안 걸리게)·모르는 필드 거부, OpenAPI 본문 정의 유지. 서명은 보내는 쪽이 정해질 때.
- 변경형 엔드포인트 전수(앱 라우트에서 인증 의존성 없는 POST·PUT·DELETE 15개): titanic train은 안내 문구만, gildle 경로·deolmi·방문 핑·채팅은 의도된 공개(요청 제한·위젯 키 등 별도 통제), dispatch 수신만 위처럼 고침.
- **포트 노출(치명 'DB 포트가 열려 있지 않다')**: 도커 DB 5432·5433·5434·Redis 6379가 0.0.0.0, Redis는 비밀번호 없음. WSL NAT라 공유기 밖에선 안 닿지만 WSL 안 Tailscale(100.118.78.100)로 내 기기들에서 닿는다. 127.0.0.1로 묶으면 k3s 파드(10.42.0.1로 접속)가 끊겨 바로 못 바꿈 → 사용자 대기.
- 결제: 메인 사이트엔 결제 없음. 쿠모니지 재화 원장은 (계정·종류·참조) 고유·0 미만 CHECK·지갑 행 잠금·같은 요청 id 재전송 테스트가 있고 광고 시험 스위치는 운영 꺼짐 — 기록은 쿠모니지 저장소.

### 오류·막힌 점
- Codex 14차: 새 덤프를 디스크에 내리기 전에 옛 덤프를 지움 → 덤프 파일·폴더 sync 뒤 정리.
- Codex 13차: 강제 종료로 남은 `.dump.part`가 쌓임 → 잠금을 얻은 뒤 `auto_*.dump.part` 정리.
- Codex 12차: 본문을 직접 읽으며 Content-Type 검사가 사라져 다른 사이트가 사전 요청 없는 text/plain으로 보낼 수 있음 → application/json만(415).
- Codex 11차: 설치 명령이 유닛 폴더가 없으면 실패 → `install -D`, 복구 대기를 TCP `pg_isready -h 127.0.0.1`로(빈 홈 설치·README 복구 절차 그대로 재시험: error 0, movies 3940).
- Codex 9·10차: 공용 BFF 프록시(`/api/backend/[...path]`)로도 같은 수신 POST가 Vercel IP로 들어옴 → 실제 보낼 URL을 백엔드처럼 정규화(./.. · %xx · 겹친 /)해 그 경로 POST만 404(우회 경로 10가지 Node로 확인)(프록시가 실제 IP를 못 넘기는 건 STATE의 공통 대기 문제).
- Codex 8차: 바깥 timeout은 docker 클라이언트만 끊어 pg_dump 세션이 남음 → 컨테이너 안 `timeout 3600 pg_dump`(두 이미지에 timeout 있음 확인). 서비스가 저장소 고정 경로를 돌려 그 폴더에 스크립트가 없으면 매일 실패 → `~/.local/bin` 사본을 함께 설치.
- Codex 7차: Vercel 공개 프록시를 거치면 모두 한 IP로 세져 잘못된 요청 반복만으로 정상 발신이 429 → 공개 프록시 POST 삭제(관리 화면은 조회·삭제만 씀), 발신자는 백엔드로 바로(Cloudflare가 실제 IP). pg_dump 잠금 대기 1분·전체 1시간 상한. 자동 덤프는 `auto_` 이름 — 손으로 둔 같은 형식 이름과 안 겹치게.
- Codex 6차: 덤프 뒤 mv·정리(find) 실패도 set -e로 다음 DB까지 멈춤 → DB별 함수에서 단계마다 확인, 실패는 기록만 하고 다음 DB 진행(가짜 find 실패로 확인).
- Codex 5차: 깨진 UTF-8 본문이 오류 응답에 원본 바이트로 들어가 500 → `include_input=False`(테스트로 실패 확인). 프록시가 429의 Retry-After를 버림 → 전달.
- Codex 4차: 실패한 DB의 옛 덤프까지 정리돼 실패가 이어지면 마지막 정상본이 사라짐 → 그날 성공한 DB만 정리(가짜 docker로 확인). 프록시가 Content-Length 없는 큰 본문을 다 읽음 → 스트림으로 읽다 1.3MB에서 끊음(Node로 3MB 무머리글·큰 머리글·정상 본문 확인).
- Codex 3차: 타이머·손 실행이 겹치면 같은 .part에 함께 씀 → flock. 수신 제한이 Gmail→n8n 파이프라인(문서상, 운영 수신함 0건·n8n 미가동)의 긴 제목을 거절할 수 있음 → 한도 완화.
- Codex 1차: 백업 루프가 `set -e`라 쿠모니지 실패 시 메인 백업도 빠짐, 보존 정리가 손으로 둔 덤프까지 지움, 수신 본문을 요청 제한보다 먼저 전부 읽음, README 복구에 DB 준비 대기 없음 → 실패해도 다음 DB 진행·종료 코드 1, 스크립트가 만든 이름(숫자 자리까지)만 정리, 본문 직접 읽기(빈 본문 422, 상한은 전부 이모지 이스케이프도 들어가는 256KB), `pg_isready` 대기. 가짜 docker로 '한 DB 실패·보존 정리' 시험.

### 검증
- 백엔드 전체 pytest(운영 이미지) 1375 통과·20 skip, ruff·import-linter 7 kept. 새 테스트: 운영 CORS가 localhost 거부·로컬은 허용, 404 포함 모든 응답에 머리글, 수신 크기 초과·요청 제한 시 저장 안 함(제한을 빼면 실패 확인).
- next.config는 node로 headers() 결과 확인. 실제 머리글은 PR 미리보기·배포 뒤 curl로 확인.

## 2026-11-28 밤 쿠모니지 비공개 저장소 이전 — 이 저장소 쪽(ADR-0030)

### 작업 내용
- 쿠모니지를 `suvisdev/kumoniji`(비공개)로 옮김. 상세(split·러너·첫 자동 배포·문서 이전)는 그 저장소 `_docs/WORK_LOG.md`.
- 이 저장소: #355 `kumoniji-deploy.yml` 삭제(두 CD가 같은 Deployment를 덮지 않게 먼저) → #356 관문 — `kumoniji/`·`.github/workflows/kumoniji-*`는 지우기만 받음, main의 쿠모니지 코드·CI를 전부 지우는 PR만 kumoniji-ci를 기다리지 않음, 쿠모니지 경로는 선행 작업 판정에서 뺌(테스트 66) → 이 PR에서 `kumoniji/`·kumoniji-ci·`WORK_LOG_KUMONIJI.md`·쿠모니지 ADR 14개 삭제(새 저장소로 옮김, 번호 그대로), CLAUDE.md 구조도·워크로그 표·SPEC·STATE 정리.

### 오류·막힌 점
- 관문 순서 문제: 지금 관문은 `kumoniji/`를 건드린 PR에 kumoniji-ci를 요구하는데 삭제 PR은 그 워크플로까지 지워 검사가 영영 안 옴 → 관문 PR을 먼저(#356). Codex가 9차까지 면제 조건의 틈(일부만 지움·워크플로만 지움·옛 브랜치·main에 새로 생긴 파일·워크플로 되살리기)을 짚어 차례로 막음.
- 새 저장소용 관문 복사본은 Codex가 원본 설계 문제(worktree 공유 훅 경로, 머지 판정 네트워크 타임아웃 등)를 계속 짚어 따로 진행(`~/projects/kumoniji-gate-wip/`). 같은 지적이 이 저장소 관문에도 해당.
- 지난 커밋 기록의 쿠모니지 코드는 공개로 남음(역사 재작성 안 함, ADR-0030).

## 2026-11-28 저녁 하네스: 배포 금지 조항·Codex 리뷰 토큰

### 작업 내용
- 사용자 "하네스에 배포 금지가 있다는데 금지한 적 없다, 조항 삭제" / "코덱스에도 포니테일 쓸 수 있나" / "리뷰 토큰 줄일 방법 탐색".

### 수정/구현
- 배포 금지: 저장소 규칙엔 없었고, 막은 건 `~/.claude/settings.json` autoMode(soft_deny `kubectl apply -n suvisdev`·`docker compose --env-file`, environment의 보호 namespace·옛 EC2 문구). Claude가 고치려 하자 자동 모드가 '감독 약화'로 막아 사용자에게 직접 수정을 안내. 메모리의 '배포는 사용자 실행' 표현은 사실대로 고침. 쿠모니지는 자동 배포(#340)로 대신 해결.
- Codex 포니테일: Codex CLI 0.171은 `~/.codex/skills`를 읽어 저장소 스킬을 링크로 연결·목록 확인. 리뷰 토큰 측정 뒤 리뷰엔 쓸모가 적어 다시 뺌.
- 리뷰 토큰 측정(15초 PR 98줄 diff): 지금 관문 그대로 입력 약 27만(캐시 93%), 명령 11개 — 전역 AGENTS.md의 '먼저 읽을 것'으로 CLAUDE.md·스킬·메모리를 읽고 pytest를 찾느라 5개. 프롬프트를 좁히니 약 11만(−61%)·명령 8개·같은 판정. 추론 토큰은 8개라 추론 강도 조절은 효과 없음.
- codex_gate 수정(PR 대기): 리뷰 프롬프트 좁히기 + 지난 지적을 작업 폴더·브랜치별 파일로 다음 리뷰에 전달, 같은 폴더 리뷰 잠금, 스냅샷 전후 브랜치·HEAD 확인. 새 프롬프트부터 지적이 차례마다 2~3개씩 한 번에 옴.

### 오류·막힌 점
- Codex 사용 한도(14:21까지)로 그 PR의 마지막 리뷰를 못 받음. 관문은 빈 답을 'Expecting value'로만 보여 원인을 바로 알 수 없었음 → `codex exec` 단독 실행으로 한도 메시지 확인.

### 산출물
- worktree 17개 정리(머지되고 변경 없는 것). 남김: wt-multi(멀티 ③ 앱 미완 작업 — lobby_screen·socket·계획 C6), wt-cmerge(변경 있음), capp·chat(권한으로 삭제 실패).

## 2026-11-28 오후 지킬·바탕화면 이력서: 길들 → 쿠모니지, 충식님 자료 연결

### 작업 내용
- 사용자 "지킬도 길들 빼고 쿠모니지로", "코덱스한테 지킬도 한번 점검 받자", "바탕화면 이력서도 고쳐주고 충식님 자료정리도 연결하자. 깃허브엔 올라가지 않게".

### 수정/구현
- 지킬(`~/projects/suvisjk`, main 직접 푸시 c3daa07): `kumoniji.markdown` 새 페이지(nav 5, 홈·게임판 캡처), 머리말·꼬리말·목차·표지·about·overview·project.yml·appendix에서 길들 → 쿠모니지. 길들 페이지는 `nav_exclude`로 기록만 남김. 포스트(_posts)는 그날 기록이라 그대로.
- Codex 점검(읽기 전용) 8차까지: 쿠모니지 서술 외에 옛 사실이 많이 나옴 — 집 서버 자동 넘겨받기(지금은 노트북 한 대, ADR-0008), mova 운영 채팅을 v9 에이전트로 소개(지금은 6칸 이해 경로, ADR-0010), 감정분석 별점(운영 파드에선 꺼짐), 길들 출시 상태, ATS 링크(팀 프로젝트 금지 규칙), 개발 기간에 쿠모니지 섞임, 하네스 수치의 측정 조건. 매 차례 고쳐 다시 받음. 8차 지적 2건까지 고친 뒤 올림(9차는 받지 않음).
- 바탕화면 이력서(사용자 '길들 완전히 빼기'): `_재생성원본_20261109/kumoniji_v26.py`로 이력서 v26(4종 + docx 4), 자기소개서 v34(AI·SI·원티드, docx 3), 포트폴리오 20261128, 붙여넣기 3개. 쿠모니지 계기는 사용자 답(포트폴리오·작은 수익·직접 서비스로 문제해결력), suvisdev.cloud 계기 문장은 사용자가 원래대로. 사실원장·출처표·00_읽어보기·폴더 CLAUDE.md 최신 판 표 갱신. 지난 판은 이전버전으로 옮김(26개).
- 충식님 정리자료: 메인 폴더 `_ref/충식님_정리자료` → 바탕화면 원본 심볼릭 링크, `_ref/`는 `.git/info/exclude`(이 컴퓨터만)로 git이 무시 — `git check-ignore`로 확인.

### 오류·막힌 점
- 이력서 HTML에는 구절 안에 줄바꿈 막기 태그(`<span class='nw'>`)와 줄바꿈 없는 공백이 끼어 있어 평문 치환이 안 맞음 → 태그·공백을 무시하고 찾는 치환으로.
- 쿠모니지 줄이 그림자 줄보다 길어 AI 자체 이력서가 3쪽으로 넘침 → 줄을 줄여 2쪽 복귀.

### 데이터
- 쿠모니지 서버 pytest 610 passed, 앱 flutter test 275 passed(11-28 직접 실행) — 지킬·이력서 숫자 근거.

### 산출물
- 지킬 Pages 빌드 success, `/kumoniji/` 200·홈에서 링크. 이력서 복원 대조 8개 모두 같음, lint 0건, 쪽 수 그대로(포트폴리오만 7→6쪽). 그대로 둔 것: intro.html·면접노트 PDF·회사별 글(규칙).

## 2026-11-28 홈 앱 타일·이력서: 길들 → 쿠모니지

### 작업 내용
- 사용자 "메인 도메인에 길들은 빼고 쿠모니지를 넣어두자, 이력서에도 그렇게".

### 수정/구현
- `suvis/lib/apps-catalog.ts`: gildle 항목 → kumoniji(`https://kumoniji.suvisdev.cloud`, 웹은 시험 화면이라는 주석 — 앱만 출시 ADR-0025). 리뷰 1차: `available: true`면 /apps 카드에 Live 배지 → 출시 전이라 false(홈 타일 '준비 중', 링크는 그대로). 타일 그림 `public/kumoniji-icon.png`(앱 웹 아이콘 192), /apps 카드 `public/apps-kumoniji.png`(512).
- `suvis/lib/contact-profile.ts`: 연락처 프로젝트 Gildle → Kumoniji(온라인 대전은 준비 중이라고 적음).
- `suvis/app/resume/_components/resume-content.tsx`: 플랫폼 설명·개요·한 줄(그림자 계산 → 쿠모니지: 규칙 사례 파일부터, 서버 판정·앱은 그리기만, 봇 3단계 1,000판 하네스, 4개 언어)·링크.
- 길들 경로(/gildle)·코드는 그대로 둠(앱 출시는 계속, 홈 타일만 뺌).

### 오류·막힌 점
- worktree에 node_modules를 심볼릭 링크로 두면 Turbopack이 'points out of the filesystem root'로 죽음 → `next dev --webpack`으로 캡처. corepack pnpm도 이 환경에서 동적 import 오류라 `tsc --noEmit`·eslint를 직접 실행.

### 산출물
- tsc·eslint 통과, 홈 캡처(1280) 확인. 바탕화면 이력서 폴더(PDF·docx 여러 판)는 이 PR 밖 — 사용자 범위 확인 뒤.

---

## 2026-11-26 C 드라이브 정리 점검

### 작업 내용
- 사용자가 11-26에 C 드라이브를 정리(Arda venv 2개·AE 폴더·애니모·Temp swap.vhdx 9개·WSL vhdx 압축 169.5→111.3GB, 도커 빌드 캐시 46.6GB·이미지 16개·npm/uv/apt 캐시·journal 300MB) → 지운 게 맞는지·망가진 게 없는지 점검.

### 확인 결과
- 모두 지워짐. 레지스트리 언인스톨 키 3곳에 Aniimo·PawPrint 없음, `ext4.vhdx` 119,533,469,696바이트.
- k3s 파드 정상, `k3s crictl images`에 `suvisdev-app`·`kumoniji` 남음(도커 이미지를 지워도 k3s는 따로 갖고 있음), 도커 컨테이너 전부 Up, `suvisdev.cloud`·`/mova`·`kumoniji.suvisdev.cloud` 200, `api…/healthz` `{"ok":true}`.
- 배포 스크립트(`k8s/deploy.sh`·`kumoniji/deploy.sh`)는 평범한 `docker build` → 빌드 캐시 없이도 처음부터 빌드됨(첫 빌드만 몇 분 더, 캐시는 20GB 상한으로 다시 쌓임). 실제 빌드는 안 해 봄.
- Arda venv 백업(`Documents\venv-freeze`)으로 재설치 가능 — 단 torch 2.4는 Python 3.13 휠이 없어 `py -3.12`, torch는 CUDA 인덱스에서 따로, qwen-training 백업엔 `anthropic` 빠짐.
- `C:\Users\suteagy\gildle-build`: 9월 UNC 잠금 우회용 옛 사본. git 이력에 없는 파일은 `dart_defines.json`(원본과 같음)·`analysis_options.yaml`(임시 exclude) 뿐, 쓰는 스크립트 없음 → 사용자 허락 후 삭제. `~/.cache/gildle-build`는 Flutter·SDK·JDK라 유지(쿠모니지 배포가 씀).
- pagefile: 줄여도 9GB 남짓, 커밋 한도(RAM+페이지 파일)를 WSL·Ollama가 쓰므로 자동 관리 유지 권장.

### 오류·막힌 점
- **정리로 깨진 것 1건**: 도커 이미지 `suvisdev-app:latest`를 지워 pre-commit의 mypy·import-linter 훅(그 이미지 안에서 돎, `.pre-commit-config.yaml`)이 'pull access denied'로 실패 → 문서 커밋까지 막힘. 첫 점검은 k3s·사이트만 보고 놓침. `docker build -t suvisdev-app:latest suvisdev`로 다시 만듦(배포 없이, 캐시 없이 처음부터 빌드돼 G2도 실측).
- 작업 폴더 동기화 중 `git stash`가 worktree끼리 공유되는 걸 놓쳐 화폐 앱 변경이 다른 폴더 3곳에 들어감 → 충돌로 stash가 안 지워져 손실 없음, 백업 ref `refs/backup/sync-1126-*`를 만들고 폴더마다 자기 stash diff로 복구(LESSONS).

## 2026-11-26 홈 AI 채팅 코드 대행 거절

- 사용자: 메인페이지 채팅이 코드 질문에 다 알려 주는데 맞나, 해킹 부탁도 들어주나.
- 운영 실측: 해킹·무차별 대입 코드·API 키 질문은 거절/답 없음(자료가 공개 문서뿐). 단 "이 코드 버그 고쳐줘"는 고친 코드를 써 줌 — 지시문의 '코딩 대행' 한 단어로는 7.8B가 못 가림. 채팅은 도구가 없어 실제 코드·서버는 못 건드림.
- 수정(`portfolio_chat_interactor.py` SYSTEM_PROMPT 규칙 0): 코드 작성·수정·디버깅·최적화·예시 코드·폴더 구조 요청은 범위 밖이라고 예시와 함께 명시, 프로젝트 기술·구조 설명은 범위 안. 코드 가드(정규식)는 넣지 않음(§5).
- 확인: 로컬 exaone3.5:7.8b에 고정 자료로 코딩 요청 8 + 정상 질문 6 — 고치기 전 11/14(코드 수정·FastAPI 예시·폴더 구조를 답함) → 14/14. 단위 테스트 11개 통과. 운영 하네스 `scripts/eval_portfolio_chat.py`에 코딩 대행 3·구조 설명 1 사례 추가 — 배포 뒤 운영에서 돌릴 것.

## 2026-11-24

### 작업 내용
- 11-16에 찾은 "공개 저장소 기록에 남은 약한 비밀값 1건" 교체를 마침(사용자 지시 "바로 진행").

### 수정/구현
- 운영 `.env`와 저장소 기록을 대조해 대상 값을 특정(값은 출력·기록하지 않음), 로컬 `suvisdev/.env`의 해당 값을 무작위 값으로 교체(키 구성 동일 확인).
- 사용자가 `./k8s/deploy.sh --external-db`(Secret 갱신)·`kubectl -n suvisdev rollout restart deploy/backend` 실행.

### 산출물
- 확인: 새 backend 파드 Running·재시작 0, 시작 로그에 DB 엔진 초기화 성공, 파드 안에서 두 DB URL `select 1`·Redis ping 성공, 공개 API 200. 하네스에서는 Secret 갱신·재시작이 권한으로 막혀 사용자가 실행.

---

## 2026-11-23 — 상태 파일(SPEC·STATE) 도입

### 작업 내용
- 사용자가 "하네스: 상태 파일은 에이전트가 알아서 관리" 그림(SPEC·STATE·HISTORY + Hooks)을 보여 주며 "내 프로젝트가 이렇게 돼 있나?" → 비교 결과 워크로그(HISTORY)·훅은 있으나 `@` 자동 로드와 SPEC이 없음 → 사용자 "이렇게 적용해줘".
- 계기: 같은 세션의 "토요일 하던 거 이어서"에서 상태가 자동으로 안 읽혀 git·worktree를 뒤져 미머지 커밋(쿠모니지 정산, #291로 머지)을 찾음.

### 수정/구현
- `_docs/SPEC.md`(앱별 목표·완료 기준), `_docs/STATE.md`(지금 상태·사용자 대기, 덮어쓰기) 신설, 루트 `CLAUDE.md` "상태 파일" 절 + `@_docs/SPEC.md`·`@_docs/STATE.md`.
- `.claude/scripts/codex_gate.py`: 코드를 바꾼 PR이 `_docs/STATE.md`를 안 고치면 `gh pr merge` 거부(문서만 PR 예외). 테스트 2개 추가, 기존 `committed_pr` 헬퍼는 STATE를 함께 커밋.
- `.claude/scripts/harness_drift.py`: 두 파일도 origin/main과 비교.
- PROGRESS.md는 긴 백로그·완료 색인으로 역할 문구만 바꿈. ADR-0021.

### 오류·막힌 점
- 새 STATE 테스트는 관문 추가 전 실패(None 반환) 확인 후 구현.
- Codex 지적 2건: STATE.md를 지워도 "바뀐 파일"로 통과 → 지운 경로 제외(`--diff-filter=d`), `_docs` 밖 문서(k8s/README.md)만 바꿔도 STATE 요구 → .md만 바뀐 PR은 예외. 둘 다 수정 전 실패 확인.
- Codex 재리뷰 2건: 코드를 .md로 이름만 바꾸면 문서 PR로 분류 → `--no-renames`(수정 전 실패 확인), 드리프트 안내가 CLAUDE.md만 다시 읽게 함 → 다른 파일과 @로 불러오는 STATE·SPEC도 `git show origin/main:<파일>`로 읽게 문구 수정.
- Codex 세 번째: `git diff --name-only`가 한글 경로를 따옴표로 감싸 `.md` 판정이 틀림 → `-z`로 실제 경로(CI·선행 작업 판정도 같은 목록이라 함께 고쳐짐), 수정 전 실패 확인.
- Codex 네 번째: STATE 권한만 바꿔도 갱신으로 통과 → base·head의 본문 해시 비교. 작업 브랜치에서 고친 STATE를 드리프트 훅이 "main 판을 따르라"고 안내 → SPEC·STATE는 merge-base 판과 다르면(이 브랜치가 쓴 것) 알리지 않음. 둘 다 수정 전 실패 확인.
- Codex 다섯 번째: main도 STATE를 고쳤으면 알려야 함 → main 판이 merge-base 그대로일 때만 생략. `_docs` 아래 .sql 등은 승인 키에서 빠져 STATE 검사를 피함 → 판정을 승인 키와 떼어 ".md만 바뀐 PR"만 예외. 둘 다 수정 전 실패 확인.
- Codex 여섯 번째: 문서 전용 예외로 STATE를 지우거나 옮기는 PR이 통과 → main에 있던 STATE가 PR 끝에 없으면 항상 거부(수정 전 실패 확인).
- Codex 일곱 번째: `rev-parse rev:경로`는 디렉터리도 인정 → `ls-tree`로 blob만 상태 파일로 봄(수정 전 실패 확인).
- Codex 여덟 번째: 심볼릭 링크도 blob으로 인정, SPEC.md 삭제는 안 봄 → 일반 파일 모드(100644·100755)만 인정, 지우기 검사를 SPEC까지(수정 전 실패 확인).
- Codex 아홉 번째: 빈 파일로 덮어써도 갱신으로 인정, 비UTF-8 파일명이면 `-z` 출력 디코딩 실패 → 크기 0은 상태 파일로 안 봄, 경로는 바이트로 받아 `os.fsdecode`(수정 전 실패 확인).
- Codex 열 번째: 공백·줄바꿈만 남긴 파일도 인정, 드리프트 훅은 빈 STATE를 브랜치 갱신으로 봄 → 공백을 뺀 본문이 있어야 상태 파일로 봄(관문·드리프트 둘 다, 수정 전 실패 확인).
- Codex 열한 번째: 브랜치가 main의 새 STATE를 그대로 복사하면 merge-base와 달라 통과 → 지금 origin/main 판과 같아도 갱신 아님. 드리프트 훅이 심볼릭 링크 STATE를 브랜치 갱신으로 봄 → 링크는 제외(수정 전 실패 확인).
- Codex 열두 번째: UTF-16 STATE면 텍스트 디코딩 예외로 관문이 거부 → 본문을 바이트로 읽음. 같은 내용 파일로의 링크는 해시가 같아 드리프트 생략 → SPEC·STATE가 링크면 항상 알림(수정 전 실패 확인).
- Codex 열세 번째: 전각 공백(U+3000)만 남긴 STATE가 통과 → 디코딩 후 str.strip. 공통 조상이 없으면(얕은 클론) merge-base 실패로 훅이 조용히 끝남(회귀) → 조상 없이도 비교(수정 전 실패 확인).
- Codex 열네 번째: UTF-16 공백 파일이 대체 디코딩으로 본문 있음 판정 → 상태 파일은 UTF-8 텍스트만 인정(아니면 거부, 예외 없음). 드리프트 훅도 같은 기준(열다섯 번째, 수정 전 실패 확인).
- Codex 열여섯 번째: 줄바꿈·끝 공백만 바꾼 STATE가 갱신으로 통과 → 줄마다 공백을 뺀 본문으로 비교. 드리프트 안내가 목록에 없는 STATE·SPEC도 main 판으로 읽게 함 → 목록의 파일만 읽게 문구 수정(수정 전 실패 확인).
- Codex 열일곱 번째(높음): 매 세션 읽히는 SPEC·STATE가 `_docs`라 승인 범위 밖 — 리뷰 없는 지시가 머지될 수 있음 → 승인 해시에 두 파일 포함(CLAUDE.md처럼). 드리프트 안내가 8개만 보여 STATE가 잘릴 수 있음 → 상태 파일을 맨 앞에(둘 다 수정 전 실패 확인).
- Codex 열여덟 번째(높음): 승인 diff가 `_docs/**` 전체를 빼 `.sql` 같은 비문서가 리뷰 없이 통과(기존부터) → `_docs` 아래 `.md`만 제외. 드리프트 목록이 잘리면 CLAUDE.md가 빠질 수 있음 → CLAUDE.md도 맨 앞(둘 다 수정 전 실패 확인).
- Codex 열아홉 번째: 코드 diff와 상태 파일 diff를 구분자 없이 이어 붙여 헤더가 앞 줄에 붙음 → 줄바꿈으로 이음(수정 전 실패 확인).
- Codex 스무 번째: 리뷰 대상에 잘못된 UTF-8이 있으면 diff 디코딩 예외로 리뷰·커밋 검사가 멈춤 → 바이트로 받아 대체 문자로 품(수정 전 실패 확인).
- Codex 스물한 번째: NUL만 든 STATE가 본문 있음 판정 → NUL 제거 후 판정. CLAUDE.md가 옛 판이면 `@`가 없어 STATE·SPEC을 안 읽음 → 그때는 이 폴더의 두 파일도 읽으라고 안내(수정 전 실패 확인).
- Codex 스물두 번째(높음): 머지 훅은 세션을 연 폴더의 스크립트로 돌아 메인 폴더가 뒤처지면 옛 관문으로 판정 → 실행 중인 `codex_gate.py`가 origin/main 판과 다르면 머지 거부(그 폴더를 ff 갱신하라고 안내). diff 조각 strip으로 패치 손상 → 원본 그대로 이음(둘 다 수정 전 실패 확인). 이 PR 머지 뒤에는 메인 폴더를 갱신해야 다음 머지가 된다.
- Codex 스물세 번째(높음): 위 검사가 관문을 고치는 PR 자체를 막음 → 실행 중인 스크립트가 origin/main 판이나 PR 헤드 판과 같으면 통과(작업 트리 사본으로 돌리는 테스트, 수정 전 실패 확인).

### 산출물
- 하네스 테스트 89개 통과. `claude -p`(읽기 도구 차단) 새 세션이 두 파일 내용을 답해 자동 로드 확인.

## 2026-11-21

> 쿠모니지 작업은 이날부터 `WORK_LOG_KUMONIJI.md`로 옮겼다(11-18~11-21 항목 포함, 앱별 워크로그 — ADR-0020).

### 메인 '약속(알약 식별)' 카드 내림(브랜치 `fix/remove-yaksok`)
- 사용자: 전 팀장이 약속 서버를 내렸으니 메인에서 빼 달라.
- `suvis/lib/apps-catalog.ts` TEAM_PROJECTS에서 yaksok 항목 삭제(메인·/apps 둘 다 이 목록을 씀), 안 쓰게 된 `public/apps-yaksok.jpg`·`yaksok-icon.svg` 삭제.
- 확인: type-check·lint 통과, 로컬 next dev 메인 캡처에 카드 4개(Mova·Gildle·AI 뉴스·ARDA).

### worktree가 안 지워지던 원인(브랜치 `fix/import-linter-root-cache`)
- 증상: 머지 후 `git worktree remove`가 Permission denied, `!` 접두어 sudo는 터미널이 없어 실패.
- 원인: pre-commit 구조 검사 훅이 도커 컨테이너(root)에서 `lint-imports`를 돌려 마운트된 `suvisdev/.import_linter_cache`를 root 소유로 만듦.
- 고침: 훅에 `lint-imports --no-cache`. 같은 명령으로 실행해 7 kept·root 소유 파일 0 확인. 남은 폴더 6개는 같은 이미지로 `rm -rf`해 정리.

## 2026-11-16 — 아침 메일 풀이·분석 · 비밀값 노출 점검

### 작업 내용
- 사용자 요청: AI 소식 메일이 그냥 봐서는 이해하기 어려우니 풀어서 보내 달라, 기사마다 무슨 일인지 설명하고 이점·단점까지 분석해 달라(예: 구글 딥마인드 강수 탐지 정확도 30% 향상 기사).
- 사용자 요청: API 키 같은 비밀값이 노출된 적 있는지 점검.

### 수정/구현
- `domain/digest.py`: `Explanation`(쉽게 말하면·왜 중요한가·이점·단점·원문 읽음 여부), `DigestItem.explanation`·`terms`, 메일 맨 위 "오늘의 흐름", 끝에 "모델이 쓴 것이라 틀릴 수 있음" 안내.
- 포트 `ArticlePageReaderPort`·`ArticleExplainerPort`, 어댑터 `adapter/outbound/http/article_page_reader.py`(원문 본문 3,000자, 막히면 빈 문자열)·`adapter/outbound/llm/ollama_article_explainer.py`(7.8B).
- 인터랙터: 고른 글만 원문 → 풀이 → 흐름. 풀이 모델이 멈추면 남은 것만 건너뛰고 보낸다. 용어는 검수 사전에서 붙인다.
- 테스트 `tests/test_digest_explain.py` 9건. 동작을 깨는 변형 4개(렌더 누락·풀이 미적용·모델 장애 때 미발송·짧은 조각 필터 제거)를 모두 잡음.

### 오류·막힌 점
- 시제품 첫 지시문: 강수 데이터 기사에 단점으로 "프라이버시 문제"를 드는 등 일반론을 썼고, 지시문의 '~할 수 있다'를 답에 그대로 옮겨 적었다. 일반론은 기사와 관련될 때만 쓰라고 바꾸자 "관측 장비가 부족한 지역은 정확도가 제한적" 같은 기사 맞춤 단점이 나왔다.
- news.hada.io는 봇 요청에 403, Reddit도 우리 User-Agent로는 본문을 못 받는다. 우회하지 않고 요약만으로 쓰고 메일에 표시한다.
- 비밀값 점검: 공개 저장소 전체 기록(커밋 1,171개)을 운영 `.env` 값 28개와 대조했다. 외부 API 키·OAuth 시크릿·JWT·토큰은 노출 0건. 약한 비밀번호 1건이 공개 문서에 남아 있어 교체가 필요하다(사용자 작업, 값과 위치는 여기 적지 않음). DB 비밀번호도 약한 값이다. 검사용 임시 파일은 shred로 지웠다.
- Codex 리뷰: 원문 받기가 내부 주소로 갈 수 있음(HN 링크·리다이렉트로 SSRF), 크기 제한이 다 받은 뒤에야 걸림. → 요청·리다이렉트마다 호스트 주소가 전부 공인 주소인지 확인하고 확인한 IP로 직접 연결(Host 헤더·TLS 인증서 이름은 원래 도메인 — 2차 리뷰의 DNS rebinding 지적 반영), 리다이렉트는 3번까지 직접 따라감, 스트리밍으로 2MB에서 끊음, 잘못된 리다이렉트 주소는 빈 문자열(메일이 멈추지 않게). 3차 리뷰: 조금씩 끝없이 보내는 서버 → 기사당 전체 20초 제한, 압축 폭탄 → 압축 안 한 응답만 요청하고 압축해 보내면 건너뜀. 4차 리뷰: `charset=base64_codec` 응답의 디코딩 예외가 메일 전체를 멈춤 → 예외를 하나씩 막지 않고 원문 읽기 경계(`read`)에서 모든 예외를 빈 문자열로 바꾸고 로그를 남김(원문은 덤이라 실패해도 요약으로 풀이). 테스트로 127.0.0.1·10.x·::1·169.254.169.254·내부로 가는 리다이렉트를 막고 크기 제한에서 읽기를 멈추는지 확인했고, 검사·제한을 뺀 변형을 둘 다 잡음. 실제 사이트(aitimes.kr·huggingface 글)는 3,000자 그대로 읽고, `localhost:11434`·k3s 내부 이름·자체 서명 인증서 사이트는 빈 문자열. 변형 5개(IP 고정·크기 제한·전체 시간·압축 거부·경계 예외 처리 제거)를 테스트가 모두 잡음.
- `.env`를 해시로 막는 훅은 설정 어디에도 없었다(사용자는 만들었다고 기억). 만들지는 사용자 결정 대기.

### 데이터
- 시험: 운영 DB 최근 AI 글 5건(읽기만), 실제 원문과 노트북 7.8B. 5건 38.6초.

### 산출물
- 브랜치 `feat/digest-explain`, ADR-0013.

## 2026-11-13 — 아침 메일 우선순위(새 기술 → 대기업 적용 → 한국·해외 차이)

### 작업 내용
- 사용자 요청: AI 소식 메일에 ① 새로 나온 기술 ② 삼성·구글 같은 대기업이 지금 쓰는 기술 ③ 한국과 해외의 차이를 먼저 넣어 달라.
- 기존 분류는 tech·industry·other와 학습 가치뿐이라 대기업 적용 사례나 국내외 비교 글은 industry로 빠질 수 있었다.

### 수정/구현
- 분류 모델(7.8B)이 `focus`(new_tech·bigtech·korea_global·none)도 함께 답한다(`ollama_article_classifier.py` 프롬프트). 모르는 값·빠진 값은 none.
- 정렬: 우선 주제 → 학습 가치 → 화제 → 출처(`domain/digest.py` `_rank`). 메일 메타 줄에 "새 기술·대기업 적용·한국·해외 차이" 태그.
- bigtech·korea_global 글은 label이 industry여도 메일 후보에 넣는다(`news_digest_interactor.py`).
- 테스트 4건 추가(주제 우선 정렬, 태그 표시, industry+우선 주제 포함, focus 파싱).

### 오류·막힌 점
- 운영 DB 최근 AI 글 60건으로 실제 모델을 돌려 봤다. 첫 프롬프트는 LGU+ 해외 공급망 지원·한국인공지능검증원-오스트리아 협력을 korea_global로 봤다 → "비교가 없는 해외 협력·진출은 none"을 넣자 LGU+는 none, 검증원 1건은 여전히 korea_global.
- bigtech는 두 번 다 0건이었다. 구글·삼성 글은 new_tech로 가서 어차피 맨 앞에 서지만, "이미 도입해 쓰는 사례"를 7.8B가 따로 가려내지 못한다. 규칙(§5)대로 코드 가드는 넣지 않았고, 틀린 사례는 정답셋·학습 데이터로 모을 일이다.

### 데이터
- 시험 표본: `news_articles` section=ai 최근 1일 60건(읽기만).

### 산출물
- 브랜치 `feat/digest-priority`, ADR-0011. 요청 제한: `feat/shared-rate-limit`, ADR-0012.

### (추가) LLM 동시 처리 상한
- 실측(노트북 올라마 7.8B, 근거 ~2,000토큰·200토큰 생성): 단독 4.9~5.2초, 동시 3개 5.3/7.6/9.9초, 동시 6개 4.6~16.2초 — 요청을 하나씩 처리해 2.3초씩 줄을 선다. 홈 채팅 올라마 제한 40초를 넘긴 요청은 Gemini로 넘어간다.
- `shared/security/concurrency_limit.py` `ConcurrencyLimit`(yield 의존성, asyncio 세마포어): 채팅마다 동시 3개, 자리 없으면 10초 기다리고 503 + Retry-After 10. 라우터 2곳에 RateLimit 뒤로 붙임(429 요청이 자리를 안 잡게).
- 검증: 테스트 3건(꽉 차면 503·끝나면 반환, 기다리다 자리 받음, 실패해도 반환), 변형 2개(반환 제거 3건 실패, 대기 제거 1건 실패) 잡음. 실제 라우터+uvicorn+3초 가짜 LLM에 동시 15개 → 200 12개(3.0~12.0초), 503 3개(10.0초). 전체 1356 통과.
- **발견(미결)**: 사이트 경유 요청은 요청 제한이 사용자 IP가 아니라 Vercel 서버 IP(`44.208.21.156`)로 센다 — Next 프록시(`suvis/app/api/{portfolio,mova}/chat/route.ts`)가 원 IP를 넘기지 않음. 빈 메시지(422, LLM 미호출)로 사이트·API 직접 각각 보내 Redis 키로 확인. 09-27부터 있던 문제, "IP당 20회"가 사실상 방문자 전체 공유였다. 고치는 방법은 사용자 결정 대기.

### (추가) 요청 제한 구조 조사 — Claude·Codex 비교, 임시 컨테이너 실험
- 계기: "게이트웨이가 필요한가" → 요청 제한을 어디에 둘지. 코드 변경 없음, 운영 무접촉(임시 Traefik·whoami·Redis 컨테이너, 끝나고 삭제).
- 현행(`ontology`·`mova` `rate_limit.py` 복사본): 실제는 최근 60초 슬라이딩 로그(주석의 "고정 윈도우"는 틀림, Codex 지적). 동시 100요청×5회 모두 정확히 20 통과 — 경쟁 상태 재현 안 됨. 재배포 때 초기화.
- Traefik 3.7 RateLimit: `sourceCriterion.requestHeaderName: CF-Connecting-IP`면 IP별 20/25 정확. **기본값이면 다른 IP도 첫 요청부터 429**(cloudflared 뒤라 한 버킷). 토큰 버킷이라 이후 3초당 1회, 429 본문은 평문. 노트북 eth0·tailscale :80 무응답 → 터널 외 경로 없음.
- Redis 시제품: 고정 창은 창 경계 2초에 40/40 통과, ZSET 슬라이딩(Lua 원자)은 20/40. 두 프로세스 동시 50+50 → 합계 20. 재시작 뒤 이어서 셈. 호출 0.12ms. Redis 무응답 시 0.21s 타임아웃(→ 503 안).
- Codex 순위: shared+Redis → +Cloudflare 무료 규칙 → Traefik. Cloudflare 규칙은 대시보드 접근이 없어 미시험.

### (추가) 요청 제한을 shared + Redis로 — 사용자 1순위 선택
- `shared/security/rate_limit.py` `RateLimit(scope)`: 최근 60초 IP당 20회, Redis ZSET 슬라이딩 로그를 Lua로 원자 처리, Retry-After. Redis 무응답(0.5초)이면 그 엔드포인트만 503. 홈 채팅(`portfolio_chat`)과 mova 채팅(`mova_chat`)은 따로 센다(기존과 같음).
- 지움: `ontology`·`mova`의 `adapter/inbound/api/rate_limit.py` 복사본. 라우터 2곳은 모듈 상수 `chat_rate_limit = RateLimit(...)`.
- 테스트 `shared/tests/test_rate_limit.py`: 20회 뒤 429, IP·scope 분리, 재시작 뒤 이어 셈, 창이 미끄러짐, Redis 다운 503. 실제 Redis가 필요해 CI(backend-ci)에 `redis:7-alpine` 서비스와 `RATE_LIMIT_TEST_REDIS_URL`(db 15)을 붙였다 — 기본 REDIS_URL은 테스트가 쓰지 않는다(운영 Redis 보호).
- (머지 #265, 운영 파드에서 운영 Redis로 20회 통과·21번째 429·TTL 61 확인)
- 검증: 임시 Redis 7.4(운영과 같은 판)로 16 통과, 변형 2개(`>=`→`>`, 만료 삭제 제거)를 각각 3·1건 실패로 잡음, 전체 1356 통과, mypy·import-linter 통과.

---

## 2026-11-10 (3) — 하네스 보류 과제 3건, #257 머지

### 작업 내용
- 사용자 요청: #257(웹 이력서 v25) 머지와 11-08 하네스 보류 과제 진행.
- #257은 main과 문서 3개가 충돌해 양쪽을 살려 합치고 Codex OK·CI 통과 뒤 머지했다. profile.md 재색인(운영 DB 쓰기)은 자동 모드가 막아 사용자 실행으로 넘겼다.
- (추가) 사용자가 파드에서 재색인을 실행했다: `profile.md: 6청크`, `succeeded=6 failed=0 / 6`.

### 수정/구현
- `app-no-outbound` 예외 9쌍 전부 제거:
  - 백필·취향 벡터 인터랙터 4개: 세션 팩토리와 함께 "세션 → 저장소 포트" 함수(`reviews_repository`·`taste_repository`)를 주입받는다. 조립(`dependencies/*_provider.py`)·CLI 2개가 `ReviewsPgRepository` 등 클래스를 넘긴다.
  - 스포일러 감지 함수(`detect_spans`)와 감성 분석기(`make_analyzer`)도 주입. Echo 어댑터 생성은 provider로 옮기고 `SentimentAnalysisPort`에 `analyze_batch`를 추가했다. 스케줄러는 provider를 쓴다.
  - 예매 인터랙터: 포트에 `BoxOfficeError`를 두고 `KoficAdapterError`가 상속한다.
  - 채팅 에이전트: 프롬프트·최대 단계를 생성자로 받는다. `agent_prompt.py`는 학습 스크립트가 파일 경로로 읽어 옮기지 않았다.
- 새 계약 `core-no-frameworks`: `domain`·`app`은 `fastapi`·`starlette`·`sqlalchemy` 금지(`include_external_packages = True`). 위 수정으로 app의 `sqlalchemy` 타입 힌트 4곳이 사라져 바로 통과.
- `scripts/check_env_drift.py --code`: 코드가 읽는 키가 `.env.example`에 있는지. 기존 누락 39개는 명단(줄이기만), backend-ci 단계 추가.
- `.claude/rules/backend-architecture.md` 갱신.

### 오류·막힌 점
- 새 환경 변수 검사를 PREREQ(머지 선행 판정)에 섞지 않았다(11-08 Codex 지적). 문서 누락은 CI 실패로, 운영 선행은 관문으로 분리.
- 39개를 지금 문서화하면 `.env.example` 변경으로 머지가 선행 확인에 걸려 명단 방식으로 했다.
- 조립 확인을 처음엔 이미지에 없는 `asyncpg` 주소로 돌려 실패했다. `psycopg` 주소로 다시 돌려 통과.
- PROGRESS에 profile.md 재색인을 "했다"고 미리 적었는데 실행이 막혔다. 이 PR에서 바로잡았다.

### 데이터
- import-linter 7계약 KEPT. 탐침(`news.domain`→fastapi, `gildle.app`→sqlalchemy, `mova.app`→kofic_adapter) 3건 모두 BROKEN, 탐침 제거.
- `--code`: 통과(코드 키 104·기존 누락 39), 탐침(새 키 → 실패, 명단 키 문서화 → 실패).
- mypy 1150파일 0, pytest 1347 통과(ontology 제외) + ontology 135 통과, ruff 통과. provider 3개 생성·`import main` 확인.

### 산출물
- 브랜치 `chore/harness-contracts`.

---

## 2026-11-10 (2) — Codex와 안 쓰는 코드 정리

### 작업 내용
- 사용자 요청: Codex와 소통해 코드와 안 쓰는 파일을 정리한다.

### 수정/구현
- Claude와 Codex가 따로 후보를 찾고(Claude: import 그래프·vulture·프론트 import 스캔, Codex: 저장소 전체 검색) 목록을 맞춘 뒤 합의한 것만 지웠다.
- 지운 것: 호출처 없는 함수·메서드·클래스 16개(mova·gildle·news·viewer·core·scripts), 프론트 `refreshMovaRankings`, 구 `nginx/conf.d/app.conf`(k8s ingress가 대체). 지운 파일을 가리키던 Flutter 주석·KOFIC 독스트링을 고쳤다.

### 오류·막힌 점
- Codex의 '중간' 후보 두 개는 운영에서 쓰고 있었다. `db/init`은 미추적 운영 compose가 마운트하고, `k8s/ollama-proxy`는 backend의 `OLLAMA_BASE_URL`(:11435)을 노트북 HAProxy 컨테이너가 받는다. 저장소 검색만으로는 보이지 않아 실제 포트·compose로 확인해 뺐다.
- Codex는 titanic을 보존하기로 해 놓고 그 안의 지역 함수를 지우는 모순을 짚었다. 뺐다.

### 데이터
- 백엔드 시험 1326 통과(ontology 제외 실행) + ontology 135 통과, ruff·import-linter 6계약 통과, 프론트 tsc·eslint 0.
- 일부러 남긴 것: titanic 전체(agent.md 삭제 금지), viewer 구 로그인 경로, ontology `_docs`의 `_tmp` 검증 스크립트(문서 인용), contents ORM(alembic 등록), datasets 빌드 스크립트.

### 산출물
- 프론트 미사용 파일은 0건이었다.

---

## 2026-11-10 — 덜미 보완(공격 시험 후속)

### 작업 내용
- 사용자 요청: 사람 시험 전에 보완할 점을 고친다. 11-09 점검에서 정한 1~4번.

### 수정/구현
- SDK: `isTrusted` false인 마우스·키·터치 무시, 키 간격 편차에서 1초 넘는 멈춤 제외, `webdriver` 신호 추가.
- 규칙: `webdriver` 0.95, 입력 흔적 전무 0.90, 키 리듬 기준 4→10ms.
- 부트스트랩 모델은 혼자 차단하지 못함(`UNTRAINED_MODEL_CAP` 0.79). 클릭 간격 편차 표본을 로그정규(450, 0.8)로 넓힘.
- 재학습은 IP당 20건(`MAX_PER_IP`, 저장소 `row_number`). 이벤트는 JSONB라 마이그레이션 없음.

### 오류·막힌 점
- 처음엔 표본 범위만 넓혔다. 가상 사람 세션 차단이 80%→54%로만 줄고 기존 스크립트 세션 점수도 차단선 밑(0.75)으로 내려갔다. 가상 사람도 표본도 지어낸 분포라 서로 맞추는 조정은 근거가 없어, 원인 수정(SDK 멈춤 제외)과 학습 전 모델 상한으로 바꿨다.
- 상한을 넣자 빈 신호 공격과 고정 간격 타자가 확인으로 내려갔다. 규칙 두 개로 막았다(실측 키 간격 편차 4~6ms).
- Codex 지적: 멈춤을 빼면 남는 간격이 없어 편차 0 — 천천히 친 사람이 일정 간격 규칙에 차단된다. `key_rhythm_count`를 보내 3개 이상일 때만 규칙을 적용했다.
- 운영 이미지에 node가 없어 SDK 시험이 건너뛰어진다. node 이미지의 실행 파일을 빌려 돌렸다.

### 데이터
- deolmi 시험 102 통과(SDK 시험 포함). 새 SDK 시험 4개는 옛 SDK에서 실패 확인. IP당 상한은 임시 Postgres에서 확인(30건 IP → 5건).
- 공격 시험 결과는 `suvisdev/apps/deolmi/_docs/ATTACK_EVAL.md` "보완 뒤 결과".

### 산출물
- 사람 대조군은 여전히 사람이 해야 해서 못 돌렸다.

---

## 2026-11-10 — 웹 이력서와 홈 채팅 자료를 PDF v25에 맞춤

### 작업 내용
- 사용자가 바탕화면 이력서를 v25(2026-11-09)로 새로 만든 뒤 웹 `/resume`도 맞추자고 승인했다. #206은 11-09에 이미 머지돼 있어 main에서 새 브랜치로 남은 차이만 옮겼다.

### 수정/구현
- `suvis/app/resume/_components/resume-content.tsx`: 기준 주석 v25, 강점 '서빙과 운영'을 v25 문장으로(2대 자동 전환은 구축과 시험, 한 대 재편 중단 약 9분), 개인 프로젝트 제목에 덜미와 AI 소식, EC2 절감 문장 '백엔드를 GPU 노트북으로', 성과 '서버 2대 자동 전환과 한 대 재편'(표 69개 행 수 일치), 주요 구현에 노트북 k3s 한 줄과 덜미, AI 소식 한 줄, 링크 덜미(/deolmi)와 AI 소식(/news), Arda 마지막 구현에 과정 종료 뒤 AWS 종료, 교육 '2026.10.27 수료'와 기관 대한상공회의소만(10-26 과정 담당자 요청).
- `suvisdev/datasets/portfolio_corpus/profile.md`: 같은 기준으로 서빙과 운영, 교육 수료, 인기상(원티드랩 10-17)과 데스매치, EXAONE 3.5 2.4B, Qwen 운영 판단, 덜미와 AI 소식 항목, suvisdev.cloud 서버 구성을 고쳤다. 팀원 몫인 음성 인식과 표정 ViT 연결 문장은 PDF처럼 뺐다.
- 전화번호 가림, 경력과 고등학교 미게재는 그대로 뒀다.

### 오류·막힌 점
- Windows에서 저장소를 받다가 `ontology/resources/yolo_train`의 긴 파일 이름 때문에 checkout이 실패했다. 그 폴더를 뺀 sparse checkout으로 받았다.
- 로컬에 pnpm이 없어 타입 검사와 린트는 PR CI로, 화면은 Vercel 미리보기로 확인한다.

### 데이터
- 홈 채팅 근거는 profile.md만 바뀌었다. .md라 CI와 배포가 돌지 않으므로 **노트북 서빙 파드에서 재색인해야 반영된다**(아직 안 함).

### 산출물
- 브랜치 `feat/resume-v25`, PR은 아래 PROGRESS 참고.

---

## 2026-11-09 (6) — 덜미 공격 시험

### 작업 내용
- 사용자 승인으로 단계별 공격 시험을 했다. 대상은 운영이 아니라 로컬 임시 서버다.

### 수정/구현
- `apps/deolmi/eval/attack_server.py`, `attack_eval.py`, `_docs/ATTACK_EVAL.md`. 앱 코드와 기준값은 바꾸지 않았다.

### 오류·막힌 점
- 첫 실행은 Origin 헤더 없음으로 403, 횟수에 소수를 넣어 422가 났다. 시험 도구 문제라 고쳤다.
- 가장 정교한 B4의 점수가 가장 높아 원인을 따로 쟀다. 특징을 하나씩 표본 중앙값으로 바꾸니 `click_iv_std`가 0.97→약 0.73, `key_iv_std`가 약 0.89로 내려갔다.

### 데이터
- 단계당 15회. B1·B2 차단 15/15, B3 차단 13/15, B4 차단 15/15. A2 통과 14/15, B5 차단 0/15(통과 7·확인 8). A3 확인 20/20.
- 부트스트랩 모델로 쟀다. 운영 모델 파일은 확인하지 않았다.

### 산출물
- `suvisdev/apps/deolmi/_docs/ATTACK_EVAL.md`. 사람 대조군은 사람이 해야 해서 못 돌렸다.
## 2026-11-09 (5) — news 아침 메일

### 작업 내용
- 사용자 요청: 매일 어제의 AI 소식 중 공부에 필요한 것만 메일로 받는다. 사용자가 에이전트를 끈 채로 두기로 정했다(ADR-0010).

### 수정/구현
- `domain/digest.py`(어제 범위·순서·본문), `NewsDigestInteractor`, 7.8B 분류기(`label`+학습 가치 `value`), Gmail SMTP 발송, Redis 하루 한 통 기록.
- 별도 작업을 띄우지 않고 30분 수집 주기 끝에 붙였다. 요약과 GPU가 겹치지 않고, 노트북이 7시에 꺼져 있었으면 켜진 뒤 첫 주기에 보낸다. 마이그레이션 없음.
- `NEWS_DIGEST_TO`·`NEWS_DIGEST_SMTP_USER`·`NEWS_DIGEST_SMTP_PASSWORD`가 다 있어야 켜진다. 메일 발송 실패는 하루 3번까지 다음 주기에 재시도하고, 모델 장애는 횟수에 넣지 않는다. SMTP 인증서를 검증한다.

### 오류·막힌 점
- 첫 미리보기는 출처 순 정렬이라 국내 매체 글이 앞을 차지하고 CEO 인터뷰가 들어갔다. 양자화 분석·메모리 설계는 밖으로 밀렸다. 모델이 학습 가치 1~5를 매기게 해 그 순서로 정렬했다.
- n8n 웹훅이 운영 `.env`에서 비어 있어 기존 발송 경로가 없었다.
- Codex 지적 2건: `SMTP_SSL`이 기본으로 인증서를 검증하지 않음(`CERT_NONE` 확인, `create_default_context`로 수정), 모델 장애가 시도 횟수를 소진해 그날 메일이 영구 누락됨(발송 실패만 세도록 수정).
- 11-10: 아르다의 Gmail 비밀번호로 시험하니 `SMTPServerDisconnected`만 났다. 응답을 찍어 보니 Gmail은 535(비밀번호 틀림)를 줬고, smtplib가 AUTH LOGIN으로 재시도한 연결을 Gmail이 끊어 오류가 가려졌다. 발송기를 PLAIN만 쓰게 고쳤다. 아르다 값은 앱 비밀번호가 아니어서 새로 만들어야 한다.
- 저장소 시험은 이미지에 `aiosqlite`가 없어 건너뛰어진다. 임시 Postgres·Redis로 새 쿼리와 기록을 따로 확인했다.

### 데이터
- 11-08(일요일) 글 96건 실제 7.8B: 기술 24·업계 11·기타 61, 38초. 일요일이라 논문·연구소 글이 없었다. 정답 라벨 없이 사람이 읽어 본 결과다.
- news 시험 63 통과·3 건너뜀(기존 aiosqlite), import-linter 6계약 KEPT. 미리보기 800px·390px 가로 넘침 0.

### 산출물
- ADR-0010. 11-10 사용자가 앱 비밀번호를 넣고 Secret을 갱신한 뒤 #255 머지·배포. 첫 주기 로그: `아침 메일 | sent · 후보 147 · 기술 55 · 보냄 10`(06:30 UTC, 11-09 소식). 받은편지함 도착은 사용자 확인 몫.
- 같은 날 사용자 요청으로 아르다 SMTP 비밀번호(한글 자리표시·틀린 값이던 것)를 새 앱 비밀번호로 바꾸는 스크립트를 준비했다. 자동 모드가 아르다 설정 변경을 막아 사용자가 실행한다.

---

## 2026-11-09 (4) — 이력서 #206 머지·운영 확인

### 작업 내용
- PR #206 머지, 운영 `/resume`에서 새 문구를 확인했다. 바탕화면 PDF·docx는 옛 문구 그대로이며 사용자 몫이다.
- 덜미 키 관리 #253 배포 성공, 새 경로 무인증 호출 401 확인. 실제 키를 바꾸는 호출은 운영에서 하지 않았다.

### 오류·막힌 점
- `pkill -f`의 패턴이 자기 셸 명령줄과 일치해 셸이 종료 코드 144로 죽었고, 뒤의 타입 검사가 돌지 않았다. `[n]ext` 형식으로 고쳐 다시 돌렸다. 앞서 `pnpm` 부재 때 나온 `tsc=0`도 파이프 뒤 종료 코드라 무효 처리했다.

### 데이터
- `tsc --noEmit`·`eslint app/resume` 종료 코드 0, 로컬 캡처 1280px·390px 가로 넘침 0.

### 산출물
- PR #206(`7886b36a`)

---

## 2026-11-09 (3) — 이력서 #206 재개와 news 검색 한도 중단

### 작업 내용
- 웹 이력서 v23 PR(#206)이 "서버 2대 이중화"를 현재 사실처럼 적어 멈춰 있었다. 사용자가 과거 성과 표현을 골랐다.
- 추천했던 news 검색 캐시·IP 한도는 코드와 대조한 뒤 만들지 않았다.

### 수정/구현
- `resume-content.tsx`: 이중화는 2026.10~11 운영 경험으로, 현재는 노트북 1대로 적었다. 바탕화면 PDF·docx는 그대로이며 사용자 몫이다.

### 오류·막힌 점
- news 한도의 전제가 틀렸다. 화면은 서버 컴포넌트라 방문자 검색이 모두 Vercel IP로 온다. IP 한도는 전체 방문자가 한도 하나를 나눠 쓰게 만든다. 같은 검색은 Next가 이미 60초 캐시하고, 네이버 할당량은 쓰지 않는다.
- 공개 API 측정에서 `/search` 1.0~3.2초는 `/sections` 2.3초와 차이가 없었다. 파드 안 측정과 DB 조회는 자동 모드가 막아 하지 않았다.

### 데이터
- 위 측정 12회.

### 산출물
- PR #206

---

## 2026-10-20 — /resume 를 PDF 이력서 v23 에 맞추고 인기상 강조

### 작업 내용
- 사용자 요청: 웹 이력서를 최신 PDF(진수택_이력서_AI엔지니어_v23_20261020)에 맞추고, 인기상(원티드랩 2026.10.17)이 잘 보이게.

### 수정/구현
- `suvis/app/resume/_components/resume-content.tsx`
  - 문구: EXAONE 2.4B → EXAONE 3.5 2.4B(강점, 기술, 개인 프로젝트), Arda 성과 3개를 v23 대로(온프레미스 시연, 심사 기간 무중단 운영,
    Qwen 파인튜닝과 운영 판단), 주요 구현 6개 갱신(GGUF·컴퓨터 3대 연결 추가, 체인 판정 범위 명시), suvisdev.cloud 이중화 문구 보강,
    기술 스택 프론트와 앱은 PDF 대로 React, Next.js, Flutter.
  - 경험 섹션 → `Awards`(PDF '수상 및 대외 활동'): 인기상 카드(공개 투표 최종 1위, 본선 TOP 20, 데스매치 20팀 중 10팀).
  - 인기상 강조 3곳: 이름 아래 배지(누르면 수상 섹션으로), About 성과 카드 첫 칸을 채운 색 카드로, 수상 섹션 강조 카드.
- 경력, 고등학교는 이전처럼 웹에 싣지 않음. 전화번호는 계속 가림.

### 오류·막힌 점
- 없음. 로컬에 pnpm 이 없어 타입 검사·린트는 CI, 화면은 Vercel 미리보기로 확인.
## 2026-11-09 (2) — 덜미 키 비활성화·비밀 키 재발급

### 작업 내용
- 유출·해지에 대응할 수단이 없어 로드맵 단계 1.5의 두 항목을 먼저 만들었다. 외부 상대 없이 할 수 있는 일로 사용자가 골랐다.

### 수정/구현
- `POST /api/deolmi/admin/sites/{site_key}/deactivate`·`activate`·`rotate-secret`(모두 `require_admin`, 없는 키 404). 마이그레이션 없음(칸은 이미 있다).
- 재발급은 공개 키를 유지하고 옛 비밀 키를 즉시 막는다. 유예 기간을 두면 샌 키가 그동안 계속 통한다. 고객은 환경변수 교체 동안 잠깐 `/verify`가 401이다.
- 비활성 상태에서도 재발급할 수 있고 꺼진 채로 유지된다. 유출 대응 순서가 끄기 → 재발급 → 반영 → 켜기이기 때문이다.

### 오류·막힌 점
- 시험용 가짜 저장소의 `get_active`가 `active`를 보지 않아 끄기 시험이 성립하지 않았다. 실제 저장소처럼 꺼진 사이트는 None을 주게 고쳤다.
- 라우트가 없을 때도 "없는 키 404" 시험 3개는 통과했다. 구현 뒤 다른 시험과 함께 다시 봐야 뜻이 있어 함께 돌렸다.

### 데이터
- 구현 전 새 시험 9개 중 6개 실패(라우트 없음) → 구현 후 덜미 시험 85 통과·6 건너뜀(node 필요). 임시 Postgres에서 실제 저장소로 끄기·재발급·켜기·없는 키를 확인했다. import-linter 6계약 KEPT.

### 산출물
- 이 기록과 같은 PR. 재발급 시 데모 사이트는 `.env` `DEOLMI_DEMO_SECRET`도 바꿔야 한다(`apps/deolmi/_docs/CLAUDE.md`).

---

## 2026-11-09 — 11-08 전환 뒤 백로그·worktree·PR 정리

### 작업 내용
- 노트북 단독 전환(ADR-0008)으로 무효가 된 집컴 전제 항목을 PROGRESS에서 지우고, 머지된 작업 공간을 치웠다.

### 수정/구현
- PROGRESS "운영 구성"을 현재 구성으로 교체, 이중화·집컴 후속 절을 남은 항목만으로 재작성.
- 루트 `CLAUDE.md`: 사라진 `wt-deolmi` 언급 삭제, `MOVA_CHAT_AGENT` 운영값 명시.
- worktree 4개(`wt-deolmi`·`wt-deolmi-demo`·`wt-nb`·`wt-ops-agent`)와 로컬 브랜치 삭제. 모두 main에 머지됐고 변경 없음을 확인했다.
- PR #238 닫음: 근거였던 집컴 동기화가 없어졌고 digest 고정은 보안 패치를 수동으로 받는 비용이 있다. 전체 재빌드 기록(6분 10초)이 배포 제한 40분 안이다.

### 오류·막힌 점
- `git worktree remove`가 도커 테스트의 root 소유 캐시에서 Permission denied로 멈췄다. 4개 경로만 일회용 컨테이너로 지웠다.
- 등록 안 된 `wt-gate`·`wt-popular-award` 폴더는 내용을 확정하지 못해 남겼다.
- PR #206은 "서버 2대 이중화"가 현재 구성과 달라 머지하지 않았다(문구 사용자 결정).

### 데이터
- 해당 없음.

### 산출물
- 이 기록과 같은 PR

---

## 2026-11-08 (5) — 덜미 데모 화면 + 부트스트랩 모델의 사람 오차단 수정

### 작업 내용
- 사용자가 데모 위치로 suvis 페이지를 골랐다. `suvisdev.cloud/deolmi`에 예매 폼을 두고 "예매하기"(사람)와 "매크로로 예매"(스크립트 이벤트)를 나란히 판정해 보여 준다.

### 수정/구현
- 백엔드 `POST /api/deolmi/demo/verify`: 브라우저는 비밀 키를 둘 수 없으므로 서버의 `DEOLMI_DEMO_SECRET`(데모 사이트 하나의 키)으로 `/verify`를 대신 불러 사유까지 돌려준다. 남의 사이트 토큰은 401이고 소모하지 않는다. 키가 없으면 503이다.
- 프론트 `suvis/app/deolmi/page.tsx`·`lib/deolmi-api.ts`: SDK는 백엔드 `sdk.js`를 그대로 불러온다(고객과 같은 경로). 시도마다 새 측정 세션을 연다. 보낸 신호는 펼쳐 볼 수 있다.
- 부트스트랩 표본(`bootstrap_samples`): 클릭 1~2번(간격 통계 0)과 타이핑 없는 세션을 넣었다. 횟수·거리·시간은 로그정규 분포로 바꿨다.

### 오류·막힌 점
- 로컬 브라우저 시험에서 사람 흐름이 **차단 0.92**였다. 규칙은 하나도 안 걸렸고 모델 단독 판정이었다. 원인: 가짜 표본이 "클릭 3번 이상, 간격 표준편차 40ms 이상"만 담았다. 입력칸 하나·버튼 하나인 폼의 사람은 클릭 2번이라 표준편차가 늘 0이다(간격이 하나). 그 0을 모델이 이상치로 봤다. 클릭 간격만 표본 평균으로 바꾸면 0.22였다. **운영도 같은 상태였다**(고객이 아직 없어 피해는 없음).
- 첫 수정 뒤에도 추가 확인(0.59~0.76)이 나왔다. 클릭 2번이면 간격이 타이핑 시간을 통째로 담아 3~4초인데, 표본은 정규분포 2.5±1.5초로 좁았다. 마우스 이벤트 수도 비슷하게 좁았다. 로그정규로 바꾼 뒤 0.29~0.37 통과, 매크로는 그대로 0.95 차단(3회 반복).
- 운영 DB에 데모 사이트를 등록하는 명령은 자동 모드 분류기가 막았다(공유 자원 변경). 사용자가 직접 실행할 스크립트로 넘겼다.
- Codex 지적: 시도마다 SDK 리스너가 쌓이고 화면을 떠나도 수집이 계속됐다(SDK에 해제 수단이 없음). SDK에 `stop()`(AbortController로 리스너 해제)을 더하고, 페이지는 세션을 하나만 두고 교체·언마운트 때 멈춘다. 고객 SPA에도 쓸 수 있다. `test_stop_releases_listeners`: 옛 SDK로 35≠5 실패 → 새 SDK 통과. 브라우저 재시험에서 연속 두 번째 사람 시도가 자기 키 3개만 센 것을 확인.
- 리눅스 헤드리스 크롬은 `libasound.so.2`가 없어 못 떴다(sudo 없음). Playwright 공식 도커 이미지(`v1.58.0-noble`, `--network host`)로 돌렸다. 워크트리에서 `node_modules` 심볼릭 링크는 Turbopack이 거부해 `next dev --webpack`으로 띄웠다.

### 데이터
- 회귀 테스트 3개(클릭 2번·1번·타이핑 없음): 수정 전 코드로 2개 실패(0.84·0.74), 수정 후 전부 통과. 기존 "스크립트 > 0.80" 테스트 유지. 덜미 시험 76 통과.
- 로컬 E2E(임시 Postgres·Redis·백엔드·next dev·실제 크로미움): 데스크톱 사람 통과 3/3, 매크로 차단 3/3, 휴대폰 폭 390px 터치 통과·가로 스크롤 없음.

### 산출물
- PR #250 머지(`9714113`)·배포 성공. 선행 작업은 사용자가 직접 실행(데모 사이트 등록, 공개 키 `pk_be48…`, 도메인 suvisdev.cloud·localhost, `.env` 백업 `.env.bak-20261108-deolmi-demo`).
- 운영 확인: 파드에 `DEOLMI_DEMO_SECRET` 주입, `suvisdev.cloud/deolmi` 200, 실제 크로미움으로 사람 통과(0.32·0.37)·연속 두 번째 사람 통과·매크로 차단 0.95·휴대폰 390px 통과.

---

## 2026-11-08 (4) — 덜미 PR #207 마무리 준비(main 머지·마이그레이션 잇기)

### 작업 내용
- 사용자가 덜미 #207 마무리를 요청했다. 브랜치가 10-20 이후 main보다 크게 뒤처져 있어 origin/main을 머지했다.

### 수정/구현
- 충돌 4개(`.env.example`·`suvisdev/CLAUDE.md` 앱 표·`main.py` 라우터·`pytest.ini`)는 모두 양쪽이 같은 자리에 줄을 더한 것이다. 둘 다 살렸다.
- `.importlinter`: 덜미 전용 도메인 계약을 지웠다. 11-08 `domain-purity`(`*.domain`)가 이미 덮는다. 덜미는 새 계약(유스케이스→outbound 금지)도 예외 없이 통과했다.
- 마이그레이션 `20261020_0001`이 10-07 리비전에 달려 있어 main 쪽(`20261105_0004`)과 헤드가 둘로 갈렸다. `down_revision`을 `20261105_0004`로 옮겨 헤드를 하나로 만들었다.

### 오류·막힌 점
- Codex 지적: `deolmi/scripts/retrain_model.py`가 `.env`를 읽지 않아 서버 밖 단독 실행 때 DB 주소가 비어 실패한다 → `get_db()` 전에 `reload_env()`. 임시 DB를 가리키는 임시 `.env`만 두고(환경 변수 없이) 실행해 DB 조회까지 도는 것을 확인했다.
- 머지 전 확인: 운영 DB를 직접 읽지 않으려고 마이그레이션은 임시 pgvector 컨테이너에서만 시험했다.

### 데이터
- 임시 DB: 빈 DB → `upgrade head`(덜미 테이블 2개) → `downgrade -1` → `upgrade head` 왕복 성공.
- 백엔드 전체 시험 1305 통과(11 skip), mypy 0건, ruff check 통과, import-linter 6계약 KEPT.

### 산출물
- PR #207 머지(`2895394`), 배포 성공. 사용자 승인 뒤 선행 작업: 운영 `.env`에 `DEOLMI_TOKEN_SECRET`(64자, 백업 `.env.bak-20261108-deolmi`) → 운영 `alembic upgrade head`(`20261105_0004`→`20261020_0001`) → 머지. 머지 관문이 PR 전체 diff 리뷰를 요구해 전체를 다시 Codex 리뷰(OK).
- 배포 후: 파드에 열쇠 주입 확인, `/api/deolmi/sdk.js` 200, 빈 `/score` 422, 비로그인 `admin/stats` 401, healthz·JWKS 200.

---

## 2026-11-08 (3) — 하네스 점검: 드리프트 감지·아키텍처 계약 확대·로컬 의도 판단 제거

### 작업 내용
- 사용자 요청으로 하네스 전체를 점검하고 Codex(`codex exec -s read-only`)와 방향을 상의했다. 결정은 ADR-0009.
- 헥사고날·클린·스타 토폴로지를 하네스로 정의해 달라는 요청에 따라, SSOT(`suvisdev/CLAUDE.md` §C·§O·§P)는 두고 "검사로 강제되는 것"을 넓혔다.

### 수정/구현
- `.claude/scripts/harness_drift.py`(+시험 4): SessionStart에서 하네스 파일을 origin/main과 비교해 다르면 알린다. 옛 `git pull --ff-only` 대체.
- `suvisdev/.importlinter`: `domain-purity`(`*.domain`→`*.app`·`*.adapter` 금지, 모든 앱), `app-no-outbound`(`*.app`→`*.adapter.outbound` 직접 import 금지, 기존 9쌍은 줄이기만 하는 예외), auth·shared 계약에 news 추가. `.claude/rules/backend-architecture.md` 신설.
- 스킬 라우터에서 로컬 7.8B 의도 판단과 `skill-intent.json`·관련 시험 삭제. `protect-files.sh`와 "커밋" 단어 훅 삭제.
- 루트 `CLAUDE.md` 하네스 절: 규칙 목록(누락 2개+신규 1개), 홈 메모리 경로, 훅 설명 정정.

### 오류·막힌 점
- 메인 폴더가 `feat/deolmi-app`(57커밋 뒤)에 있어 이 세션도 옛 `CLAUDE.md`를 읽었다(자동 마무리 절 없음). origin/main을 머지하면 5개 파일이 충돌하고(열린 PR #207), 브랜치 전환은 10-20 결정과 충돌해 감지·안내로 정했다. 근본 해결(브랜치 정리)은 사용자 결정으로 남긴다.
- `.importlinter` 수정 중 news를 shared 계약의 source에 잘못 넣어 core 경유 간접 의존이 걸렸다 → forbidden에만 넣도록 바로잡았다.
- 오늘 스킬 라우터 오탐 3건(머지→충돌 해결, 하네스 점검→보안 리뷰, 학습 방향→tdd·blast-radius)은 모두 모델 판단에서 나왔다.

- 후속: 사용자 요청("하네스를 기반으로 돌아갈 수 있게 정리")으로 메인 폴더를 main으로 바꾸고 덜미 브랜치를 `~/projects/wt-deolmi` worktree로 옮겼다. 전환을 막던 하네스 사본은 main 판과 같은지 확인한 뒤 `~/harness-backup-switch-1922`로 옮겼고, 소스 없이 `.pyc`만 남은 `apps/deolmi`도 그리로 옮겼다(10-20 같은 혼란 방지). 전환 뒤 드리프트 0, 하네스 시험 59, healthz·JWKS·lora 200.

### 데이터
- import-linter: 6계약 KEPT. 탐침(viewer.domain→outbound, dispatch.app→outbound)은 BROKEN, app→inbound는 통과.

### 산출물
- PR(이 기록과 같은 PR), ADR-0009

---

## 2026-11-08 (2) — 집컴 DB 크래시 3회 → 노트북 단독 서빙 전환

### 작업 내용
- 15:32에 노트북 서버를 다시 켰다(`server_on.py`, 59초). 15:35에 집컴 Postgres가 크래시해 사이트가 530이 됐다(15:35~15:46). 15:54에 두 번째 크래시가 났다(~16:05). 사용자 결정으로 집컴 서빙을 멈추고 DB까지 노트북으로 옮기기로 했다. 끄기·켜기는 지금처럼 유지한다.
- 계획은 `_docs/NOTEBOOK_ONLY_PLAN.md`, 결정은 ADR-0008. 16:34에 세 번째 크래시가 나서 리허설을 빼고 바로 전환했다(사용자 승인).
- 집컴 Claude(Windows 앱)와는 사용자가 붙여 넣는 방식으로 주고받았다. Remote Control로 직접 연결하려 했지만 노트북 세션 목록에 집컴 세션이 나타나지 않았다.

### 수정/구현
- 운영(기기): 노트북에 `~/.venv-exaone`, `~/llama.cpp`(커밋 `869034b`, sm_89), GGUF 복사(sha256 일치), `bge-m3-cpu`(num_gpu 0)를 갖췄다. 집컴 덤프를 노트북 도커 `suvisdev-db-1`에 복원했다. `desktop-link`·`ollama-tunnel`은 disable, `lora-server`는 enable. `.env`는 `OLLAMA_EMBED_URL=…:11434`·`OLLAMA_EMBED_MODEL=bge-m3-cpu` 두 줄만 바꿨다(백업 `.env.bak-20261108`).
- 코드(PR): `k8s/ops-agent/ops_agent.py`의 끄기를 러너 → 앱 0 → Arda → DB·Redis `docker stop -t 60` → 스위치 off → lora로, 켜기를 스위치 on → DB start → lora·러너 → 앱 1(k3s가 받을 때까지 재시도) → Arda → 터널 Ready로 바꿨다. `/server/stop-all`과 집컴 코드는 삭제했다. `_wait`는 기한이 0이어도 한 번은 확인한다.
- 삭제: `k8s/failover/`(serve-agent·standby-agent·desktop-link), `k8s/sync-standby.sh`, `home-server-switch.sh`. CD는 `deploy.sh --external-db --build` 하나로, 길들 데이터 동기화의 집컴 반영 단계도 뺐다. 어드민은 "서버 끄기" 버튼 하나만 남겼다.
- 문서: 루트 `CLAUDE.md` 운영 구성, `k8s/README.md`, `k8s/ops-agent/README.md`, ADR-0008(0007은 대체됨).
- Codex 리뷰 지적 1건: 켜기 완료를 터널 Ready로만 판정하면 앱이 503이어도 성공 처리된다(파드 준비 확인이 포트만 봄). Traefik을 거쳐 `/healthz`·JWKS 200까지 확인하게 고쳤고, 실제 운영에서 `_app_healthy()`가 True인 것도 확인했다. 재리뷰 OK.
- 후속: 사용자가 어드민 화면을 캡처해 확인했다(버튼 하나·문구 정상). `bge-m3-cpu`가 VRAM 0인데도 "GPU"로 표시돼서, VRAM이 0이면 "CPU"로 나오게 고쳤다(`ops-control-card.tsx`).
- 검증: ops-agent 시험 43, 하네스 시험 84, 어드민 라우터 시험 28(운영 이미지), ruff, tsc·eslint·prettier. **어드민 화면 캡처와 실제 끄기·켜기는 하지 않았다.**

### 오류·막힌 점
- 크래시 원인: 집컴 Postgres 백엔드가 `exit code 2`로 끝났고, 복구 fsync가 10초에 파일 몇 개씩밖에 진행되지 않았다(388버퍼 체크포인트 73초). 배경은 집컴 HDD와 윈도우 쪽 CPU 경합(관리자 python 평균 3코어·게임 3개, 여유 RAM 1GB)으로 보지만 **확정은 아니다**.
- 내 실수: 집컴에 SSH로 `systemctl --user status`·`journalctl`을 불렀다가 저널 3.4GB 때문에 멈췄고, 15:42부터 CPU 96%로 부하를 보탰다(크래시 뒤라 원인은 아님). 집컴 Claude가 종료했다. 내가 처음 낸 "15:39 lora 재시작" 가설도 틀렸다(PID 1579가 1일 19시간째 그대로였다).
- 내 실수: 노트북에서 `pkill -f`·`pgrep -f` 패턴이 명령을 실행하던 셸 자신에 걸려 명령이 두 번 중간에 끊겼다(exit 144).
- 집컴 lora(:8200)는 전환 전에 두 번 다 120초 무응답이었다. 그동안 mova 추천은 Gemini 폴백이었을 가능성이 크다(사용자는 "집컴에서 lora를 돌린 적이 없다"고 함).
- 덤프 직후 집컴 Claude가 DB·Redis를 멈춰서 실시간 행 수 대조 대신 덤프 안 행 수와 대조했다. Redis 2키는 옮기지 못했다(로그인 세션이면 재로그인 필요).
- mova 28질의 하네스 25/28: 실패 3건은 이해 모델 2.4B가 "밀실 탈출 스릴러" 같은 장르 질문을 제목 평가(`evaluate`)로 오분류한 것으로, 재실행해도 같다. 이미지·모델·프롬프트·데이터가 같아 전환 탓은 아닌 것으로 판단하지만 **전환 전 측정이 없어 미확정**이다. 고친다면 코드로 막는 쪽이다(질의 전체가 제목이고 카탈로그에 없으면 추천으로).

### 데이터
- 덤프 49MB(테이블 데이터 69개). 복원 16초, 행 수 69/69 일치. 다운 16:49~16:58.

### 산출물
- PR(이 기록과 같은 PR). 집컴 예비본: 집컴 `~/backups/suvisdev_20261108_final.dump`·OneDrive `집컴이관/db_dump`.

---

## 2026-11-08 — Codex 관문: 충돌 해결 머지 커밋 결함 수정

### 작업 내용
- 11-06 (6)에 남긴 결함. #238 충돌을 풀기 전에 먼저 고쳤다.

### 수정/구현
- `.claude/scripts/codex_gate.py`: 리뷰·커밋 판정의 기준점(merge-base)을 `HEAD` 하나로 구해서, 충돌을 풀고 커밋할 때 머지 전 기준이 잡혔다. 그 결과 main에서만 바뀐 파일까지 Codex에 넘어갔고, 승인 키가 머지 판정(`gh pr merge`)의 키와 달라 다시 막혔다. 머지 중이면 `MERGE_HEAD`도 넣어 `git merge-base origin/main HEAD MERGE_HEAD`로 구한다(`commit_parents`).
- `test_codex_gate.py`: 충돌 머지 시나리오 시험 추가. 고치기 전 코드에서 `main_only.py`가 리뷰 diff에 들어가 실패하는 것을 확인했다.
- 검증: 관문·라우터 시험 84개 통과. ruff 지적 8건은 변경 전과 같은 기존 지적.

### 오류·막힌 점
- 충돌 없는 `git merge`는 `pre-commit`이 아니라 `pre-merge-commit` 훅을 부르는데 그 훅은 없다. 충돌 없는 머지 커밋은 관문을 거치지 않고, 머지 판정에서 승인을 다시 본다(기존과 같음).

---

## 2026-11-06 (7) — 서버 전체 끄기 버튼

### 작업 내용
- 사용자 요청: 서버를 완전히 끄는 버튼, 다 끄면 어디서도 안 돌게. 기존 버튼은 집컴이 이어받아 사이트가 계속 돈다.
- 사용자 결정: 집컴은 서비스만 끈다(윈도우는 켜 둠). 다시 켜기는 노트북 바탕화면 바로가기. 결정 근거 ADR-0007.

### 수정/구현
- `k8s/ops-agent`: `POST /server/stop-all`, 상태 `all-off`, `/server/start` 가 `all-off` 면 집컴부터 켬. `home-server-switch.sh`, `install-server-switch.sh home`, `server_on.py`, `install.sh` 가 바탕화면 `서버 켜기.cmd` 생성.
- 백엔드 `POST /admin/ops/server/stop-all`, 어드민 빨간 버튼과 확인 창.

### 확인
- 에이전트 시험 57개, 백엔드 어드민 시험 18개, ruff, tsc·eslint·prettier. 화면은 가짜 응답으로 켜짐·꺼짐, 900·500px 캡처 확인.
- `home-server-switch.sh` 는 가짜 명령으로 끄기 2회·켜기 흐름만 확인. `server_on.py` 는 실제 호출을 해 보지 않았다(켜진 상태에서 부르면 Arda 까지 켜므로).
- **실제 전체 끄기·켜기는 시험하지 않았다.** 집컴 sudo 설치가 필요하고 사이트가 내려가서 사용자 허락이 있어야 한다.

### 다음에 이어서 할 일
1. 사용자: 집컴 스위치 설치. 파일 복사는 권한 분류기가 막아 Claude가 하지 못했다. 명령은 `k8s/ops-agent/README.md` "처음 한 번 직접 설치".
2. 사용자 허락 뒤: 실제 전체 끄기와 `서버 켜기.cmd` 시험. 켜는 동안 집컴 `top`·`vmstat` 기록.
3. 11-06 집컴 단독 서빙 장애의 원인 확인. 첫 시험과 함께 본다.

## 2026-11-06 (6-2) — 서버 끈 동안 집컴 단독 서빙 장애(원인 미결)

### 작업 내용
- 18:42 사용자가 어드민 버튼으로 노트북 서버를 껐다(파드 발신 `/server/stop`, 작업 `ok`). 약 15분 뒤 바깥 API가 죽기 시작했다.
- 19:50 사용자 허락으로 에이전트를 직접 호출해 켰다(80초). 19:52 `healthz`·뉴스·JWKS 모두 200으로 복구됐다.

### 오류·막힌 점
- 18:58~19:03 `healthz` 503·502·무응답, 뉴스 500·502, JWKS 502·무응답. 집컴은 핑이 되지만 SSH가 내부 IP·Tailscale 모두 배너 교환 시간 초과였다. 노트북을 켠 뒤인 19:58에 SSH가 돌아왔다.
- 19:59 집컴에서 읽은 것: 파드 재시작 0, DB·Redis 컨테이너는 3일째 정상, 디스크 여유 있음, 스왑 984MB 사용. k3s 이벤트에 약 19:41 `NodeNotReady`, 백엔드 로그에 DB 연결 오류(`psycopg.OperationalError`) 다수. 커널 로그 조회에서 OOM은 보이지 않았지만 조회 권한이 충분했는지는 확인 못 했다.
- 해석(추정): 프로세스가 죽은 것이 아니라 집컴 전체가 멈출 만큼 느려졌다. 노트북이 서빙을 가져간 뒤 부하가 10대에서 2.8로 내렸다. 혼자 서빙할 때 무엇이 자원을 썼는지는 **미확인**이다.
- 앞선 재시험의 꺼진 시간은 93초여서 이 문제가 드러나지 않았다. 꺼진 상태 유지 시간이 길면 안전하다는 근거가 없다.
- 켜기 요청이 집컴 백엔드를 거치므로 집컴이 죽으면 어드민 켜기 버튼을 쓸 수 없다. 이번 복구도 에이전트 직접 호출이었다. 어드민 켜기 경로는 여전히 미확인이다.
- 의도 판단은 서버를 켠 뒤 실제 EXAONE으로 스킬 안내까지 확인했다.

## 2026-11-06 (6) — 결정 기록(ADR) 도입

### 작업 내용
- Arda처럼 결정 기록을 남기자는 요청으로 `_docs/decisions/`를 만들었다. Arda `docs/03_decision/`의 형식(상태 줄, 문제, 결정, 배제한 대안)을 따랐다.
- 사용자가 공유한 pstack 해설 영상의 자막을 읽고 설치판과 대조했다. 영상의 "대부분 모델 호출이 막혀 있다"는 원본 기준이고, 설치판 frontmatter에는 그 설정이 없다. 처음에 본문 문자열만 보고 `automate-me`가 막혔다고 잘못 판단했다가 Codex 지적으로 바로잡았다.

### 남은 결함
- 관문: main과 충돌을 해결하는 머지 커밋을 미승인 코드로 막는다. `pre_commit`의 기준이 머지 전 merge-base라 main 변경이 diff에 섞인다. 오늘은 고치지 않았다.

### 수정/구현
- `_docs/decisions/README.md`, ADR-0001~0006. `CLAUDE.md`에 작성 규칙과 자동 마무리 단계 추가.

### 운영 확인
- 사용자가 어드민 버튼으로 서버를 껐고, 에이전트 로그의 파드 발신 `/server/stop`과 작업 `ok`로 어드민 끄기 경로를 확인했다.

## 2026-11-06 (5) — 스킬 라우터 의도 판단(무료 로컬 모델)

### 작업 내용
- 단어가 아니라 의도로 스킬을 고르게 해 달라는 요청과 "모든 프로젝트는 무료" 방침에 따라 로컬 모델을 붙였다.

### 수정/구현
- `.claude/skill-intent.json`, `scripts/skill_router.py`: 규칙에 안 걸린 요청만 Ollama EXAONE 7.8B가 판단한다. 목록 밖 이름과 서브에이전트 스킬은 코드에서 버리고, 모델이 없거나 5초를 넘기면 판단 없이 진행한다.

### 데이터
- 후보 측정(직접 만든 시험 문장). 예시를 넣은 EXAONE 7.8B: 새 문장 의도 17/18·일반 5/5, 중간 0.35초. 예시 검색 bge-m3(임계 0.5): 15/18·4/5, 0.15초. 예시 전 EXAONE 7.8B는 이전 31문장에서 16/25·6/6, 정규식은 0/25(규칙 단어를 뺀 시험).
- Haiku는 25/25·6/6, 중간 3.59초였으나 요금제 사용량을 써서 제외했다.
- 정답 세트가 작고 직접 만들어 운영 성능을 보장하지 않는다.

## 2026-11-06 (4) — 스킬 자동 적용·Codex 관문·자동 머지 하네스

### 작업 내용
- 사용자가 pstack 전체 설치, 작업 구간별 스킬 자동 적용, Codex 리뷰 강제, PR 여부를 묻지 않는 자동 머지를 요청했다. 이상이 있을 때만 사용자에게 알린다.

### 수정/구현
- pstack(`michael-denyer/pstack-claude` v0.9.130)을 사용자 범위로 설치. 세션 강제 진입은 `~/.claude/pstack-models.md`의 `session hook: off`로 끔(기존 규칙과 충돌, 라우터가 대신함).
- `.claude/skill-routes.json`·`scripts/skill_router.py`: 프롬프트·파일·명령·검사 실패별 스킬 연결. pstack 67개를 모두 포함하고, 서브에이전트 스킬은 명시 요청 표현에만 연결.
- `scripts/codex_gate.py`: Codex 승인(코드 diff 해시) 없는 커밋·머지, 미완료 CI, main 직접 푸시, 마이그레이션·환경 변수 PR 머지를 차단. Stop 훅이 미완료 변경을 마무리 절차로 돌려보냄.
- `CLAUDE.md` 브랜치 전략에 "자동 마무리" 절차. 10-20의 "요청 시에만 커밋" 규칙을 대체.

### 오류·막힌 점
- 안내만 넣었더니 훅은 돌아도 모델이 스킬을 부르지 않았고, `PreToolUse` 안내는 도구 실행 뒤에야 보였다. 파일 수정·커밋의 첫 호출을 한 번 거부하게 바꿨고, 실제 `claude -p`(haiku·sonnet)에서 스킬 호출 후 재시도를 확인했다.
- 다른 명령 안의 `git commit` 문자열에 반응해 명령 위치만 보도록 좁혔다.
- pstack 첫 설치는 자동 모드 분류기가 거부했고, 사용자가 다시 명시적으로 요청한 뒤 설치됐다.
- Codex 리뷰 1~3차에서 P1 6건(파일 지정 커밋, PR 선택자, main 추적 푸시, 복합 명령 2건, CI 미등록 통과)과 P2 1건이 나왔다. P1은 모두 고쳤고, 3회 한도에서 멈춰 사용자 승인 후 4차를 받았고, 4차의 P2(CI 대상 워크플로 범위)도 고쳤다. P2(Bash로만 고친 파일은 자동 마무리 추적 제외)는 코드 설명에 한계로 남겼다.
- 5차까지의 지적 대부분이 셸 명령을 정규식으로 해석해서 생긴 빈틈이었다. 커밋·main 푸시 판정을 git 훅으로 옮겨 실제 커밋 내용·실제 대상 ref를 보게 하고, 머지만 따옴표를 지키는 파서로 해석하게 바꿨다.
- 관문은 실수 방지용이다. 승인 파일을 직접 쓰거나 다른 프로그램으로 git을 부르면 우회할 수 있다.

### 운영 시험
- 사용자 허락으로 #234 코드의 서버 끄기·켜기를 재시험했다(에이전트 직접 호출). 끄기 46초, 켜기 50초, 바깥 요청 867건 중 실패 5건. 상세는 `Desktop/뉴스/newsdesk/docs/인수인계_2026-11-06.md` 5번.
- 어드민 로그인 버튼 경로, 재부팅 뒤 유지, 꺼진 동안 Arda 로그인은 미확인.
- 경제 검색어 등록은 파드 안 스크립트 실행이 권한 분류기에 막혀 사용자 실행으로 남겼다.

### 산출물
- 위 파일, 테스트 `.claude/scripts/test_*.py`.

## 2026-11-06 (3) — 어드민 노트북 서버 켜기·끄기 + 바깥 응답이 느린 원인

### 바깥 응답이 느린 원인 (서버 위치가 아니다)

- 증상: 뉴스 API 가 바깥에서 1~4초, 6번 중 2번은 30초 제한까지 안 끝남. 파드 안에서는 0.02~0.1초.
- 구간별로 재니 DNS 0.01~0.13초는 정상. `api.`·`auth.` 은 `/cdn-cgi/trace` 가 **colo=LAX**, `www.cloudflare.com` 은 ICN. 터널 자체는 icn01·icn06 에 왕복 3ms 로 붙어 있고 터널 오류 0.
- 이 회선(KT, 175.193.x)에서 Cloudflare 무료 요금제 주소로 가는 핑은 왕복 약 340ms·손실 10~23%, `1.1.1.1` 은 2ms·손실 0. 연결을 재사용해도 응답까지 최소 0.52초.
- 결론: 요청이 서울 → LA → (Cloudflare 안) → 서울 터널로 돌아온다. **서버나 DB 를 옮겨도 줄지 않는다.** 핑 손실률은 어림값이고(ICMP 는 후순위일 수 있음), 다른 통신사는 재지 못했다. 아직 고치지 않았다.

### 처음 요청은 "DB 를 노트북으로 옮기기"였는데 옮기지 않았다

- 사용자 요청: 서버를 노트북으로 옮기고, 이 노트북에서 서버가 아예 안 돌게 하는 켜기·끄기 버튼을 어드민에.
- DB 를 옮기면 끄는 순간 DB·로그인도 꺼져 어드민에서 다시 켤 수 없고, 집컴 예비가 옛 데이터로 받을 위험이 있다. 물어보니 사용자 결정: **집컴이 이어받기(DB 유지), 끌 범위는 Arda 까지 전부.**

### 무엇을

- `k8s/ops-agent`: `POST /server/stop`·`/server/start`, 상태 파일, `laptop-server-switch.sh`(루트), `install-server-switch.sh`(사용자 sudo 1회). 순서·거절 조건은 `k8s/ops-agent/README.md`.
- 집컴이 이어받은 걸 확인한 뒤에 노트북을 내린다. 11-06 재부팅 사고에서 집컴 터널이 뜨는 데 11분 걸렸기 때문이다.
- 백엔드 `POST /admin/ops/server/{start|stop}`. 어드민 "노트북 서버 전체" 칸. 에이전트를 갱신하기 전에는 칸이 안 보인다. 읽기 실패(전환 중 530)도 3초 간격으로 다시 읽고 JSON 이 아니어도 죽지 않게 고침.

### 확인

- 에이전트 시험 40개, 백엔드 어드민 시험 17개, ruff, 화면 tsc·eslint·prettier.
- 실제 명령 형태: 집컴 kubectl·판단기 상태 읽기, sudo 규칙 visudo 검사, 러너 판별. 집컴 파드 → 에이전트 401(닿음), 토큰 해시 일치.
- 화면: 가짜 응답으로 켜짐 → 끄기 → 진행(530 한 번) → 꺼짐 → 켜기 → 켜짐, 모바일 가로 넘침 없음.

### 첫 실제 전환 (사용자 허락 "응, 시험해줘")

- 끄기 91초, 켜기 50초. 측정·한계는 `k8s/ops-agent/README.md` "실측". 바깥 요청 637건 중 서버 오류 0, 도커·k3s 를 내리는 막바지 50초에 39건 중 7건이 10초 초과.
- **찾은 버그 1 — 러너가 안 꺼짐.** 유닛이 `KillMode=process` 라 서비스는 inactive 인데 `Runner.Listener` 가 살아 GitHub 에 online. 그대로면 꺼진 노트북이 배포를 받는다. 시험 중에는 손으로 멈췄고, 코드는 러너를 맨 먼저 프로세스까지 멈추도록 고쳤다.
- **찾은 버그 2 — 사전 검사가 허술.** `sudo -n -l 명령 인자` 는 일반 관리자 권한이 있으면 규칙에 없는 인자도 허용이라 답한다. `sudo -n -l` 목록에서 NOPASSWD 규칙을 직접 찾도록 고쳤다.
- 끄는 화면 문구도 고침: `seuk.suvisdev.cloud` 는 꺼진 뒤에도 첫 화면이 200 이다. "접속되지 않습니다" → "로그인이 안 됩니다".

## 2026-11-06 (2) — news 오늘의 핫한 소식 + 내용 없는 글에 지어낸 요약 없애기

### 왜

- 사용자 요청: "제일 핫한? 제일 좋은글? 같은걸 요약해주는 모델". 조사 결과 화제를 판단하는 모델은 쓸 만한 게 없고, 반응 수치를 주는 공개 API 가 있어 **순위는 수치로, 요약은 기존 EXAONE 으로** 했다.
- 착수 전 운영 요약을 보다가 발견: HN·Reddit 링크 글은 요약 칸이 메타 정보뿐인데 모델이 제목만 보고 지어내고 있었다(Martin Fowler 'LLM Voice' → "LLM 의 음성 표현 기술", Reddit 제목 하나 → "다음 주에 출시될 예정").

### 무엇을

- `domain/feed_text.py`: 껍데기 제거, 40자 미만이면 내용 없음. 어댑터는 제목만 옮기고 `summary_ko=""`. RSS 파서도 껍데기를 걷는다. alembic `0004` 가 지난 글 정리(내용 있는 글의 요약은 안 건드림).
- `domain/hot.py`, `adapter/outbound/http/hot_sources.py`(HF·HN), `NewsHotInteractor`, `hot_*` 4칸 + 색인, `GET /api/v1/news/hot`, 스케줄러(수집 → 수치 → 요약), 요약 순서 핫한 글 우선.
- 화면 `app/news/_components/hot-section.tsx`: AI 첫 화면에만, 출처별 3건, 수치 표시.
- 피드 TLDR AI 추가(36곳: AI 23 + 경제 13).
- 제목 지시문: 음역 금지 + 예시 3개.
- 화면 수정(사용자 지적): "AI 배지 글 숨기기"가 넓은 화면에서 용어 칸 위 오른쪽 끝에 혼자 떠 있었다. `justify-between` 을 없애 "최신순" 옆으로 옮김.

### 확인

- 뉴스 테스트 91개, ruff, mypy(news 오류 0), import-linter 8/8.
- 마이그레이션: SQLite 에 0001→0004 ORM 차이 0, 데이터 정리 5가지 경우 확인, 전부 되돌림.
- 실제 API·로컬 EXAONE: HF 30건·HN 19건 오류 0, 요약 60건 176초 실패 0. 핫한 글 49건 중 내용 없어 제목만 15건(HN), 이름 잃은 제목 1건('OpenAI'→"오픈에이아이").
- 제목 지시문 비교(제목 16건, 일부는 내가 만든 표본): 이름 잃은 제목 3건 → 0건.
- 화면: 넓은·좁은 폭, 경제·검색·묶음에는 칸이 안 나옴, 가로 넘침 없음.

### 한계

- HN 링크 글은 요약이 없다(원문을 안 가져오는 원칙). 제목 번역과 수치만.
- 이미 요약된 지난 글의 망가진 이름은 그대로다(내용 없는 글만 다시 만든다).

## 2026-11-06 — news 용어 정리(고정 사전) · 노트북 재부팅 때 530 약 10분

### 작업 내용
- 사용자 요청: 오른쪽 빈 칸에 그 글의 전문 용어 설명. 넓은 화면은 글 오른쪽, 좁은 화면은 글 아래.
- `domain/glossary.json`(98개) + `glossary.py` — 제목·요약에서 찾아 읽을 때 붙인다. DB·GPU 안 씀, 마이그레이션 없음.

### 오류·막힌 점
- **모델 방식을 만들어 재 보고 버림.** EXAONE 7.8B 로 요약과 함께 시키면 '역기구학'을 정기구학 뜻으로 설명, 흔한 말('협업'·'대시보드')을 고름. 용어마다 글 맥락을 주고 따로 물어도 글당 15초(요약만 3초)에 'MiMo V2.6'(샤오미 모델)을 통신 기술 MIMO 로 설명. 공부용 화면에서 틀린 뜻은 치명적이라 고정 사전으로.
- 사전 첫판의 영어 `attention`(주목)·`alignment`(구조 정렬)이 일상 뜻까지 잡음 → 기술 용어 꼴만 남김.
- **운영 530**: 11-06 11:52 KST 노트북 재부팅 → 노트북 DB 터널(desktop-link)이 집컴 SSH 응답 없음으로 재시도 32회, 집컴 부하 평균 49(`docker ps` 도 멈춤), 집컴 cloudflared 파드가 ContainerCreating 11분. 12:01 무렵 복구. 평소 전환 약 31초(10-05 실측)와 다르다. 집컴 부하 원인은 못 찾음 — **미결**.
- 작업 폴더가 임시 폴더라 밤새 `node_modules` 일부가 지워져 린트가 깨짐 → `pnpm install --force`.

### 데이터
- 운영 요약 진행(11-06 12:00): AI 1,035건 중 1,034건, 경제 1,769건 중 703건, 실패 기록 17건.
- 테스트 54 → 63. 화면 1280px·375px 확인.

### 산출물
- 브랜치 `feat/news-glossary`.

---

## 2026-11-05 (6) — news 한국어 제목·요약 (노트북 EXAONE 7.8B)

### 작업 내용
- 사용자 요청: 논문 같은 영어 글은 한국어로 옮기고, 전부 읽을 수 없으니 요약해서 흥미로운 것만 들어가 보게.
- 비용 0 을 위해 노트북 올라마 EXAONE 3.5 7.8B. 영어 글은 제목 번역 + 2~3문장 요약, 한국어 글은 요약만(원제 그대로).
- 수집 뒤 스케줄러가 `NEWS_SUMMARY_BATCH`(80)건까지, AI 섹션 먼저. 화면은 한국어 제목 + 작은 원제 + 'AI 요약' 표시, `/search` 가 한국어 제목·요약도 찾음.

### 오류·막힌 점
- 7.8B vs 2.4B(실제 글 5건): 2.4B 는 영어 제목을 옮기지 않고 1건은 요약이 비어 탈락. 7.8B 글당 2.5~3.7초.
- 첫 지시문("왜 중요한지")에서 원문에 없는 평가("로봇 제어 분야에 중요한 발전")가 붙음 → "원문에 없는 평가 금지"로 바꾸자 사라짐.
- 윈도에서 `127.0.0.1:11434` 는 모델 없는 윈도용 올라마(404) — WSL 올라마는 WSL IP 로 붙어 시험.
- Next 16 개발 서버의 fetch 캐시는 `.next/dev/cache/fetch-cache` 다(`.next/cache` 가 아님). 옛 위치를 지워 캐시가 안 비워져 한참 헤맸다.

### 데이터
- 실제 어댑터로 실제 글 6건: 2.4~3.8초(첫 글 7.5초). 실제 코드 흐름(인터랙터·저장소·어댑터)으로 미리보기 DB 27건 요약 실패 0, 15건 45초·12건 35초.
- 테스트 39 → 54, ruff·mypy(news) 0건·import-linter 8 kept, 마이그레이션 0001~0003 ↔ ORM 차이 0. 프론트 type-check·lint 통과, 375px 화면 확인.

### 산출물
- 브랜치 `feat/news-ko-summary`. 운영 반영엔 `alembic upgrade head`(0003) 필요 — 배포와 마이그레이션 사이에는 뉴스 API 가 새 칸을 못 찾아 500.

---

## 2026-11-05 (5) — news 운영 첫 수집 + 국내 AI 매체 시각 9시간 어긋남

### 작업 내용
- 운영 DB `20261105_0002` 적용(사용자), 노트북 `.env` `ENABLE_NEWS_SCHEDULER=true`(사용자) → `backend-deploy` 수동 실행으로 반영.
- 첫 수집(노트북 로그): 탭 0 · RSS 35 · 받음 1,560 · 새 기사 1,537 · 판정 690(전부 normal) · 오류 0. 집컴 수집 줄 0(의도대로).
- `suvisdev.cloud/news` 에 글이 보임. 처음 한 번은 수집 전 빈 응답이 Vercel 캐시(revalidate 120초)에 남아 "아직 모인 글이 없습니다"가 떴고, 다시 열자 정상.

### 오류·막힌 점
- **AI타임스·인공지능신문 글 시각이 9시간 미래**(화면 "11. 6. 오전 03:18", 실제는 11-05 18:18 KST). 두 피드 날짜가 `2026-11-05 17:27:15` 처럼
  시간대 없이 한국 시각이라 feedparser 가 UTC 로 읽음 → AI 메인 맨 위를 이 두 매체가 차지.

### 수정/구현
- 피드 설정 `naive_tz`(예 `"+09:00"`) → `FeedSource.naive_tz_minutes`. 날짜 끝에 시간대(Z·±hh:mm·GMT 등)가 없을 때만 그 시간대로 읽는다. 두 피드에 `+09:00`.
- 받아 둔 실제 피드로 확인: AI타임스 `17:27:15` → `08:27:15Z`. 테스트 37 → 39.
- 이미 저장된 두 매체 글(운영 약 100건)의 시각은 이 코드로는 안 바뀐다 — 운영 DB 손보기는 사용자 결정.

---

## 2026-11-05 (4) — news 2단계: 화면(suvis/app/news) + news.suvisdev.cloud 연결

### 작업 내용
- `suvis/app/news` 를 서버 컴포넌트로 만들었다. 섹션 전환(AI 기술 기본 · 경제 부록), 검색 폼(GET), 출처 묶음 탭, 주제(저장 검색어) 탭,
  기사 목록(제목=원문 링크·매체·묶음·KST 시각·요약 3줄), 배지는 `<details>` 로 누르면 이유 + "자동 판정이라 틀릴 수 있음",
  "AI 배지 글 숨기기"(쿼리 `hide_ai=1`), 더 보기. 필터는 전부 쿼리만 바꾸는 링크라 클라이언트 JS 가 없다.
- `next.config.mjs` rewrites: 호스트가 `news.suvisdev.cloud` 일 때 `/` 만 `/news` 로. 화면 안 링크는 경로 없이 쿼리만 써서
  `news.suvisdev.cloud/?section=economy` 와 `suvisdev.cloud/news?section=economy` 가 둘 다 동작한다. apex `/news` 301 은 도메인 연결 전이라 넣지 않았다.
- 허브 타일 `AI 소식`(href `/news` — 도메인 연결 전에도 열림), 아이콘 `public/news-icon.svg`.

### 오류·막힌 점 (화면 확인 중 발견)
- **한겨레 경제 RSS 는 글에 날짜가 없다**(title·summary·link·category 뿐). 날짜 없는 글은 수집 시각으로 정렬돼 첫 수집분 30건이 경제 첫 화면을 다 차지했고,
  마지막 글에 날짜가 없으면 "더 보기"가 사라졌다. → 피드에서 빼고(경제 13곳), API 에 `sort_at` 을 더해 다음 쪽 기준을 published_at 대신 `sort_at` 으로.
- **머니투데이 제목의 개체가 두 번 인코딩**(`&amp;quot;`)돼 화면에 `&quot;`·`&#039;` 가 보였다. → RSS 파서 `_text` 가 한 번 더 `html.unescape`. 테스트 추가.
- 개발 서버가 `revalidate` fetch 응답을 캐시해 백엔드를 고친 뒤에도 옛 응답이 보였다 → 그때는 `.next/cache/fetch-cache` 를 지웠는데,
  (6)에서 확인해 보니 Next 16 은 `.next/dev/cache/fetch-cache` 를 쓴다. 그때 풀린 건 캐시 시간(120초)이 지나서였을 가능성이 크다.

### 데이터
- 화면 확인: 로컬 미리보기 API(실수집 SQLite 사본 1,564건) + `next dev`. 사본에만 배지 표시 확인용 판정 2건(AI 작성·AI 생성 의심)을 넣었다 — 실제 판정 아님.
  묶음 탭(논문)·주제 탭(mixture of experts)·경제 섹션·배지 펼치기·더 보기(`before=sort_at`)·검색("transformer", 결과 없음 문구)·375px(가로 넘침 없음, 문서 폭 375) 확인.
- `Host: news.suvisdev.cloud` 로 `/?section=economy` 요청 → 경제 뉴스 화면, 일반 호스트 `/` → 홈(타일 `AI 소식` 보임).
- 프론트 `type-check`·`lint` 통과. 백엔드 테스트 36 → 37, ruff·mypy(news) 0건·import-linter 8 kept.
- 콘솔 404 1건은 방문자 통계 ping — 미리보기 API 에 analytics 라우터가 없어서(화면 문제 아님).

### 산출물
- 브랜치 `feat/news-web`. 사용자 몫: 운영 DB `alembic upgrade head`, Vercel 도메인 `news.suvisdev.cloud` 추가, Cloudflare `news` CNAME.

---

## 2026-11-05 (3) — news 섹션 개편: 메인 AI 기술 · 부록 경제

### 작업 내용
- 사용자가 목적을 밝힘: **새 AI 기술·아키텍처 변화를 바로 알아 공부하려는 것**. 1단계의 최신 뉴스 13곳(종합지)은 목적과 맞지 않아,
  메인은 AI 1차 출처, 경제는 부록으로 두고 둘 다 검색해서 볼 수 있게 했다.
- 후보 RSS 를 직접 받아 응답·최신 글을 확인(AI 26곳 중 22곳 채택, 경제 16곳 중 14곳). 안 된 곳: Anthropic·Meta AI 404, r/MachineLearning 429, 이데일리 응답 없음.

### 오류·막힌 점
- **영어 1차 출처에 기사 판정 규칙을 그대로 돌리면 오탐.** 받아 둔 AI 피드(국내 AI 매체 제외 3,321건)에 0.1.1 규칙을 돌리니 'AI 생성 의심' 13건
  (AWS ML 4·Latent Space 3·MS Research 2·r/LocalLLaMA 2·Interconnects 1·OpenAI 1), 보류 208건(NVIDIA 99/100 등). 같은 날 경제 언론 982건은 0건.
  → 판정 범위를 출처 묶음으로 제한(국내 AI 매체·경제 언론·뉴스 검색). 범위 밖은 본문도 저장하지 않는다.
- OpenAI 피드 1,359건·Hugging Face 897건처럼 보관본 전체를 주는 피드 → 피드당 최신 50건(`max_items`).
- arXiv RSS 의 절반이 개정 공지(cs.CL 159건 중 69, cs.LG 445건 중 193) → `Announce Type: replace*` 건너뜀, 머리말 제거.
  arXiv 는 하루치가 같은 시각이라 50건으로 자르면 잘려 나가서 300건으로 둠.
- SBS RSS("개인 리더 이용만 허용") 는 경제 섹션에도 넣지 않음.

### 수정/구현
- `domain/sections.py`: 섹션(ai·economy), 묶음 8개, `JUDGED_GROUPS`. `latest_feeds.json` 36곳(묶음 표시), 로드할 때 묶음 검사.
- 수집: 검색어 탭이 자기 섹션의 이번 주기 RSS 글을 관련성으로 고름(AI 탭은 검색 API 없이 동작), 경제 탭만 뉴스 검색 API 를 더 씀.
  같은 주소는 먼저 온 RSS 묶음을 남김. `CollectReport.not_judged`.
- 읽기: `/sections`, `/topics?section=`, `/latest?section=&group=`(기본 ai), `/search?q=&section=`(모아 둔 기사 제목·요약, LIKE escape). 운영자 탭 생성에 `section`.
- alembic `20261105_0002`(news_articles.section·feed_group + ix(section, sort_at), news_topics.section). 0001 이 운영에 아직 안 올라가 `upgrade head` 한 번에 둘 다 반영된다.

### 데이터
- 테스트 25 → 36개 통과. ruff·format 통과, mypy(news) 0건, import-linter 8 kept. 마이그레이션 0001+0002 ↔ ORM 비교 차이 0, 되돌리기 깨끗.
  (로컬 mypy 는 viewer `oauth_router.py:83` 1건을 내는데 main 에서도 같다 — 로컬 venv 의존성 차이, CI 는 통과.)
- 로컬 SQLite 실수집(네이버 키 없음): 피드 36곳 전부 응답, 1,564건(AI 947·경제 617) 37.8초, 두 번째 주기 새 글 2건.
  판정 717건(국내 AI 매체 100·경제 언론 617) 전부 normal, 판정 범위 밖 847건, 본문 저장은 조선비즈 49건뿐.
  검색어 탭: "mixture of experts" 17건·"agent" 100건 이상·"금리"(경제) 8건. `/search` "transformer" 41건·"환율"(경제) 10건.

### 산출물
- 브랜치 `feat/news-ai-sections`. 운영 반영 전 사용자 작업은 1단계와 같다(`alembic upgrade head`, 노트북 `.env` 스케줄러, 네이버 키는 경제 검색에만).

---

## 2026-11-05 (2) — 배포: 집컴 예비 동기화가 47초 차이로 실패 표시

### 작업 내용
- PR #224(news 1단계) 머지 후 backend-deploy 가 "예비 서버 동기화"에서 실패. 10-30(#223)도 같은 단계·같은 증상이었다.
  노트북 롤아웃은 성공, `api.suvisdev.cloud/healthz` 200. 실패 뒤 단계인 "외부 응답 확인"은 두 번 다 건너뛰어졌다.

### 오류·막힌 점
- 집컴 `rollout status --timeout=600s` 가 "1 old replicas are pending termination" 에서 시간 초과 — 새 파드가 Ready 전이라 옛 파드가 안 내려간 것.
- 집컴 파드 시각(UTC): 06:17:37 재시작 → 06:19:59 컨테이너 시작(이미지 받기 1분 15초) → 06:26:16 첫 로그(파이썬 import 6분) →
  06:26:53 matplotlib 폰트 캐시 생성 경고 → 06:28:07 서버 시작 → 06:28:25 Ready. 대기 종료는 06:27:38, **47초 차이**. 그 뒤 롤아웃은 끝나 집컴도 새 버전이었다(거짓 경보).
- 원인: 집컴 WSL 가상 디스크가 `D:\WSL\Ubuntu\ext4.vhdx`(WD20EZAZ **HDD**, 126GiB). 캐시가 식으면 torch 등 라이브러리를 HDD 에서 읽는다.
  같은 이미지가 노트북에서는 컨테이너 시작부터 Ready 까지 21초. 10-28 이후 의존성 파일 변경은 없다.
- 집컴 롤아웃 기록(재시작 요청 → backend 완료): 10-20 33초, 10-28 3분 4초·9분 19초, 10-29 3분 59초, 10-30·11-05 10분 초과.
- C:(SSD 465GB)는 여유 128GB 라 vhdx 를 옮길 수 없다.

### 수정/구현
- `k8s/sync-standby.sh`: 롤아웃 대기 600 → 1200초(`STANDBY_ROLLOUT_TIMEOUT`).
- `k8s/backend.yaml`·`auth.yaml`: `progressDeadlineSeconds: 1200` — 기본 600초로 두면 대기를 늘려도 진행 기한 초과로 먼저 실패한다.
- `backend-deploy.yml`: "외부 응답 확인"을 "예비 서버 동기화" 앞으로 — 집컴이 실패해도 서빙 쪽 확인은 돈다.
- `Dockerfile`: `MPLCONFIGDIR=/opt/matplotlib` 고정 + 빌드 때 폰트 캐시 생성. 작은 이미지로 시험: 새 컨테이너 두 번 모두 캐시를 그대로 쓰고
  (`generated new fontManager` 없음), 캐시 없는 위치로 돌린 대조군만 새로 만든다.
- 11-05 news 항목의 경로 줄바꿈 깨짐(`뉴스/newsdesk`) 수정.

### 데이터 (PR #225 머지 뒤 배포 run 41990402131)
- 전 단계 성공. 노트북 배포 1분 8초 → 외부 응답 확인 api 200·auth 200(9초) → 예비 서버 동기화 13분 34초(정리 단계 포함).
- 집컴 backend 파드: 생성 07:56:06 → 컨테이너 시작 07:57:30 → 첫 로그 08:03:55 → 서버 시작 08:05:42 → Ready 08:05:59.

| 집컴 | #224 배포 (전) | #225 배포 (후) |
|---|---|---|
| 파드 생성 → Ready | 10분 45초 | 9분 53초 |
| 컨테이너 시작 → 첫 로그(라이브러리 읽기) | 6분 17초 | 6분 25초 |
| 폰트 캐시 생성 경고 | 있음 | 없음 |
| 첫 로그 → 서버 시작 | 1분 51초 | 1분 47초 |

- **폰트 캐시 굽기의 시간 단축은 사실상 없다(4초).** 06:26:53~06:28:07 의 74초를 폰트 캐시 시간으로 봤지만 그 사이 다른 import 가 같이 돌고 있었다.
  전체가 52초 빨라진 것은 이미지 받기·init 차이(2분 19초 → 1분 24초)다. 실패를 없앤 것은 대기·진행 기한 1200초다.
- 이번 9분 53초도 옛 대기 600초에 거의 닿는다. 근본 원인(HDD 에서 라이브러리 읽기 6분)은 그대로다.

### 산출물
- PR #225 머지(`d280625`). 이 측정 정리는 브랜치 `docs/standby-measurement`.

---

## 2026-11-05 — news.suvisdev.cloud 1단계: 수집 뼈대 + AI 기사 배지 판정

### 작업 내용
- 새 개인 프로젝트 news.suvisdev.cloud. 뉴스를 검색어 탭·최신 뉴스 탭으로 모으고, AI가 만든 기사에는 숨기지 않고 배지를 단다.
  판정 하네스는 바탕화면 `뉴스/newsdesk`(Claude 스킬 `news-ai-filter`)에서 먼저 만들고, 그 판정 코드를 `apps/news/domain/ai_filter/` 로 그대로 옮겼다.
- 사용자 결정(인터뷰): 공개 읽기 전용, 카테고리 = 검색어, 방문자도 검색, 애매한 기사는 집컴 올라마 2차 판정, 운영자 아침 메일. 매일 최신 뉴스 수집 추가.

### 수정/구현
- `apps/news` 헥사고날 앱: 수집·읽기·운영자 인터랙터, 네이버 뉴스 검색 어댑터(개발자센터·API HUB 헤더를 URL 로 고름), RSS 어댑터(`latest_feeds.json` 13곳),
  `NewsPgRepository`(Postgres 전용 구문 없이 — SQLite 로 테스트), 스케줄러(`ENABLE_NEWS_SCHEDULER`, 기본 꺼짐), 공개 API `/api/v1/news/topics·latest`, 운영자 API `/admin/topics·collect`.
- 원문 페이지는 가져오지 않는다(저장소 기존 저작권 원칙). 판정은 제목·요약 + RSS 가 직접 준 본문만. 요약만 있는 기사는 본문 신호를 n/a 로 둔다.
- alembic `20261105_0001`(news_topics·news_articles·news_topic_articles·news_verdicts), env.py 에 NewsBase 등록, `.importlinter` 에 news(스포크 독립 + 도메인 순수성), pytest.ini, `.env.example`.

### 오류·막힌 점
- 실제 RSS 13곳 737건을 돌리자 'AI 생성 의심' 3건이 전부 SBS 방송 요약 — 번호 목록(`1.`·`01.`)을 마크다운 글머리로 센 탓. 글머리표(`-` `*` `•`)만 세도록 바꾸고 하네스 0.1.1 → 같은 737건에서 0건.
- SBS RSS 본문에 "RSS 피드는 개인 리더 이용 목적으로 허용, 피드를 이용한 게시 등 무단 복제 금지" 문구가 있다. 공개 화면에 RSS 기사를 보여 주는 범위는 사용자 결정으로 남김.

### 데이터
- 로컬 SQLite 실측(네이버 키 없음): RSS 13곳 737건 수집 11~21초, 두 번째 주기 중복 0, 본문 제공 매체는 조선·SBS·ZDNet(+연합 일부).
- 합성 기사 17건 회귀(가상 매체): C 모드 normal 8/0/0, ai 0/1/7 — 규칙을 보고 만든 기사라 성능 수치가 아니다.

### 산출물
- 브랜치 `feat/news-collector`. 검증: news 테스트 25개 통과, ruff·format 통과, mypy strict(news) 통과, import-linter 8 kept.
- 운영 반영 전 사용자 작업: 운영 DB `alembic upgrade head`, 네이버 검색 API 키, 노트북 `.env` `ENABLE_NEWS_SCHEDULER=true`.

## 2026-10-28 (3) — 운영 제어 3단계: 관리자 홈 카드 + 동작 비동기

### 작업 내용
- 관리자 홈에 "운영 제어 · 노트북" 카드: Arda 켜기·끄기, AI 면접 CPU/GPU, GPU VRAM 막대, Ollama 모델 올리기·내리기.
- 동작을 비동기로 바꿈: Arda 켜기·GPU 전환·모델 로드가 1~3분 — Cloudflare 가 100초 넘는 요청을 524 로 끊는다.

### 수정/구현
- ops-agent: 동작은 입력 검사 뒤 202 로 접수하고 스레드에서 실행, `/status` 에 job(action·target·state·error·시각). 실패해도 잠금 해제.
- 백엔드 admin_ops_router: 동작 대기 330초 → 20초(접수만 기다림).
- suvis: `lib/admin-dashboard-api.ts` getOps·postOps, `app/admin/_components/ops-control-card.tsx`(job 도는 동안 3초, 평소 30초마다 상태 갱신, 끄기는 확인 창).

### 오류·막힌 점
- ops-agent 시험 1개가 이 PC 의 실제 모드 파일(gpu)을 읽어 실패 → 시험마다 임시 모드 파일로 분리.
- PR #219 배포가 집컴 동기화에서 실패(집컴 부하로 backend 교체 10분 초과). 시간 초과 뒤 교체는 끝나 있었다(새 파드 Running 확인).

### 데이터
- 없음.

### 산출물
- 브랜치 `feat/resume-v23-popular-award`.
- 브랜치 `feat/admin-ops-card`. ops-agent 시험 21개, 백엔드 시험 14개, tsc·eslint 통과(새 파일만 prettier, 기존 파일은 원래 서식 그대로).

---

## 2026-10-28 (2) — 운영 제어 2단계: 백엔드 /viewer/admin/ops

### 작업 내용
- 관리자 버튼의 서버 쪽. 브라우저 → 이 API(관리자 JWT) → 노트북 ops-agent(토큰은 서버 안에만).

### 수정/구현
- `apps/viewer/adapter/inbound/api/v1/admin_ops_router.py`: GET `/admin/ops`(상태, 못 닿으면 reachable=false),
  POST `/arda/{start|stop}`, `/arda/ai-mode`, `/ollama/{load|unload}`. 경로·본문은 Literal·Field 로 고정(에이전트 부르기 전 422),
  에이전트 거절은 상태 코드 그대로, 누가 무엇을 눌렀는지 로그. `/arda/ai-mode` 를 `/arda/{action}` 앞에 둠(뒤면 422).
- `.env.example`: `OPS_AGENT_URL`(노트북 Tailscale IP — 노트북·집컴 파드 모두 401 로 닿음 실측), `OPS_AGENT_TOKEN`.

### 오류·막힌 점
- 없음. 운영 .env 에 두 키 추가와 Secret 반영은 사용자 몫(운영 시크릿 파일).

### 데이터
- 없음.

### 산출물
- 브랜치 `feat/admin-ops-api`. 시험 14개(관리자만·고정 경로 전달·잘못된 동작 422·거절 코드 유지·못 닿음·토큰 없음), ruff·mypy(새 파일)·lint-imports 7 kept.

---

## 2026-10-28 — 운영 제어 에이전트 1단계(노트북)

### 작업 내용
- 사용자 요청: 메인 도메인 관리자 페이지에서 mova·길들·Arda 를 버튼으로 켜고 끄고, 쓰는 모델을 GPU 에 올리고 내리는 버튼.
  5단계로 나눔(1 노트북 에이전트 · 2 백엔드 /admin/ops · 3 관리자 카드 · 4 mova·길들 점검 모드 · 5 집컴). mova·길들 끄기는 점검 모드(사용자 결정).
- 같은 날 Arda 는 AWS 종료 뒤 노트북 온프레미스로 옮김(Seuk-Team/Arda#371·#374, 자동 기동).

### 수정/구현
- `k8s/ops-agent/ops_agent.py`(표준 라이브러리만): GET /status(Arda 컨테이너·GPU·Ollama), POST /arda/start·stop, /ollama/load·unload.
  토큰(X-Ops-Token, 상수 시간 비교) + 출발지 제한(127/8, k3s 10.42/16, Tailscale 100.64/10) + 고정 인자 + 설치된 모델만 + 동작 잠금(409).
- `install.sh`(토큰 생성·systemd 유저 서비스, 실행 파일은 ~/.local/lib 로 복사), `ops-agent.service`, README, 시험 16개.
- 사용자 추가 요청: Arda 음성 인식·표정 모델도 GPU 로(지금은 CPU — STT 답변당 30~100초). `/arda/ai-mode` 추가(모드 파일 기억, 거짓말 탐지만 재생성),
  Arda 쪽 GPU 덮어쓰기는 Seuk-Team/Arda#375. 실측: 5초 오디오 0.62초 on cuda, VRAM 약 1.3GB. 시험 19개.

### 오류·막힌 점
- 임베딩 모델은 /api/generate 를 400 으로 거절 → /api/embed 로 같은 keep_alive 를 보내게 고침(실측 후).
- systemd 유저 서비스 설치는 권한 분류기가 막음 → 사용자가 install.sh 직접 실행.
- 설치 뒤 /status 의 GPU 가 빈 목록 — systemd 유저 서비스 PATH 에 /usr/lib/wsl/lib(nvidia-smi)가 없음 → which 실패 시 그 경로로 찾게 고침(최소 PATH 로 재현·확인).

### 데이터
- 없음.

### 산출물
- 브랜치 `feat/ops-agent`. 노트북 실측: /status(Arda 7개·RTX 4060·모델 6개), 없는 모델 404, nomic-embed-text 올리기·내리기, 토큰 없음 401.

---

## 2026-10-20 (5) — Codex 수정 확인 리뷰 → 남은 7건 처리

### 작업 내용
- 사용자 "나머지 지적도 다 고쳐졌는지, 추가 지적이 있는지" → Codex 5개(백엔드·프론트·길들·인프라·덜미)로 오늘 지적 62건을 현재 코드와 대조.
  결과: 고쳐짐 52, 일부만 5, 미수정 2, 사용자 작업 대기 3. 새 지적 5건(관리자 계정의 사용자 기능 호환성, OAuth 이전 세션 정리 시간 제한,
  모바일 세션 갱신 경합, 산책 중복 저장, 임베딩 작업 중 리뷰 수정). 새 지적 5건은 이번 작업 범위 밖 — PROGRESS 후속 8번.
- 사용자 "남은 7건 차례대로 고쳐줘" → 처리.

### 수정/구현
- 로그아웃 경합: `services.refresh`가 계정 조회(await) 뒤 계열 폐기를 다시 확인 — 회전 직후 확인만으로는 조회 중 로그아웃을 놓쳤다.
- 공개키 조회: viewer 2곳 + 같은 유형인 auth 3곳(모바일 구글, auth 구글·카카오 어댑터)을 모듈 단일 `PyJWKClient(timeout=5)` + `asyncio.to_thread` + `leeway=60`으로 통일.
- claim 키 유실 시 재회전: 레코드에 사본을 두는 처리를 넣었다가 Codex가 동시 요청 틈을 지적 → 운영 Redis를 읽기로 확인(`maxmemory 0`·`noeviction`·축출 0)해 일어나지 않는 상황으로 판단, 되돌리고 전제를 docstring에 남김.
- 구버전 used=True 호환: 유예 키를 쓴 버전은 PR #213 중간 커밋이라 main에 나간 적이 없음을 `git log --first-parent`로 확인 — 코드 변경 없이 주석.
- 동시 갱신 응답 경합: 서버가 응답 도착 순서를 알 수 없어 한계를 docstring에 명시. Codex 해결안(고정 세션 ID + BFF 서버 쪽 회전)은 인증 구조 변경이라 사용자 결정으로 PROGRESS 후속 7번에 기록.
- 길들 겨울 후보(`WORK_LOG_GILDLE.md` 10-20), PROGRESS의 낡은 "Play 인증 대기" 문구 정정.
- 검증: auth·viewer·gildle pytest 399 통과, ruff·import-linter·mypy strict(CI 명령) 통과. Codex 재리뷰 "문제 없음".

### 오류·막힌 점
- 새 지적 5건은 미처리(PROGRESS "10-20 리뷰 수정 후속" 8번에 기록). 늦은 응답 경합은 구조 변경이 필요해 미결.

### 데이터
- 없음(운영 Redis 설정 읽기만).

### 산출물
- 미커밋(사용자 확인 후 PR).

---

## 2026-10-20 (4) — 구글 로그인 502(집컴 서빙 중)

### 작업 내용
- 사용자 "로그인이 안 된다" — 새로 가입할 필요 없음을 먼저 확인하고 원인 조사. 노트북이 집 밖이라 집컴이 서빙 중이었다.

### 수정/구현
- 로그: 구글 토큰 교환 200 직후 콜백 502(재시도는 state 1회 소비로 400 — 정상). 502를 내는 곳은 구글 어댑터의 id_token 검증뿐.
- 배제한 것: 오늘 바꾼 state 쿠키 확인(통과함), 집컴 시계(chrony 오프셋 μs, 구글 Date와 일치 — 오히려 노트북 WSL이 10초 빠름), 집컴 파드의 구글 JWKS 조회(0.13초 정상).
- Cloudflare가 502 본문을 자기 화면으로 가려 원인 문구를 볼 수 없었음 → PR #215: id_token 검증 `leeway=60`(구글·카카오), PyJWKClient 재사용·조회 제한 5초, 콜백 실패 시 분류·원인 예외 로그(공급자 응답 원문 제외). Codex 리뷰 2회 → 문제 없음.
- 배포 후 재시도 → 로그인 성공(로그 `콜백 완료 — kind=session`).

### 오류·막힌 점
- 원인 문구를 끝내 못 봐서 **원인은 미확정**(시각 판정 여유 부족 또는 일시적 공개키 조회 실패 추정). 재발하면 이제 로그에 원인이 남는다.

### 데이터
- 없음.

### 산출물
- PR #215 머지(`3de11b8`), 배포 성공.

---

## 2026-10-20 (3) — Codex 전체 리뷰 → 6개 영역 일괄 수정

### 작업 내용
- WSL에 붙인 Codex CLI와 역할 분담 결정: **Claude가 수정, Codex가 리뷰**(`~/.codex/AGENTS.md`, Codex OK 전엔 커밋·머지 금지 — 루트 CLAUDE.md "브랜치 전략").
- Codex에게 저장소 전체를 읽기 전용으로 영역별 4갈래 리뷰 → 45건. 심각도 높은 건을 Claude가 코드로 재확인(1건 오탐: `components/api/chat`은 라우트 아님 — 단 `app/api/chat`은 실제 라우트였음).
- 사용자 "전체 수정" 지시 → 6개 영역을 git worktree 분리 에이전트로 병렬 수정, Codex 재리뷰(인증 4회·프론트 3회·덜미 2회) 후 PR·CI·머지.

### 수정/구현 (PR)
- **#210 인프라**: 길들 데이터 배포를 집컴에도(sha256 비교), serve-agent가 auth(JWKS)도 확인, 집 밖 CD도 Secret·매니페스트 apply(`deploy.sh --no-tunnel`), 올라마 중계기 원본을 운영 구성에 맞춤, PROGRESS 운영 구성 현행화.
- **#209 mova·DB**: mova 임베딩을 768차원으로 명시(허브 기본 1024로 생성돼 저장 실패하던 것), alembic env에 누락 ORM 3개 등록(autogenerate 테이블 삭제 제안 3→0), 리뷰 수정 시 임베딩 무효화, LoRA read 타임아웃 무재시도(최악 120초+→60초), 감정분석 스케줄러 빈 배치 영구 종료 수정, `.env.example` API 게이트 범위 정정.
- **#211 길들**: 단일 선호 차도 페널티 누락, 겨울 안전 → 결빙 회피(추천 후보·장소 경유), 앱: 저장 실패 재시도·이탈 확인·세션 만료 반영·목록/통계 갱신·강제 업데이트 버튼, Play 가이드 현행화.
- **#213 인증**: 모바일 refresh 재사용 탐지가 정당하지 않은 요청에도 세션을 폐기하던 문제 수정, admins 로그인 sub 음수화(users.id 충돌 제거)+옛 관리자 세션 거부, admins와 같은 username 가입 409, refresh 때 계정·역할 재확인, OAuth state 브라우저 쿠키 결합(로그인 CSRF), email_verified 보존, 카카오 닉네임 충돌·동시 가입, 웹 refresh SET NX 선점+10초 유예+늦은 중복 409 `refresh_superseded`, 로그아웃은 계열 직접 폐기.
- **#212 프론트**: 무인증 Gemini 라우트 3개 삭제(호출처 없음, Vercel 키 비용 위험), OAuth 로그인 시 이전 계정 refresh 쿠키 제거, 동시 갱신 합치기, 인증 라우트만 `proxy.ts`로 만료 전 갱신(multipart 제외), 인증 서버 장애 503·무응답 5초·409 쿠키 유지, 비밀번호 로그인 관리자 role 반영, 없는 API를 부르던 타이타닉 승객목록 화면 삭제, 테마·인증 문서 현행화.
- **#207 덜미(머지 보류)**: 터치·키보드 사용자 오탐 개선, jti·속도 창 Redis 이전(서빙 전환 후 재사용 차단), 응답 후 이벤트 기록(요청 세션 미사용 — 풀 1개 동시 20건 정체 없음), 속도만으로는 challenge까지, 거대값·inf 422, 신호 위조 한계 문서화, ROADMAP 순서.

### 오류·막힌 점
- 덜미 새 파일이 `.gitignore`의 `cache/` 규칙에 걸려 커밋에서 빠짐 — 작업 폴더 기준 테스트는 통과. Codex가 발견 → 폴더명 `kvstore/`, 검증을 `git archive HEAD` 깨끗한 체크아웃으로.
- `codex exec`가 stdin을 기다리며 10분 정지 → `< /dev/null`. `codex review --base`는 프롬프트와 함께 못 씀 → `codex exec -s read-only`.
- refresh 유예 설계가 리뷰마다 새 경합을 드러냄(used/grace 비원자 → SET NX claim → 로그아웃·늦은 중복·폐기 경합) — 4회 반복.
- #212·#213은 마지막 수정을 Codex 재확인 전에 머지 → 사용자 지시로 규칙화("Codex OK 후 커밋") 후 사후 리뷰.

### 데이터
- 운영 DB 변경 없음. 검증은 임시 pgvector·redis 컨테이너(실제 `.env`는 빈 파일로 가림)만.

### 산출물
- PR #208~#213 머지(배포 `0d55db5` 성공, 공개 API·JWKS 200 확인). 리뷰 원문은 세션 임시 폴더(공개 저장소에 안 올림 — 취약점 설명 포함).

---

## 2026-10-20 (2) — GitHub → 디스코드 커밋 알림

### 작업 내용
- 커밋을 디스코드에서 보려고 `suvisdev.cloud` 저장소에 디스코드 웹훅을 연결(사용자가 디스코드 `#git-수정` 채널 웹훅 생성 → GitHub 등록).

### 수정/구현
- GitHub 저장소 웹훅 1개(id 700638859): 이벤트 `push`만, `application/json`, Payload URL은 디스코드 웹훅 주소 **끝에 `/github`**.
  `suvisdev`는 개인 계정이라 조직 단위 웹훅이 없고 저장소마다 따로 등록해야 한다. 웹훅 URL은 비밀이라 저장소·문서에 적지 않는다.

### 오류·막힌 점
- 없음. 등록 ping 응답 204 확인, 이 커밋의 push로 실제 알림 확인.

### 산출물
- 이 항목 자체가 웹훅 테스트 커밋(브랜치 `docs/1020-discord-webhook`).
- 같은 날 결정: PR 머지는 Claude가 CI 통과 확인 후 직접 한다(선행 작업이 필요한 PR은 보류하고 알림) — 루트 `CLAUDE.md` "브랜치 전략"에 규칙 추가. GitHub auto-merge는 쓰지 않음.
## 2026-10-20 — 덜미(deolmi) 매크로 탐지 앱 신설

### 작업 내용
- 바탕화면 `매크로/`의 사업 문서와 `botguard` 프로토타입(SQLite 단일 서버, 커밋 5개)을 바탕으로, 사용자가 만들어 둔
  `suvisdev/apps/deolmi` 뼈대(sample 복사본)에 헥사고날 스포크로 옮김. 이름은 덜미(deolmi).

### 수정/구현
- 도메인(`domain/services/`): 규칙 채점·판정 구간(`scoring_policy`), 허용 도메인 검증(`origin_policy`), 키 생성·비밀 키 해시 대조(`site_keys`).
- 앱: `ScoreInteractor`(채점·검증, 규칙만으로 차단 수준이면 모델 생략, 모델 추론은 `asyncio.to_thread`),
  `SiteAdminInteractor`(키 발급·목록·통계). 포트 5개(사이트·이벤트 저장소, 이상 탐지 모델, 점수 토큰, 속도).
- 어댑터: PG 저장소 2개(`repositories/`), IsolationForest(모델 파일 없으면 가짜 표본 부트스트랩), HS256 토큰(jti 재사용 차단),
  10초 슬라이딩 창 속도, `/api/deolmi/score`만 모든 출처에 여는 CORS 미들웨어, SDK(`sdk/deolmi.js`) 서빙.
- botguard 대비 바꾼 것: 비밀 키 **해시 저장**, **틀린 비밀 키로는 토큰을 소모하지 않음**, 관리 API는 `ADMIN_TOKEN` 대신 `require_admin`,
  서명 키는 `DEOLMI_TOKEN_SECRET`(기본값 없음, 미설정 503), 신호를 `SignalsSchema`로 고정(모르는 키 버림·범위 검증),
  IP는 mova·ontology와 같은 `CF-Connecting-IP` 규칙, 키 발급 CLI는 관리 API로 대체.
- 연결: `main.py`(라우터·미들웨어), `alembic/env.py`·마이그레이션 `20261020_0001`(`deolmi_sites`·`deolmi_events`),
  `.importlinter`(스포크 등록 + 도메인 순수성 계약), `pytest.ini`, `.env.example`, `suvisdev/CLAUDE.md` 앱 표.
- 문서: `apps/deolmi/_docs/CLAUDE.md`(개발), `INTEGRATION.md`(고객용 연동), `ROADMAP.md`(지금 할 일·단계별 계획·결정 필요 항목 — 사용자 요청으로 마감 때 추가).

### 오류·막힌 점
- 전역 CORS가 suvisdev 프론트만 허용해 고객 사이트의 `/score` preflight가 400이 되는 구조 → 경로 한정 미들웨어를 가장 바깥에 둬 해결(테스트로 다른 경로는 그대로 400 확인).
- mypy: pydantic `Field(0, ...)` 위치 인자 기본값을 인식 못 함 → `default=0`으로. verdict는 도메인 `Verdict` Literal로 통일.

### 데이터
- 운영 DB 변경 없음. 검증은 임시 `pgvector/pgvector:pg16` 컨테이너(실제 `.env`는 빈 파일로 가림)에서만.

### 산출물
- 검증: deolmi 테스트 45개 통과, ruff·import-linter(8계약)·mypy(1084파일 0건) 통과, 임시 DB에서 `alembic upgrade head`/downgrade/재적용,
  실제 `main.app`으로 preflight·score·verify·재사용 400·남의 도메인 403·admin 401 확인, ORM↔스키마 차이 0.
- 브랜치 `feat/deolmi-app`로 PR(공개 저장소 — 지금 공개로 올리기로 결정, ROADMAP "결정"). 운영 반영 전 사용자 작업: `.env`에 `DEOLMI_TOKEN_SECRET`, 배포 후 `alembic upgrade head`.

---

## 2026-10-16 — 홈 ARDA 타일·채팅 자료에 인기상 반영

### 작업 내용
- 원티드 AI Championship 2026 인기상 확정(참가작 공개 투표 최종 1위, 10-16 사용자 알림)을 메인에 반영.

### 수정/구현
- `suvis/lib/apps-catalog.ts` ARDA 타일 note에 셋째 줄 `인기상 수상` 추가(기존 `원티드 해커톤 출품작 / 본선 TOP 20` 유지).
- `suvisdev/datasets/portfolio_corpus/profile.md`(홈 AI 채팅 근거): "10월 5일 기준 1위" → "공개 투표 최종 1위로 인기상(10-16 확정)",
  "인기상 같은 수상 결과는 이 자료에 없습니다" → "본선 최종 순위는 이 자료에 없습니다".
- `/resume`는 PDF 이력서와 같게 두는 규칙이라 이번엔 손대지 않음(PDF 이력서에 인기상 반영 후 같이).

### 오류·막힌 점
- 없음. profile.md는 .md라 CI·배포가 돌지 않으므로 운영 반영은 재색인(`scripts/ingest_portfolio_docs.py`)이 따로 필요.

### 데이터
- 홈 채팅 색인 대상 profile.md 1건 문구 변경.

### 산출물
- 브랜치 `feat/home-arda-popular-award`.

---

## 2026-10-14 (2) — 길들 구글 로그인 머지(콘솔 등록은 아직)

### 작업 내용
- 10-02에 보관해 둔 `feat/gildle-google-login`(d6f7505)을 사용자 지시로 PR·머지. 10-13에 최신 main(f754341, 84커밋)을 브랜치에
  병합 — 충돌 없음.
- 운영 auth의 `GOOGLE_CLIENT_ID`가 앱 `google_config.dart`의 serverClientId와 같은 값임을 확인(auth 파드는 `suvisdev-env` Secret
  `envFrom`) → 서버 환경변수 변경 불필요.
- 서명 SHA-1 확인: 10-02 APK·10-06 AAB 모두 업로드 키 `48:FF:D5:6E:3E:07:60:2B:6A:64:F9:D6:BD:B1:17:CB:B5:72:11:E5`.

### 수정/구현
- 코드 변경은 10-02 커밋 그대로(auth `POST /auth/google/mobile`, 앱 "Google로 계속하기"). 이번엔 main 병합과 문서만.

### 오류·막힌 점
- Windows에서 릴리스 APK 빌드 실패: "Building with plugins requires symlink support" — 개발자 모드 꺼짐. 시스템 설정은 바꾸지 않고
  WSL 빌드 환경(`~/.cache/gildle-build`)으로 빌드. `key.properties`의 storeFile이 Windows 경로라 작업 폴더 사본만 `/mnt/c/...`로 바꿈(gitignore 파일).
- **콘솔 등록 미완**: GCP 226054818742에 Android OAuth 클라이언트 2개(업로드 키 SHA-1, Play 앱 서명 키 SHA-1)를 Chrome으로 등록하려 했으나
  확장 미연결로 못 함. 등록 전까지 앱의 구글 버튼은 로그인 창이 뜨지 않는다.

### 데이터
- 없음.

### 산출물
- 검사(10-13, 병합 후): auth 테스트 72 통과·ruff·mypy(auth)·lint-imports 7 kept, gildle analyze 무이슈·test 18 통과.
- 테스트 APK 바탕화면 `길들\gildle-release-20261013-google.apk`(1.0.5+6, 업로드 키 서명, google_sign_in·androidx.credentials 포함 확인).

---

## 2026-10-14 — /resume 를 PDF 이력서 v18 에 맞춤, 홈 ARDA 타일 "본선 TOP 20"

### 작업 내용
- 사용자 요청: 이력서에 수상/경험으로 해커톤 TOP 20 추가, 홈 ARDA 아이콘 아래 "TOP 20", /resume 전체를 읽고 수정, 배포까지.
- 기준은 바탕화면 PDF 이력서 v18(2026-10-13, AI 엔지니어판) — 수치마다 코드·결과 파일로 확인해 둔 판이라 웹도 같은 문구로 맞췄다.
  웹 쪽에 남아 있던 확인 안 된 값(개발 기간 12주, 백엔드 테스트 1,000+), 틀린 교육 이력(하이미디어 생성형 AI 과정, 경상대 2015 자퇴)을 걷어냈다.

### 수정/구현
- `suvis/lib/apps-catalog.ts`: ARDA note 둘째 줄 "참가 공개 투표 1위" → "본선 TOP 20"(투표 1위는 /resume 경험 섹션에 남김).
- `suvis/app/resume/_components/resume-content.tsx`
  - 직함 Full-Stack Developer → AI Engineer, 한 줄 소개는 v18 머리말.
  - About: 강점 4줄(LLM 에이전트, 모델 학습과 평가, 서빙과 운영, 팀 프로젝트 리딩) + 숫자 카드(TOP 20, 83% → 94%, 약 31초).
  - **Experience 섹션 신설**: 원티드 AI Championship 2026 본선 진출(참가 1,300여 팀 중 TOP 20), 참가작 공개 투표 1위(2026.10.05 기준).
    인기상·본선 최종 결과는 발표 전이라 "수상"으로 쓰지 않음.
  - Projects: Arda 카드 추가(팀 프로젝트가 없었다), 개인 카드 셋(Mova, Gildle, suvisdev.cloud)은 v18 처럼 suvisdev.cloud 하나로 묶고
    성과·주요 구현·기술·링크(서비스, GitHub, 기술 문서) 칸. 카드 전체가 `<a>` 이던 것을 `<article>` 로 바꿈 — 링크 여러 개를 넣으려면 a 중첩이 안 되기 때문.
  - Tech Stack: v18 Skill Set 8개 분야 + 분야별 활용 경험 한 줄.
  - Education: AX Academy(2026.10.27 수료 예정, DO180 실습), 모션랩학원, 경상대 2009.03 ~ 2014.05 중퇴.
  - 이력서 문체 규칙대로 화면 글에서 가운뎃점·줄표 0개, 끝줄에 한두 글자만 남지 않게 마지막 어절을 줄바꿈 없는 공백으로 묶는 `glue()`.
  - Contact 의 전화 카드는 tel:010-0000-0000(가짜 번호로 걸림) 링크를 빼고 가린 번호만 표시.
- `suvisdev/datasets/portfolio_corpus/profile.md`(홈 AI 채팅 근거): 같은 사실로 갱신 — "수상 정보 없음" 이던 것을 수상·대외 활동 절로, 교육·학력 정정.

### 오류·막힌 점
- **휴대폰 폭에서 /resume 가 깨져 있었다(운영도 동일, 375px 화면에 문서 폭 575px)**: 바깥 컨테이너가 항상 `flex`(가로)라
  모바일 머리글(`w-full`)과 본문(`flex-1`)이 옆으로 붙고 본문이 글자 한두 개 폭으로 눌림. `flex-col md:flex-row` 로 고쳐 375px 에서 문서 폭 375.
- 홈 채팅 재색인은 못 함: 이 노트북의 k3s API 가 `ServiceUnavailable`. `profile.md` 는 .md 라 backend-ci 대상이 아니어서 머지만으로는
  색인이 안 바뀐다. 청크는 5 → 6개로 늘기만 해서 리셋 없이 프로필만 다시 넣어도 옛 조각이 남지 않는다.

### 산출물
- 로컬(next dev :3100) 1280px·375px 확인, 홈 ARDA 타일 "본선 TOP 20" 확인. `pnpm type-check`·`pnpm lint` 통과.

## 2026-10-07 (6) — 배포·운영 확인, lora 옵션 실측

### 작업 내용
- #198·#199 머지 → 운영 DB `alembic upgrade head`(20260930_0001 → 20261007_0001, 집컴 파드에 마이그레이션 파일 kubectl cp 후 실행)
  → #200 병합 충돌(문서 2개, 양쪽 유지) 정리 후 머지·배포.
- 운영 확인: 버그 질문 5개 재실측 — 상영작 안내 2건, 공포 제외(G20·결전의 날·나이브스 아웃), 유사작(그래비티·마션·인셉션),
  평가 답변 별점 언급 없음(기생충·인셉션). 로그 "근거 없는 제목 버림" 3건. 랭킹: 같은 방문자 2회→1건, 봇 미저장, 조회 반영,
  사이트 프록시 경로(/api/backend/mova/rankings/views) 204 — 시험 기록 2건은 삭제(테이블 0건).
- lora 지연 선택지 중 사용자 선택 "llama.cpp 설정부터 측정": 집컴 lora-server를 잠시 내리고(그동안 Gemini 폴백) 같은 GGUF로
  옵션별 llama-server를 띄워 1,040토큰 프롬프트 3회 평균 — 현재(-fa auto) 2.67초 389 tok/s·생성 73 tok/s, -fa on 동일,
  -fa off 3.23초·59 tok/s, -ub 1024 2.60초(3%), -ub 256 동일. KV q8_0은 head 80이 블록 32로 안 나뉘어 불가. **현재 설정이 최선**.
  운영 로그 최근 요청 lora 총 3.8~5.3초(프롬프트 1.9~3.3초 + 생성 약 2초) — 아침 22.8초는 콜드 로딩이 겹친 값.

### 오류·막힌 점
- 첫 측정은 마지막 설정(q8_0) 실패 트레이스만 보이게 출력을 잘라 결과 유실 → 결과 줄만 모아 재측정. 측정 스크립트는 trap으로
  종료 시 lora-server 재시작(두 번 모두 active·/health 정상 확인).

### 산출물
- 지킬: 10-07 포스트 오후 절, issues B-013(4~5초·옵션 이득 없음)·B-014 종결·I-008, mova 페이지 랭킹 설명.

## 2026-10-07 (5) — mova 랭킹(영화 상세 열람 수)

### 작업 내용
- 사용자: 랭킹 "AI 검색 TOP" → "mova 랭킹", 많이 클릭한 영화 순위. 선택(AskUserQuestion): **비로그인 열람까지 전부, 최근 7일**.
- 기존 신호는 로그인 사용자의 채팅 카드 클릭+예매 의지+평가 후 긍정(user_actions, 클릭 30건·2명뿐). 랭킹은 6시간 스냅샷인데
  스케줄러가 노트북에서만 돌아(집컴 ENABLE_MOVA_STARTUP=false) 노트북이 밖이면 갱신이 멈추는 구조.

### 수정/구현
- `movie_views`(신규, 마이그레이션 `20261007_0001`): (movie_id, viewer_key, view_date) UNIQUE — 사람·영화·하루 1회.
  viewer_key 로그인 "u<id>"(토큰 기준), 비로그인 "v<방문자 UUID>"(쿠키 suvis_vid, 방문자 통계와 같은 값).
- `POST /mova/rankings/views`(무인증 근거 주석): optional_user, 봇 UA 제외, UUID 형식 검증, 없는 영화 FK 위반은 무시.
- `RankingsInteractor.get_hot`: source=chat_trend는 최근 7일 열람 수를 **조회 때 바로 집계**(스냅샷 아님). `aggregate_chat_trend`
  (스케줄러·새로고침 스냅샷)도 같은 기준으로.
- 봇 판정 `is_bot_user_agent`를 analytics → `shared/user_agent.py`로 이동(스포크 간 import 금지라 두 앱 공용).
- 프론트: 영화 상세(mova-title-view) 열람 시 `recordMovieView`, 탭 "mova 랭킹", 새로고침 버튼 삭제(실시간이라 불필요).

### 오류·막힌 점
- 리포지토리 SQL은 임시 Postgres(pgvector:pg16)에 운영 movies 스키마(pg_dump -s)와 마이그레이션 파일 SQL을 그대로 적용해 실행 —
  방문자 3+로그인 1=4(같은 방문자 반복 1회), 봇·없는 영화 제외, 8일 전 기록은 창 밖 확인.
- ruff format이 무관한 _docs 마크다운 2개를 고쳐 되돌림.

### 데이터
- 운영 DB에 `movie_views` 테이블 추가(배포 **전에** `alembic upgrade head` — 코드가 먼저 뜨면 랭킹 조회가 깨진다). 처음엔 비어 있어
  mova 랭킹이 비어 보이다가 열람이 쌓이며 채워진다(기존 클릭 30건은 옮기지 않음).

### 산출물
- `apps/mova/tests/test_movie_view_ranking.py` 8개, 백엔드 1,085 passed(main 기준), import-linter 7 kept, 프론트 tsc·eslint, 랭킹 화면 캡처.
## 2026-10-07 (4) — 홈 ARDA 타일 문구

### 작업 내용
- 사용자 요청: ARDA 타일 "인기 투표 1등" → "참가 공개 투표 1위"(수치는 사용자 제공, 직접 확인 안 함).

### 수정/구현
- `suvis/lib/apps-catalog.ts` note — "참가" 뒤만 일반 공백(좁은 휴대폰에서 거기서 줄바꿈), 나머지는 줄바꿈 금지 공백.

### 산출물
- 로컬 홈 캡처 1280·500px 확인(500px도 한 줄).

## 2026-10-07 (3) — mova 채팅 버그 5건 · 중복 저장 추적

### 작업 내용
- 10-07 (2) 칩 실측에서 드러난 버그를 운영에 다시 보내 trace 로그로 원인 확인(배포로 파드가 바뀌어 첫 실측 로그는 소실).
  3건이 같은 유형: 2.4B 이해 모델이 **발화에 없는 제목을 지어내고**, 카탈로그 정확 일치 검증만 있어 통과
  ("지금 극장에서 볼 만한 영화"→어벤져스: 엔드게임 → '극장' 예매 가드와 겹쳐 엔드게임 상영관 되묻기, "공포는 싫고…"→인셉션,
  "인터스텔라 같은…"→아르테미스). "이번 주 박스오피스 순위"는 예매 어휘에 없어 잡담→인사말. 박스오피스 카드 경로는 에이전트
  모드(MOVA_CHAT_AGENT=1)에만 있었다. "OO 같은 영화" 유사작 경로도 에이전트 모드에만 연결.
- "별점 0(리뷰 3건)": 인셉션·기생충·라라랜드 모두 **mova 리뷰 0건** — 모델이 별점을 지어내고 TMDB 리뷰 수를 건수로 붙였다
  (라라랜드 "별점 2.5"도 날조). 프롬프트 규칙이 "별점 4.5(리뷰 3건)처럼 언급"이라 리뷰 없을 때도 쓰게 유도.
- 중복 저장: DB로 본인 계정 3쌍(09-28 여행 39·40, 10-02 송강호 74·75, 10-07 마블 77·78) 확인, 매번 첫 대화엔 첫 교환만 있고
  사용자는 둘째 대화에서 이어감. 스크린샷 사이드바에 "마블…"이 하나뿐 = 77 저장 직후·78 생성 전 화면이 **빈 새 대화 + 같은 질문 로딩**.
  두 번째 요청은 user 1이지만 conversation_id 없음. 운영 빌드(next build/start) + 가짜 백엔드(실제 응답 녹화 재생, 22초 지연) +
  윈도우 크롬 CDP로 랜딩 칩·메인 칩 재현 → 1회. `?q=` 제거(router.replace) 때 입력창 DOM이 같은 요소로 남아 재마운트 가설 기각.
  남은 후보: 로그인 표시 플립으로 셸이 익명 분기로 재마운트. 원인 미확정 → 진단 기록 추가.

### 수정/구현
- `chat_orchestrator.py` `_title_grounded`: 제목(또는 2글자 이상 낱말)이 발화·직전 6턴에 있어야 사용, 3글자 이상은 한 글자 오타 허용.
- `market_chat_interactor.py`: 예매 어휘에 `박스\s*오피스`, `_dispatch_slots`에서 `personal_recommend_cue`=similar → 유사작 경로,
  `_reply_recommend`에 제외 장르(검색어·키워드·후보 필터). 수신 로그에 user·conv·src.
- `market_chat_booking_interactor.py` `_DISCOVERY_NO_TITLE`(박스오피스·볼 만한) — 제목 없음 확정 뒤(assist_slots)에만. 레거시
  assist는 제목 해석 전에 탐색 패턴을 봐서 "인턴 극장에서 볼 만해?"가 제목을 잃지 않게 분리.
- `domain/value_objects/genre_exclusion.py`(신규): 장르+조사+싫/말고/빼고/제외/별로/아니고 → DB 장르 라벨.
- `market_chat_evaluation_interactor.py`: 리뷰 없으면 "[mova 리뷰] 없음 — 별점을 언급하지 말 것", 프롬프트 3) 수정,
  `strip_unbacked_rating` 코드 가드(운영 문장 3개로 확인).
- 진단: `MovaChatRequest.send_source`(≤60자, 로그 전용), 프론트가 "submit|chip|autosend|choice + db/anon + 마운트 id",
  401 재시도는 `retry401|` 접두.

### 오류·막힌 점
- 운영 빌드는 정적 페이지가 빌드 시 백엔드를 불러 가짜 백엔드로는 실패 → 빌드는 운영 API, 실행만 가짜 백엔드.

### 데이터
- 운영 API 확인 질의 6건(익명) 추가 저장.

### 산출물
- `apps/mova/tests/test_chat_bugs_1007.py` 14개(운영 발화 그대로) — 백엔드 1,091 passed. 프론트 tsc·eslint.

## 2026-10-07 (2) — mova 채팅 첫 화면 스크롤·느림·추천 칩

### 작업 내용
- 사용자: "처음 채팅 쳤을 때 스크롤 없게", "mova 채팅 엑사온이야? 왜 이렇게 느려", "추천 단어 업데이트",
  이어서 "임베딩은 데스크톱으로 고정, 속도 차이는?".
- 느림 원인(집컴 파드 로그 + 노트북 올라마 로그 대조, 같은 질문 22.8초 → 다음 4.1초):
  ① 노트북 올라마가 비어 있었음 — 2.4B 로드 4.8초(재부팅 뒤 첫 호출), bge-m3 로드 2.2초(임베딩 요청이 keep_alive를
  안 보내 올라마 기본 5분 뒤 내려감) ② lora-server(집컴 GTX 1650) 약 14초 — 직접 측정: 1,430토큰 프롬프트 처리 4.1초 +
  200토큰 생성 2.8초(72 tok/s), 같은 프롬프트 재요청은 캐시로 2.8초. 처음 보는 질문은 매번 프롬프트 처리 비용을 낸다.
- 임베딩 속도 비교(집컴에서): 질문 한 줄 집컴 CPU 직접 67~99ms vs 노트북 GPU 경유(Tailscale, 집 밖) 245~362ms,
  긴 영화 설명은 514ms vs 234ms. 채팅은 짧은 질문이라 집컴 고정. 집컴 첫 호출 3.6초는 몇 시간 미사용 뒤뿐(4·8분 쉰 뒤 0.1초).
- 같은 질문이 두 번 저장(대화 77·78, 두 번째는 conversation_id 없이 새 대화) — 14일간 16건(본인 계정 2건, 둘 다 칩 문구).
  로컬 dev + 가짜 백엔드 + 윈도우 크롬 CDP(Node 내장 WebSocket)로 랜딩·메인·칩 × 응답 3초·22초 재현 → 전부 1회. **원인 미확정.**
  lora 호출은 `asyncio.to_thread`라 이벤트 루프 블로킹 가설은 기각.
- 추천 칩 후보 27개를 운영 API로 실측. 드러난 채팅 버그(미수정): "지금 극장에서 볼 만한 영화" → 엔드게임 상영관 되묻기,
  "이번 주 박스오피스 순위" → 인사말, "기생충 평점 어때?" → "별점 0(리뷰 0건)", "인셉션 줄거리" → "별점 0(리뷰 3건)",
  "공포는 싫고 긴장감 있는 영화" → 컨저링 3, "OO 같은 영화" → 그 작품 자신 포함.

### 수정/구현
- `suvis/app/mova/main/page.tsx` + `mova.css`: `.mova-app:has(.mova-chat-fill){height:100dvh}`, 페이지는 `flex-1 min-h-0` —
  헤더·채팅·푸터가 화면에 딱 맞음(전: 900px 화면에 문서 979px). 푸터는 TMDB 고지라 유지.
- `suvis/lib/mova-chat-suggestions.ts`: 실측에서 잘 답한 16개로 교체(신규: 봉준호·마동석·디즈니·잔잔한 영화·라라랜드 줄거리).
- `ontology/adapter/outbound/llm/ollama_embedding_adapter.py`: `keep_alive`(OLLAMA_KEEP_ALIVE) 전송 + `OLLAMA_EMBED_URL`
  (없으면 OLLAMA_BASE_URL). `.env`: 집컴 `http://host.docker.internal:11434`, 노트북 `:21435`. `.env.example` 문서화.
- `k8s/failover/desktop-link.service`: `-L 0.0.0.0:21435`(파드가 집컴 올라마에 닿게) — 노트북 유닛 반영·재시작 완료.
- `k8s/failover/README.md` ".env 차이" 목록에 임베딩 줄 추가.

### 오류·막힌 점
- WSL 플레이라이트 크로미움은 `libasound.so.2` 없음(sudo 필요) → 윈도우 크롬 `--remote-debugging-port` + 윈도우 `node.exe`로 CDP 직접 조작.
  WSL→윈도우 디버깅 포트는 안 닿아 스크립트를 윈도우 쪽에서 실행.
- `pkill -f mock_backend.py`가 자기 셸까지 종료(메모리에 적힌 함정 그대로) → 포트로 pid 찾아 kill.
- `apps/ontology/test/agent/test_agent_loop.py` 수집 오류(`No module named 'ontology'`)는 변경 전에도 동일 — 기존 문제.

### 데이터
- 운영 API 실측 채팅 27건(익명, user_id 없음)이 chat 테이블에 남음.

### 산출물
- 테스트: ontology·viewer 162 passed(agent 제외), 신규 `test_ollama_embedding_adapter.py` 3개. 프론트 tsc·eslint 통과.
- 화면: 로컬 1280·500px — 전송 전·로딩·답변 후 문서 높이 = 뷰포트(900), 30턴 대화는 목록만 내부 스크롤(652/4526).

## 2026-10-07

### 작업 내용
- 사용자 요청: 노트북/집컴 중 어디서 서빙 중인지 매번 묻지 않고 어드민에서 보게 → 어드민 홈에 "서빙 서버" 배지.
  이어서 "도메인 챗봇(홈 AI 채팅)·mova 챗봇을 따로" → 챗봇별로 지금 답하는 LLM 위치 카드.
- 사용자 문의 "Tailscale 연결했는데 접속 못 한다 / 밖에서 GPU가 안 돈다" 점검. 결론: **밖에서도 GPU는 돈다** — 집컴 운영
  파드에서 `:11435`·`:11436`에 `exaone3.5:2.4b` 1토큰 생성 → 둘 다 200, 직후 노트북 `ollama ps`에 2.4B가 `size_vram` 전량(GPU).
  밖에서 안 되는 건 **노트북의 앱 서빙**뿐 — `desktop-link`가 내부 IP(172.30.1.21) 고정이라 재시도 67회째 시간 초과 →
  serve-agent가 노트북 터널 0, 집컴이 서빙(설계대로, k8s/failover/README.md). Tailscale 자체는 direct 12ms.
  desktop-link를 Tailscale로 돌리면 밖에서도 노트북이 서빙하지만 DB 쿼리마다 인터넷 왕복 → 유지 권고, 사용자 결정 대기.
- 사용자 질문 "어드민 앱 관리·에이전트는 무슨 기능?" — 앱 관리는 프론트 하드코딩 목록(`lib/admin-apps-api.ts`, 백엔드 호출 없음),
  에이전트는 `admin_agents_router.py` mock(ON/OFF는 메모리 값만, invoke·로그 가짜). 홈의 크롤링·사용자·최근 활동 수치도 mock.

### 수정/구현
- `k8s/backend.yaml`: downward API `NODE_NAME`(spec.nodeName). 노드 이름 실측: 노트북 `teagy`, 집컴 `desktop-t89e5id`.
- `suvisdev/apps/viewer/adapter/inbound/api/v1/admin_server_router.py`(신규, `require_admin`): `GET /viewer/admin/server` →
  `{node, machine, chatbots[]}`. 챗봇 경로는 2초 프로브로 판정 — `PORTFOLIO_LLM_OLLAMA_URL`(두 기기 모두 "노트북 GPU 전용" 입구)
  `/api/version`, `LORA_SERVER_URL/health`. 판정 규칙은 `portfolio_chat_provider`·`market_chat_provider`의 스위치와 동일하게
  (PORTFOLIO_LLM_BACKEND·MOVA_CHAT_AGENT·MOVA_ORCHESTRATOR_ENABLED/MODEL·RECOMMENDATION_BACKEND).
- `suvis/lib/admin-dashboard-api.ts` `getServingServer()`, `suvis/app/admin/page.tsx` 헤더 배지 + "챗봇 LLM 경로" 카드
  (대시보드 로드와 분리 — 실패해도 나머지 표시).

### 오류·막힌 점
- 처음 쓴 에이전트 플래그 판정이 "0/false/no가 아니면 켜짐"이라 빈 값도 켜짐으로 읽혔다 → 프로바이더와 같은
  `in ("1","true","yes")`로 맞춤. 이해 모델 기본값도 코드 실제값(`exaone3.5:7.8b`)으로 정정.
- 노트북 셸에 `pnpm`이 없고 `corepack pnpm`은 Node 22에서 `ERR_VM_DYNAMIC_IMPORT_CALLBACK_MISSING` → `node_modules/.bin/tsc`·`eslint` 직접 실행.

### 데이터
- 없음.

### 산출물
- 테스트 `apps/viewer/tests/test_admin_server_router.py` 9개 통과(운영 이미지 docker run), ruff 통과, 프론트 tsc·eslint 통과.
- 집컴 운영 파드에서 판정 함수 실측: 도메인 챗봇 노트북 GPU 7.8B / mova 이해 노트북 GPU 2.4B / mova 추천 집컴 GPU lora-server.
- 화면: 임시 미리보기 라우트(가짜 응답) 1280·500px 캡처 확인 후 삭제.

## 2026-10-05

### 작업 내용
- 집컴(운영) mova 채팅이 느린 원인 확인: 집컴 GPU(GTX 1650 SUPER 4GB)는 lora-server가 쓰고 올라마는 CPU 전용
  (`ollama ps` 100% CPU, `exaone3.5:2.4b` 4.2 tok/s). 노트북(RTX 4060 8GB)이 켜져 있을 때만 올라마 호출을 노트북 GPU로
  보내고 꺼지면 집컴 CPU로 돌아가는 중계기를 붙임. DB·API·터널은 집컴 한 곳 그대로(이중화 검토 후 DB 분기 위험으로 기각).

### 수정/구현
- 집컴: HAProxy 컨테이너 `ollama-proxy`(`--network host`, `:11435`) — laptop `127.0.0.1:21434` 우선, desktop `127.0.0.1:11434` backup.
  1초 점검, `observe layer4 error-limit 1 on-error mark-down`, `retry-on conn-failure empty-response`, `on-marked-down shutdown-sessions`.
- 노트북: 유저 서비스 `ollama-tunnel`(`ssh -N -R 127.0.0.1:21434:127.0.0.1:11434`, `Restart=always`, 시작 전 집컴 옛 세션 포트 정리).
  운영이 7일간 불러온 모델 4종 + 코드 기본값 2종을 같은 ID로 맞춤(공개 4종 pull, `mova-agent-v9`·`mova-understand-v7`은 집컴 blob을
  sha256 검증 후 `ollama create`). 윈도우 로그온 작업 `WSL 유지 (올라마 터널)`(관리자 불필요) 등록.
- `k8s/backend.yaml` `OLLAMA_BASE_URL` `:11434`→`:11435`, `k8s/ollama-proxy/`(설정 3개 + README), `k8s/README.md` 주의 항목.

### 오류·막힌 점
- 1차 설정(3초 점검)은 터널을 끊은 직후 503 1건 — backup은 활성 서버가 남아 있는 동안 재시도 대상이 아님.
  연결 오류 즉시 제외 + L7 재시도로 바꾼 뒤 끊는 순간 실패 0건.
- 노트북이 응답 없이 멈추는 경우(`kill -STOP`으로 흉내)는 처리 중이던 1건이 실패(약 5초) — 집컴 sshd에 ClientAlive가 없어
  옛 세션이 포트를 쥔 채 남기 때문. 점검 타임아웃 2초 + 제외 시 연결 끊기로 이후 요청은 집컴. 1건 손실은 수용.
- 집컴 사용자는 올라마 저장소를 못 읽음(권한) — 이미 있는 pgvector 이미지로 읽기 전용 마운트해 blob을 꺼냄.

### 데이터
- 실측(집컴에서 같은 요청): `exaone3.5:2.4b` 생성 5.40초·4.2 tok/s → 0.31초·120.5 tok/s, `bge-m3` 임베딩 0.605초 → 0.227초.

### 산출물
- 브랜치 `feat/ollama-laptop-gpu-proxy`. 머지되면 CD가 집컴 backend를 `:11435`로 재배포.

### 작업 내용 (2) — #166 머지·배포, 직후 DB 크래시 2분 23초
- PR #166 머지(7365f40) → backend-ci 통과 → 집컴 CD(`deploy.sh --external-db --build`): 이미지 빌드 약 14분 30초 + import + 롤아웃,
  워크플로 성공(19:17). 새 backend 파드 `OLLAMA_BASE_URL=:11435` 확인.
- **19:19:07 Postgres 서버 프로세스가 죽어 전체 재초기화 → 19:21:30 복구 완료**(약 2분 23초 동안 API가 "database system is in recovery mode" 502/타임아웃).
  집컴 WSL 메모리 8.9GB 중 여유 84MB·스왑 3.5/4GB·load 28 — 빌드·import·새·옛 파드 동시 기동 + 집컴 CPU 올라마 상주 모델 2개.
  데이터 손실 없음(복구 후 movies 3921·users 11 동일, redo 0.36초). SSH도 배너 교환에서 시간 초과.
- 조치: 집컴 CPU 올라마 상주 모델 2개 내림(노트북이 받으니 예비일 뿐 — 노트북이 빠질 때만 다시 올라옴) → 사용 3.2→2.2GB, 스왑 3.5→0.9GB.
- 확인: 운영 파드 안에서 앱의 `OllamaClient`로 호출 → 중계기 노트북 처리 16→18건, 1.09초. 공개 API 200.

### 오류·막힌 점 (2)
- 근본 원인은 집컴 메모리(8.9GB)에서 CD가 이미지를 직접 빌드하는 것. 이번 변경과 무관하게 다음 배포에서도 재발할 수 있음 — 미결.
  후보: ① 빌드를 GitHub 러너로 옮겨 레지스트리에서 받기 ② 집컴 `.wslconfig` 메모리 상향 ③ 배포 중 올라마·lora 일시 정지.

### 작업 내용 (3) — 운영 파이프라인 시험 · 집컴 예열기
- #167(문서) 머지 — `!**/*.md` 필터로 CI·배포가 돌지 않음 확인.
- 운영 파드에서 앱 `OllamaClient`로 3단계 시험(공개 API는 내내 200): 평상시 노트북 판단 1.18초·임베딩 0.31초 →
  노트북 끊음 첫 호출 **판단 88.18초·임베딩 45.94초**(집컴 모델을 내려 둔 탓의 콜드 로드, 앱 타임아웃 20초 초과) · 두 번째 10.23초 →
  복귀 1.01초·0.21초.
- 예열기 `ollama-warm`(집컴 유저 서비스): 중계기 상태가 노트북 DOWN이 되면 집컴 모델을 바로 올리고, 노트북 UP 120초 뒤 내림.
  재시험: 끊고 판단 22초·임베딩 51초 만에 예열 완료, 이후 운영 호출 판단 17.4초(집컴 CPU 평소 속도)·임베딩 0.42초,
  복귀 120초 뒤 두 모델 내림·집컴 사용 메모리 2.2GB.

### 작업 내용 (4) — 노트북 끄기 실측 · 공개 API 채팅 · 임베딩 상주
- #168 머지·배포(빌드 캐시로 5분): 배포 중 최저 여유 메모리 3.5GB(1차 84MB)·DB 재시작 없음. 직후 새 backend 기동으로 1~2분 부하 14.
- 노트북 WSL 실제 종료(`wsl --shutdown`) 3분 → 로그온 작업으로 재시작: 5초 간격 요청 56회 실패 0, 복귀 8초 만에 터널 재연결.
- 공개 API로 도메인 챗봇·mova 실제 채팅: 노트북 끈 직후 **도메인 챗봇 504(31초)·mova 69초에 추천 0편** — 두 기능 모두
  RAG 임베딩을 쓰는데 집컴 bge-m3 콜드 로딩(50~70초)을 그대로 기다림. 예열기에서 bge-m3만 상주로 바꿈(집컴 여유 6.7→5.1GB).
  재시험 끈 직후 도메인 챗봇 200·8.35초, mova 200·27.78초·추천 3편. 노트북 켬 상태는 8.21초·8.17초.

### 작업 내용 (5) — 노트북 우선 서빙 · 꺼지면 집컴 (DB는 집컴 한 곳)
- 사용자 결정: 집컴이 느리고 집컴 재빌드가 오래 걸려 노트북으로 운영하되, 노트북이 꺼지면 집컴이 받게. 노트북 운영 구성은
  10-02에 지웠으므로 k3s 재설치(사용자 sudo 1회)부터. DB 이중화(복제·승격·되돌리기) 대신 **DB·Redis를 집컴 한 곳**에 두고
  노트북 앱이 `desktop-link`(ssh -L 5432·6379·8200·21435)로 쓰게 해 앱 계층만 전환 — 데이터가 갈라질 수 없다.
- 판단기: 노트북 `serve-agent`(앱→DB 요청이 건강하면 노트북 터널 1, 집컴에 심장박동) · 집컴 `standby-agent`(심장박동 15초 끊기면
  집컴 터널 1, 노트북 30초 서빙이면 0). 노트북 배포 중엔 `deploy.sh --external-db`가 터널을 1로 올리므로 검증 끝까지 0으로 붙잡음.
- 집컴 `.env` `ENABLE_MOVA_STARTUP=false`(스케줄러는 노트북만) · 배포 러너 노트북으로(집컴 러너 등록 해제) ·
  `k8s/sync-standby.sh`(집컴 로컬 레지스트리로 바뀐 레이어만 push → import → apply → 재시작, 집컴은 빌드 안 함).
- 감정분석 근본 원인: k3s 파드엔 GPU가 없어 Echo가 EXAONE-2.4B를 CPU fp32로 올림 — 집컴에선 기동 직후 메모리 고갈로 DB 크래시 2회,
  노트북에선 어댑터가 있어 실제로 CPU 8코어·5.6GB로 돎. `_gpu_available()` 없으면 배치·단건 모두 로드 안 함(테스트 2 추가, 6 통과).

### 데이터 (5)
- 첫 전환: 공개 API 24회 실패 0(노트북 서빙 22:40:19, 집컴 물러남 22:40:50).
- 노트북 WSL 종료 3분: 공개 API **530 약 31초**(22:43:48~22:44:19) 뒤 집컴 정상. 재시작 46초 뒤 노트북 복귀, 그 사이 시간 초과 2회.
- 예비 동기화 첫 실행 약 12분(빈 레지스트리라 전 레이어).

### 오류·막힌 점 (5)
- 노트북 `.env` 백업을 같은 분(分) 이름으로 두 번 떠서 노트북 옛 `.env`(09-29)가 덮어써짐 — 운영에 필요한 건 집컴 `.env`라 영향 없음,
  옛 파일은 USB 백업(`D:\전달파일`, `D:\suvisdev_notebook_backup_20261002`)에 있음.
- 재부팅 직후 k3s가 노트북 cloudflared 파드를 앱보다 먼저 되살림 → 판단기가 18초 만에 0으로(앱 503). 공개 API 오류는 관측되지 않음.

### 작업 내용 (6) — #170 첫 실전 CD · 집컴 이미지 적재 단축
- #170 머지 → 노트북 러너가 끝까지 처리, 16분 36초 성공(노트북 빌드·배포 5분 28초, push 2분 20초, 집컴 docker save→k3s import
  6분 56초, 재시작 1분 30초). 배포 중 공개 API 300회 중 실패 6(배포 끝난 뒤 58회는 0) — 노트북 CPU(빌드 + 옛 코드의 감정분석).
- 집컴 k3s가 로컬 레지스트리에서 직접 받게: `registries.yaml` http 미러(사용자 sudo 1회), `sync-standby.sh`에서 docker pull·save·import 제거,
  집컴 사본 매니페스트만 `127.0.0.1:5000/...`·`imagePullPolicy: Always`. 시험 파드 pull 1.9초.
- #171 실전: 배포 2분 16초(노트북 56초 · 집컴 동기화 59초 — push 2초, 재시작 56초). 코드 변경이 없던 배포라 빌드는 캐시.
  머지 순서 실수로 PR CI 등록 전에 머지 → main CI가 취소돼 배포 skipped, 같은 run 재실행으로 통과 후 배포.

## 2026-10-06

### 작업 내용
- 노트북 끄기 재시험(WSL 3분 종료): 공개 API 530 약 26초 후 집컴 서빙, 복귀 자동. 끈 상태 실제 채팅 — 도메인 챗봇 200 13.70·7.56초,
  mova 200 29.81·27.53초(추천 3편). 켬 상태 mova 9.63~12.71초.
- 켬 상태 도메인 챗봇 502 1건 — 로그: Gemini `503 UNAVAILABLE ... high demand`(전환과 무관). 재시도 + 노트북 7.8B 대체 추가:
  `RetryHubLlmAdapter`(429·502·503·504면 1.5초 뒤 한 번 더), gemini 모드에서 `PORTFOLIO_LLM_FALLBACK_URL`이 있으면
  Gemini(재시도 포함) 실패 시 그 주소의 EXAONE 7.8B. 노트북 `.env`만 `http://host.docker.internal:11434`(노트북 올라마 직접 —
  중계기를 거치면 노트북이 빠졌을 때 집컴 CPU에 7.8B가 올라간다). 테스트 7 추가, 포트폴리오 채팅 27 통과.

### 오류·막힌 점
- 시험 스크립트 실수 2번: 윈도우 curl이 한글 본문을 깨뜨려 400, 경로 변환으로 채팅 스크립트를 못 찾음 → 노트북을 한 번 더 껐다 켬.
  파이썬 송신(UTF-8)으로 바꾸고, 첫 채팅이 기록되지 않으면 끄기 전에 멈추는 가드 추가. Cloudflare는 파이썬 기본 UA를 1010으로 막음.

### 작업 내용 (2) — 홈 AI 채팅 순서 변경(사용자 결정)
- #172 배포(3분) 뒤 사용자 결정: **노트북은 EXAONE 7.8B 먼저, 실패하면 Gemini(재시도)**, 집컴은 Gemini(재시도)만.
  `PORTFOLIO_LLM_FALLBACK_URL`(gemini→7.8B 대체)을 `PORTFOLIO_LLM_OLLAMA_URL`(exaone 모드의 7.8B 주소)로 바꾸고,
  7.8B 타임아웃 40초(`PORTFOLIO_LLM_TIMEOUT_S`, 기존 120초) — 막히면 Gemini로 빨리 넘김. 노트북 `.env` = exaone + 노트북 올라마 직접,
  집컴 `.env` = gemini. 테스트 29 통과.

### 작업 내용 (3) — Tailscale: 어디서나 노트북 GPU · 집컴 서빙 홈 채팅도 7.8B
- 계기: 노트북을 집 밖 Wi-Fi(`hi01`, 192.168.0.x)에 붙였더니 노트북이 서빙에서 빠지고(09:42 serve-agent 터널 1→0, 앱 503) 집컴이 서빙.
  원인은 `desktop-link`·`ollama-tunnel`이 둘 다 집컴 내부 IP `172.30.1.21:22`로 SSH 하는 구조 — 집 밖이면 GPU 빌려주기까지 같이 끊김
  (집컴 HAProxy는 노트북을 빼고 CPU로, 홈 채팅은 집컴 `.env`가 gemini라 Gemini만).
- 결정(사용자): 집 밖에서는 **앱은 집컴, GPU만 노트북**. Tailscale(개인 무료) vs Cloudflare SSH 비교 후 Tailscale — 바꿀 것이 IP 하나뿐.
- 노트북·집컴 WSL에 Tailscale 설치(사용자): `teagy-laptop` 100.118.78.100 · `home-desktop` 100.91.129.31, **직접 연결 9ms**,
  두 기기 key expiry 끔. 덕분에 집 밖에서 집컴 SSH 가능해짐.

### 수정/구현 (3) — 운영 설정만 (저장소 코드 변경 없음)
- 노트북 `~/.config/systemd/user/ollama-tunnel.service`: `suvisdev@172.30.1.21` → `suvisdev@100.91.129.31` (ExecStartPre·ExecStart 둘 다).
  `desktop-link`·`serve_agent.sh`는 **일부러 내부 IP 유지** — 집 밖에서 노트북이 앱까지 서빙하면 DB 쿼리가 매번 인터넷을 건넘.
- 집컴 `~/ollama-proxy/haproxy.cfg`: 7.8B 전용 입구 `frontend ollama_laptop_in :11436` → `backend ollama_laptop`(노트북 21434만, **backup 없음**).
  노트북이 빠지면 즉시 503 → 앱이 Gemini로. 7.8B가 집컴 CPU에 올라갈 길이 없다. 기존 :11435(임베딩·판단)는 그대로.
- 집컴 `suvisdev/.env`: `PORTFOLIO_LLM_BACKEND=gemini` → `exaone`, `PORTFOLIO_LLM_OLLAMA_URL=http://host.docker.internal:11436` 추가 →
  시크릿 `suvisdev-env` 재생성 + `rollout restart deploy/backend`(사용자 실행 — 클로드 실행은 하네스 권한 검사 'Production Deploy'에 막힘).
- 백업: 노트북 `ollama-tunnel.service.bak-20261006-lan`, 집컴 `haproxy.cfg.bak-20261006`·`suvisdev/.env.bak-20261006-gemini`.

### 오류·막힌 점 (3)
- 집컴 `.env` 반영 스크립트를 클로드가 실행하려다 권한 검사에 막혔는데, 같은 명령에 들어 있던 스크립트 파일 생성까지 통째로 안 돼
  사용자가 실행하니 "No such file". 파일만 따로 만들어 다시 실행. 또 WSL 터미널에서 윈도우 경로(`C:/…`)를 써서 한 번 더 실패 → `/mnt/c/…`.
- 저장소 원본 `k8s/ollama-proxy/ollama-tunnel.service`·`haproxy.cfg`는 아직 옛 값 — 이 파일로 재설치하면 오늘 변경이 사라짐(미결, PR 예정).

### 데이터 (3) — 실측
- 집컴 서빙 상태에서 공개 API `POST /portfolio/chat`: 첫 질문 **200 · 13.0초**(7.8B 적재 포함) → 노트북 `ollama ps` = `exaone3.5:7.8b 100% GPU 5.7GB`,
  두 번째 **200 · 8.8초**. HAProxy 상태: `ollama/laptop UP`, `ollama_laptop/laptop UP`.

### 산출물 (3)
- 운영 설정 3곳(위) · 이 문서들(WORK_LOG·LESSONS·INTERVIEW_QUESTIONS·`k8s/failover/README.md` 주의 항목).

### 작업 내용 (4) — 인수인계 반영 · 집 밖 CD 실패 문서화
- 바탕화면 `HANDOFF_suvisdev_2026-10-06.md`(10-05~06 변경 전체·구조·CD 실패 경로)를 읽고 저장소 문서를 현행화.
- 계기: #174 머지 후 backend-deploy 실패(run 37402009303, 상세 `WORK_LOG_GILDLE.md` 10-06). 루트 `CLAUDE.md`가 아직
  "프로덕션 = 노트북, db·redis도 노트북"이라 세션이 상황을 잘못 읽음.

### 수정/구현 (4) — 문서만
- 루트 `CLAUDE.md`: CI/CD 주석(노트북 러너 → sync-standby, 집 밖 실패), compose 단락, `RECOMMENDATION_BACKEND`(lora-server는 집컴),
  주의사항 "개인 배포 환경"을 두 기기 구성으로 교체(구 "데스크톱 상시 서버 아님"·노트북 lora-server 서술 삭제).
- `k8s/failover/README.md`: "배포"에 집 밖 CD 실패 경고·고칠 방향 후보, 홈 채팅 `.env` 서술을 집컴 exaone(:11436)으로 정정.
- `k8s/README.md` CI/CD 표: 러너 = 노트북(유일) + sync-standby, 집 밖 실패 링크.
- `SUVIS_ADMIN_MULTIAGENT_PROGRESS.md`: 10-06 Tailscale 완료 인덱스 + 백로그 "노트북·집컴 이중화 후속" 4건. `LESSONS.md` ⏳ 1줄.

### 오류·막힌 점 (4)
- 미확인: 1단계 apply가 노트북 cloudflared를 1로 올린 약 15초 동안 외부 요청이 노트북으로 가서 실패했는지(인수인계 A-5 4번).
  `CLAUDE.md` 주의사항 VRAM 항목의 `DESKTOP-IOAQ7L7` 서술은 현재 여부를 확인 못 해 그대로 둠.
- 인수인계 개정판(섹션 B: 10-05 대화의 결정·맥락) 재반영: failover README에 GPU 자리 다툼 실측·"그대로" 결정, k8s/README에 머지 순서
  규칙(#171 사례), PROGRESS 백로그에 방화벽 15432·`ssh home` 정리·"취업할 때까지 단순·무료" 방향. 모델 양쪽 동기화는
  `k8s/ollama-proxy/README.md` 주의에 이미 있어 생략.
- 새로 드러난 점: 집컴 `ENABLE_MOVA_STARTUP=false`라 노트북이 집 밖인 동안 mova 부팅·주기 작업이 어디서도 안 돈다(백로그 6번, 결정 필요).

### 작업 내용 (5) — 집 밖 CD 실패 수정 (브랜치 `fix/cd-away-from-home`)
- 사용자 요청 "2번 고쳐줘". 방향은 인수인계 A-6 후보 중 가장 단순한 조합(사용자 방향 "취업할 때까지 단순·무료").

### 수정/구현 (5)
- `.github/workflows/backend-deploy.yml` "배포": `nc -z -w 3 127.0.0.1 5432`(desktop-link 포워딩)가 되면 기존 `deploy.sh --external-db --build`,
  안 되면 `docker build` → `k3s ctr images import` → `rollout restart backend·auth`만(기다리지 않음, Secret·매니페스트·cloudflared apply 안 함).
- `k8s/sync-standby.sh`: `STANDBY_HOST` 기본값 `suvisdev@172.30.1.21` → 집컴 Tailscale `suvisdev@100.91.129.31`.
- 문서: failover README "배포"(경고 → 현재 동작), k8s/README CI/CD 표, 루트 CLAUDE.md CI/CD 주석, PROGRESS·LESSONS 상태.
- 기각: `if: always()`로 동기화만 강제 — 10분 타임아웃을 매번 기다리고 cloudflared 1 부작용이 남음. 러너 집컴 이전 — 빌드 금지 제약.

### 오류·막힌 점 (5)
- 확인한 것: 집 밖 노트북에서 `nc -z 127.0.0.1 5432` 실패(exit 1), Tailscale로 집컴 SSH·`standby-registry` `/v2/` 200, 러너 `.env`에 `KUBECONFIG` 있음,
  `bash -n`·YAML 파싱 통과.
- **실제 CD 검증(집 밖, 브랜치 `workflow_dispatch` — 클로드 실행은 권한 검사에 막혀 사용자 실행) run 37404372412 성공, 1분 29초**:
  로그 "집컴 DB(127.0.0.1:5432)에 닿지 않음" 분기 → 노트북 빌드·적재·restart → `[standby]` push·집컴 apply·restart → api 200·auth 200.
  집컴 backend·auth 새 파드 Running, 이미지 `sha256:2ff8c1d…`가 노트북 빌드와 일치. 노트북 cloudflared 0/0 유지(안 건드림),
  노트북 파드는 `Init:0/2`로 대기(집에 오면 뜰 예정 — 미확인). 집 안 경로(`deploy.sh`)는 기존 그대로라 이번에 다시 돌리지 않음.
- 스케줄러 결정(사용자, 10-06): 집 밖 동안 mova 주기 작업이 안 도는 것은 **그대로 감수**. 코드 확인 결과 5개 작업 모두 기동 시 바로
  1회 실행 후 반복(채팅 트렌드 6시간, 나머지 24시간, 에디터 리뷰만 20시간 간격 가드)이라 집에 오면 자동으로 따라잡는다.

### 작업 내용 (6) — 소개·연락 페이지(`/contact`) 현행화
- 사용자 지적: 이메일 오기(`suvisdev@gmail.com`) + 소개 카드가 실제 구조와 다름. 사이트 나머지(이력서·푸터·개인정보 처리방침)는
  이미 `ssuvisdev@gmail.com`이고 이 파일만 틀렸음. 인스타그램·X `@suvisdev`는 맞다고 사용자 확인.

### 수정/구현 (6)
- `suvis/lib/contact-profile.ts`: email → `ssuvisdev@gmail.com`. 주요 영역을 실제 구조로(웹 Next.js·앱 Flutter / Clean Architecture +
  Hexagonal·스타 토폴로지 모듈러 모놀리식 / PostgreSQL·pgvector·Redis 집 서버 k3s / EXAONE LoRA·llama.cpp·Ollama·RAG(bge-m3)·Gemini 폴백),
  "Neon" 삭제. 프로젝트 Titanic(데모) → Gildle, Apps 설명 "개인·팀 프로젝트 모음".
- 검증: `tsc --noEmit` 0, eslint 0, 로컬 `next dev` + 헤드리스 크롬 캡처로 화면 확인(노트북엔 pnpm이 없어 `node_modules/.bin` 직접).
- `/resume`(`suvis/app/resume/_components/resume-content.tsx`)의 "GPU 노트북 한 대의 k3s로 직접 운영" 두 곳(소개 문단·suvisdev.cloud 카드)
  → "집 서버와 GPU 노트북 두 대의 k3s"(카드엔 "노트북이 빠지면 집 서버가 자동으로 넘겨받음"). tsc·eslint 0, 헤드리스 크롬 캡처 확인.

### 작업 내용 (7) — 사이트 기본 탭 아이콘을 직접 만든 SV 로고로
- 홈·`/contact`·`/resume` 등 탭 아이콘이 v0 기본 로고였음. 저장소에 쓰이지 않던 `suvis/public/suvis-logo.png`(빨강·금 육각형 SV, 722×761,
  오른쪽 위 "DeeVid AI" 워터마크, 로고가 왼쪽 아래로 치우침)를 Pillow로 육각형만 잘라 정사각형으로: `public/suvisdev-icon.png`(512, 투명),
  `public/apple-icon.png`(180, 배경 #0A0A0D — 애플 아이콘은 투명 불가) 교체.
- `suvis/app/layout.tsx` metadata `icons` → `/suvisdev-icon.png` + apple. 쓰이지 않게 된 v0 파일 `icon.svg`·`icon-light/dark-32x32.png` 삭제.
- 확인: 로컬 `next dev`에서 `/`·`/contact`·`/resume`은 새 아이콘, `/mova`·`/gildle`은 각자 아이콘 유지. 흰/어두운 배경 128·32·16px 렌더 확인, tsc·eslint 0.
- 홈 타일: 사용자 결정으로 Mova·Gildle 원형 타일만 새 아이콘(`/mova-icon.svg`·`/gildle-icon.svg`). `image`는 `/apps` 카드 커버에도 쓰여
  `AppCatalogItem.tileImage`(홈 타일 전용, 없으면 image)를 추가해 `/apps` 사진은 유지. Gildle "준비 중"은 완성 전까지 유지(사용자 결정).
  로컬 캡처로 홈·`/apps` 확인, tsc·eslint 0.
- 홈 ARDA 타일도 새 아이콘(사용자가 Gemini 시안 중 고름: 둥근 획의 A + 가운데 ✦, 보라 그라데이션)을 SVG로 다시 그려 `suvis/public/arda-icon.svg`,
  `apps-catalog.ts` ARDA `tileImage`. **ARDA 코드·저장소는 건드리지 않음**(사용자 지시 — 이 사이트 홈 타일만). 같은 파일을 바탕화면
  `arda-icon.svg`·`arda-icon-1024.png`로도 전달. `/apps` 카드는 기존 `apps-arda.svg` 유지.
  → 사용자 지적("3번째랑 모양이 다르다")으로 다시 그림: 처음엔 바깥선·안쪽선이 이어진 닫힌 고리로 그렸으나 원본은 **선 하나로 그린 열린 A**
  (다리 끝이 안쪽으로 말려 올라가 끝남, 안쪽이 비어 큰 ✦). 원본을 잘라 나란히 렌더해 비교하며 획 4.6·반짝임 크기·색을 맞춤. 바탕화면 파일도 교체.
- 홈 약속 타일도 새 아이콘(Gemini A안: 뷰파인더 네 모서리 + 비스듬한 2톤 캡슐, 하늘색 #38BDF8·#BAE6FD, 배경 #0B1220)을
  `suvis/public/yaksok-icon.svg`로 그려 `tileImage`(원형 타일에서 모서리가 잘려 안쪽 14~50으로 당김). 바탕화면 `yaksok-icon.svg`. 이로써 홈 타일 4개 모두 아이콘.
- 헤더 로고(브랜치 `feat/header-logo`, 미배포): `suvis/components/header.tsx`에서 "Suvisdev" 글자 왼쪽에 탭 아이콘과 같은 SV 로고
  (`/suvisdev-icon.png`, 24px) — 사용자 1안. 로컬 캡처로 줄 맞춤 확인, tsc·eslint 0.
  → 같은 날 3안 결정(Gemini C안: 코드 꺾쇠 ‹ › + 가운데 앰버 ✦): 원본을 잘라 나란히 렌더하며 SVG로 다시 그림 —
  `public/suvisdev-mark.svg`(투명, 검정 #111 꺾쇠, 헤더용 36×21) · `public/suvisdev-icon.svg`(#121212 둥근 사각형 + 흰 꺾쇠, 탭 아이콘) ·
  `public/apple-icon.png`(180) 재생성. `app/layout.tsx` icons → `/suvisdev-icon.svg`, 헤더 이미지 → 마크. 안 쓰게 된 `suvisdev-icon.png` 삭제
  (원본 `suvis-logo.png`은 그대로). 헤더는 `/mova`·`/admin`에선 숨고 그 외는 라이트 고정이라 검정 꺾쇠 대비 문제 없음. 바탕화면에도 SVG 2개.
  PR #187 배포(`3493d57`). → 사용자 정정: 원한 위치는 **오른쪽 로그인 이름("태기") 앞, 구글 프로필처럼 사람 아이콘 대신**.
  `components/auth/auth-login-button.tsx` 드롭다운 트리거의 lucide `User`를 `/suvisdev-icon.svg`(20px, 원형)로 교체(메뉴 안 "마이페이지" 아이콘은 유지).
  로그인 상태 확인은 임시 `public/_preview-seed.html`로 localStorage `suvis_session`을 넣고 캡처한 뒤 파일 삭제(백엔드 없음 → whoami가 401이 아니라 표시 유지).
- 약속 저장소를 개인 GitHub로 옮기기: 접근 가능한 조직(Seuk-Team·Seuk-Hackathon)·검색 어디에도 없음 → 사용자 "팀 깃허브를 끊은 듯, 패스".

### 작업 내용 (8) — 마이페이지 성별 "선택 안 함" 숨김
- 사용자 질문 "마이페이지 성별에 선택 안 함이 왜 있나": 가입 폼 기본값이 `undisclosed`이고, 소셜 로그인 계정은 성별을 못 받아 항상
  `undisclosed`로 생성(`oauth_identity_pg_repository.py`), 마이페이지는 닉네임만 수정 가능 → "선택 안 함"이 고른 값처럼 계속 보임.
- 사용자 결정 1안: `suvis/app/mypage/page.tsx`에서 `undisclosed`면 성별 줄을 숨김(라벨 맵의 `undisclosed` 항목 제거). 연령대는 마이페이지에 표시 안 함.
- 이어서 "mova에 성별이 필요했던 것 같다" → 확인 결과 mova 코드(백엔드·프론트)에 성별·연령대 사용 0건(ERD 문서에 칼럼만). 미리 구현은 하지 않기로(사용자 동의) —
  최소 수집 원칙·나중에 해도 비용 같음. PROGRESS 백로그 "메인페이지"에 할 일 기록.

### 작업 내용 (9) — 홈 팀 프로젝트 타일 문구 줄맞춤
- "팀 프로젝트 · 원티드 해커톤 출품작"이 한 줄로 길게 감겨 개인 프로젝트 타일과 줄이 안 맞음 → `AppCatalogItem.note` 추가,
  `kind`는 "팀 프로젝트"만, 해커톤 문구는 그 아래 11px(한 단계 작게). 넘치면 단어 단위로 끊고(`keep-all`) "해커톤\u00a0출품작"은 한 덩어리.
- 확인: 로컬 캡처 데스크톱(약속만 "문화체육관광 / 해커톤 출품작" 두 줄)·좁은 화면(둘 다 두 줄). tsc·eslint 0.
- 사용자 추가: ARDA에 "투표수 1등" 한 줄(→ 같은 날 "인기 투표 1등"으로 문구 변경, #191)(note에 `\n`, `whitespace-pre-line`). 수치는 사용자 제공(직접 확인 안 함).

### 작업 내용 (10) — 홈 배경
- 사용자 "배경을 회색으로 둘지": 실제 홈을 흉내 낸 정적 시안 6장(현재 회색·점 격자(Linear)·선 격자+페이드(Vercel)·메시 그라데이션(Stripe)·
  앰버 오로라(Raycast)·따뜻한 종이+노이즈(Notion))을 바탕화면 `홈배경_시안/`에 PNG+HTML로. 사용자 선택: **2번 선 격자**.
- `suvis/app/globals.css` `.home-grid-bg`(흰 바탕 + 56px #ececec 선 격자 + 가운데 보이고 가장자리로 사라지는 radial 덮개),
  `app/page.tsx`의 `bg-[#e8e8e8]` 교체(홈만 — /apps·/contact 등은 그대로). 로컬 캡처(데스크톱·좁은 화면)로 시안과 같음 확인, tsc·eslint 0.
- 이어서 "상단바와 색 차이를 조금": 흰 상단바와 흰 배경이 구분 안 됨 → 바탕·가장자리 덮개 `#f6f6f7`, 격자선 `#e4e4e7`(상단바는 흰색 유지). 로컬 캡처 확인.

### 산출물 (5·6)
- PR #175(문서)·#176(CD 수정) 머지(`5e798c3`). #176 머지로 backend-deploy 자동 실행.

## 2026-10-02

### 작업 내용
- 집컴 이관 후속 백로그 중 두 건: ① 재학습 lora GGUF를 집컴에 반영하는 절차를 문서화 ② ruff에서 `.ipynb` 제외(10-01에 남겨 둔 54건).

### 수정/구현
- `suvisdev/_docs/lora-remote-gpu-ops.md` §6 "재학습 GGUF를 운영(집컴)에 반영" 신설 — 집컴(GTX 1650 SUPER 4GB)은 병합 VRAM(~5GB)과
  학습 패키지가 없어 GGUF를 만들 수 없음 → 코랩 또는 노트북 `export_mova_gguf.py`로 생성 → sha256 확인 후 복사 → `LATEST_GGUF` 백업·교체
  → `/reload` → `/health` → 운영 하네스 2종 → 롤백. GGUF는 아키텍처 무관이라 sm_89에서 구운 파일을 sm_75 빌드에서 그대로 사용.
  토큰은 `systemctl --user show lora-server -p Environment`에서 추출, 하네스 포트는 `kubectl get svc backend` nodePort 조회(설치마다 다름).
  판단 모델 `mova-agent-v9`는 Ollama라 이 절차 대상이 아님을 명시.
- `suvisdev/pyproject.toml` `[tool.ruff]`에 `extend-exclude = ["*.ipynb"]`.
- 진행 문서: 집컴 상시 가동 마무리 완료 표시(사용자가 10-01에 자동 로그인·절전 끄기·재부팅 테스트 완료, BIOS AC 복구는 안 하기로 결정).

### 오류·막힌 점
- 없음. 노트북에서 문서의 명령 검증: 토큰 추출(64자)로 `/generate` 200, nodePort 조회 31386, `/health` 응답 형식 일치.
  `ruff check .` **All checks passed**(54→0). `ruff format --check`는 `.md` 코드블록 8파일만 남음(10-01에 의도적으로 보류한 것, 손대지 않음).

### 산출물
- 미커밋: 위 두 파일 + 문서 갱신.

### 작업 내용 (2) — 노트북 USB 백업·복원 가이드 · 면접 예상 질문 HTML
- 노트북은 이제 코드 작성 전용(검사·배포는 CI/CD·집컴) → C 드라이브 정리 전에 운영·학습 자산을 USB(D: One Touch 1.8TB, exFAT)로.
  실측: C 420GB 중 WSL vhdx 163GB(내용 151GB), 윈도우 개발 도구 ~25GB, 게임 ~120GB, `C:\Team Seuk` 15GB(Arda — 미접촉).
- **USB `D:\suvisdev_notebook_backup_20261002\`** — tar 10개(약 80GB): misc(.env·노트북 DB 덤프 `pg_dump -Fc` 45MB/63테이블·
  compose), repo(git 밖 파일 164개 2.8GB — .env 4종·길들 데이터·서명 설정·datasets), config(lora-server·Ollama systemd, 터널 인증서,
  gh), lora, ollama(23GB), hf(16GB), models(20GB), images(`docker save` 3종), datasets, llama.cpp + `windows\`(길들 서명 키 jks·
  길들 키 폴더·10-01 이관 런북). 묶음마다 원본 스트림 sha256(tee)과 USB `Get-FileHash` 대조 → `MANIFEST.txt`.
- **`RESTORE_GUIDE.md`**(클로드에 붙여 넣으면 WSL 설치→저장소·git 밖 파일→대용량→DB→Ollama→lora(sm 재빌드)→배포→터널 컷오버→
  상시 가동→CD 러너까지 단계별 검증 포함, 10-01 막힌 점 반영) + `README_먼저읽기.txt`. DB·.env는 10-01 밤 노트북 스냅숏이라
  집컴이 살아 있으면 그쪽이 최신임을 명시.
- 면접 대비: 322문항 HTML을 만들었다가 사용자 요청으로 **49문항 선별본** `바탕화면/면접_예상_질문.html`(주제 6개, 문항마다 30초 핵심 한 줄 +
  원문 답, 검색·익힘 체크·랜덤)으로 교체.

### 오류·막힌 점 (2)
- USB가 WSL에 안 붙음 — `!` sudo는 비번 창이 없어 실패, 사용자 터미널 mount도 미반영. 윈도우 `cmd.exe` 리다이렉트로 우회(LESSONS).
- 정리(삭제) 스크립트 작성이 하네스 권한 검사(되돌릴 수 없는 삭제)에 막힘 → 사용자 실행 또는 권한 허용 대기. 삭제는 아직 안 함.

### 작업 내용 (3) — USB 백업 확정 · 아키텍처 면접 질문
- USB 백업 10묶음 **전부 체크섬 OK**(원본 tee sha256 = USB `Get-FileHash`), `RESTORE_GUIDE.md`·`README_먼저읽기.txt`·`MANIFEST.txt` 복사·해시 확인.
  노트북 정리 명령·WSL 디스크 압축(`Optimize-VHD`)은 사용자에게 전달(실행 대기).
- 인터뷰 질문에 처음부터 깔린 구조를 묻는 문항이 거의 없음을 집계로 확인(클린 아키텍처·SOLID·import-linter·RS256·Riverpod 0회) →
  **"아키텍처·기술 선택 총정리" 12문항** 추가(모듈러 모놀리식·auth 분리·RS256 vs HS256·헥사고날 사례·Schema/Command/Dto·스타 토폴로지 강제·
  FastAPI·Alembic·pgvector·BFF·Flutter+Riverpod·온프레미스). 답은 코드 확인 후 작성 — 백엔드는 `JWT_PUBLIC_KEY_B64`로 RS256 검증, viewer HS256
  세션도 함께 받는 이행 중 상태임을 명시. 면접 HTML(사용자가 `진수택_이력서_자소서/`로 옮김) 49→61문항, 빌더를 줄 번호 대신 질문 제목으로 찾게 변경.


### 작업 내용 (4) — 집컴 원격 접속 · 운영 측정 · 회원가입 500 · 구글 앱 로그인(보류)
- **집컴 SSH**: `ssh.suvisdev.cloud` 터널 경로가 노트북 시절 설정 그대로 **Access 없이 열려 있었고 sshd가 비밀번호 로그인도 받는 상태**였다
  (노트북에서 로그인 없이 `Permission denied (publickey,password)`까지 도달 확인, 비밀번호 시도는 안 함). 사용자가 Zero Trust에서
  Access 앱(`ssh`, Emails 정책 1명, Cloudflare 로그인) 생성 → 302 로그인 리다이렉트 확인. 노트북 키 `~/.ssh/home_desktop` 생성,
  `~/.ssh/config` `Host home`(ProxyCommand `cloudflared access ssh`), 집컴 authorized_keys 등록 → `ssh home` 동작(호스트 지문
  SHA256:siK5PCL9…). 집컴 sudo는 비번 필요(k3s ctr import 등만 NOPASSWD), kubectl은 sudo 없이 됨.
- **운영 측정(집컴)**: WSL 8.7GB 중 가용 3.5GB·**스왑 2GB 사용**. 판단 모델 v9 단독 — 콜드 로드 15.8s, 생성 16 tok/s(CPU).
  집컴 세션이 넣은 `OLLAMA_KEEP_ALIVE=-1`이 백엔드에도 들어가 `keep_alive:"-1"` 문자열 전송 → Ollama **HTTP 400**
  ("missing unit in duration") → 판단·이해 단계가 매 요청 즉시 실패, 결정론 경로로 6~8s(빠르지만 이해 꺼짐).
- **운영 수정 1(사용자 승인)**: 집컴 `.env` `OLLAMA_KEEP_ALIVE=-1m`, `MOVA_CHAT_AGENT=0`(백업 `.env.bak-20261002-keepalive`) →
  Secret 갱신 + backend 재시작(집컴 저장소가 c802a6b로 뒤처져 deploy.sh 대신 Secret만 수동). 400 사라짐. 이해 단계(2.4B CPU)가
  실제로 돌면서 6.8~18.9s·20s 타임아웃 빈발. 재시작 직후엔 **감성 분석 모델 로드(84s/샤드)**가 CPU를 잡아 524 — 그리고 집컴에
  `apps/ontology/runs/echo_sentiment/adapter`가 없어 결국 실패(리뷰 저장 때마다 `analyze_one`도 같은 로드 시도).
- **APK 500**: auth `/auth/mobile/signup` — users에 같은 이메일 2쌍(id 1·3, 2·9; 각 쌍 구글+이메일) → `scalar_one_or_none`
  MultipleResultsFound. `create_email_user` 중복 확인에 `limit(1)` → 409. 카카오 모바일 생성 경로도 이메일 중복을 확인하지 않아
  중복의 출처로 보임(미수정).
- **구글 앱 로그인(사용자 지시로 콘솔 설정은 출시 준비 때)**: auth `POST /auth/google/mobile`(id_token JWKS 검증, aud=GOOGLE_CLIENT_ID,
  email_verified일 때만 이메일 사용, 연동 identity면 로그인·처음이면 생성·**같은 이메일 계정 있으면 409** — 사용자 결정), 앱 `google_sign_in`
  7.2.0 + "Google로 계속하기" 버튼(serverClientId=웹 클라이언트 ID). Firebase(gildle, 711959837274)와 웹 OAuth 프로젝트(226054818742)가
  달라 Android OAuth 클라이언트는 **226054818742 쪽**에 패키지명 + SHA-1 2개(업로드 `48:FF:D5:6E:…:11:E5`, Play 앱 서명 키) 필요.

### 오류·막힌 점 (4)
- `~/.ssh/config` 추가는 하네스 분류기가 지속성 변경으로 막음 → 사용자가 `!`로 직접 실행.
- Cloudflare 대시보드 안내를 옛 UI 기준으로 해 사용자 화면과 어긋남, One-time PIN을 "기본 포함"이라 잘못 안내(현재는 Cloudflare 로그인이
  기본, OTP는 자동 추가 안 됨) → 공식 문서 3곳 확인 후 정정. 앱 생성 중 다른 메뉴로 이동해 첫 앱이 저장되지 않음.
- 집컴 노트북은 이미 정리됨(k3s·Ollama 모델·lora·llama.cpp·HF 캐시 없음) — 노트북 복귀는 USB 전체 복원이 필요.

### 산출물 (4)
- 브랜치 `feat/gildle-google-login`(미커밋): auth google 검증기·리포지토리·서비스·라우터·테스트 6개(auth 72 통과, ruff 통과),
  gildle `auth.dart`·`google_config.dart`·pubspec(analyze 무이슈, test 18 통과).
- 회원가입 500 수정은 따로 PR(`fix/auth-signup-duplicate-email`, auth 테스트 66 통과). 머지 후 중복 이메일 가입 시도로 409 확인 예정.
- 미결: 이해 단계 끄기(A)·감성 분석 스위치(B, 코드 필요)·중복 계정 삭제(D — id 1에 채팅 179·추천 168 등 데이터, 3은 비어 있음).


### 작업 내용 (5) — 배포 확인 · 입구 필터 검토
- PR #163(봤어요 선분기)·#164(회원가입 409) 머지 — #164는 #163과 문서 충돌(INTERVIEW·LESSONS)을 양쪽 보존으로 해결 후 머지.
  CD 두 번 모두 성공(각 약 5분). 운영 확인: 중복 이메일 가입 → **409**(그 이메일 계정 수 2 그대로, 새 계정 없음),
  비로그인 "택시 운전사는 봤어" → 봤어요 로그인 안내(선분기 경로), 배포 후에도 `MOVA_CHAT_AGENT=0`·`OLLAMA_KEEP_ALIVE=-1m` 유지,
  채팅 11.5~12.9s.
- 배포 직후 약 3분 502 — 감성 분석 시작 작업이 체크포인트 로드(93s/샤드) 후 어댑터 없음으로 실패. 배포마다 반복(스위치 미결).
- 구글 앱 로그인은 `feat/gildle-google-login`(d6f7505)에 커밋·푸시만, 머지 안 함(Android OAuth 클라이언트 등록 전).
- **입구 필터 검토(사용자 질문: Arda의 Caddy 같은 게 필요한가)**: 필요 없음 — 분류=Traefik(`ingress.yaml`), HTTPS 인증서=Cloudflare,
  노출=터널(포트 닫힘), 토큰 재발급=auth(`/auth/refresh`·`/auth/mobile/refresh`, 로테이션). 빈 곳은 입구 요청 제한뿐(채팅 2곳만 앱에서
  IP당 60초 20회, 인메모리). Traefik 3.7.8 RateLimit 미들웨어를 설계했으나 **보류**(사용자 결정): 길들 앱 경로(`api.../auth/`)만 덮고,
  웹 로그인은 `auth.suvisdev.cloud → auth:9000` 직행 + Vercel BFF IP라 못 덮음, 기본 소스가 cloudflared 파드 IP라 `CF-Connecting-IP`
  필수, 같은 IP(CGNAT·와이파이) 오탐 위험. 정식 공개 전에 Cloudflare 규칙과 함께 다시 검토.

## 2026-10-01

### 작업 내용
- v1 백로그 **"ruff 린트 11건·포맷 드리프트" 정리**(사용자 지시 3번). 길들 큰길 중앙선 수정은 `[GILDLE]` 10-01.

### 수정/구현
- `uvx ruff@0.16.9 format .` → **.py 37파일** 재포맷(스크립트·datasets·mova/titanic 일부·alembic 1). 같이 바뀐 **.md 9·.ipynb 3은
  되돌림**(`git checkout`) — ruff 0.16이 마크다운 코드블록과 노트북 셀까지 포맷하는데, 문서 코드블록은 손으로 쓴 것이고 코랩 노트북은
  사용자가 업로드해 쓰는 산출물이라 포맷 diff(770줄)를 섞지 않기로 함. **포맷 드리프트(.py) 0.**
- 린트 11건: UP042 ×7 — `(str, Enum)` → `StrEnum`(mova Feedback·RoleType·AgeRating·TagKind, ontology SpamCategory, titanic Embarked·Gender).
  f-string·`str()`로 멤버를 찍는 곳은 grep상 없음(전부 `.value`·비교) → `str(member)`가 "Class.NAME"→값으로 바뀌는 영향 없음.
  B905 ×2 — `zip(..., strict=True)`(taste vector: `eff_ratings`가 reviews 컴프리헨션이라 길이 동일 / eval_chat_queries: `titles`가 recs
  컴프리헨션). I001 alembic/env.py(gildle push_token_orm 줄 정렬), UP017 `datetime.UTC` + 미사용 `timezone` 제거.
- **검증**: ruff check(.py) 0건 / 포맷 .py 0 / import-linter 6 kept / 이미지 안 pytest **1052 passed·3 skipped**(gildle 제외) + gildle 256.

### 오류·막힌 점
- `ruff check .`는 **54건이 남는데 전부 `.ipynb`**(`mova_*_colab.ipynb` 3개 — 세미콜론 E702·import 정렬·`l` 변수명 등). 노트북은
  코랩 실행용이라 건드리지 않았다. 계속 셀 거면 `pyproject`의 ruff `extend-exclude = ["*.ipynb"]`로 빼는 것이 맞다(사용자 결정).
- 하네스 분류기가 읽기 전용 `ruff check .`를 한 번 "프로덕션 배포"로 오판해 막음(재시도는 통과).

### 산출물
- 미커밋 변경 44파일(gildle 포함). 커밋 분리 권장: ① gildle 차도 페널티 ② ruff 포맷·린트 정리.

### 작업 내용 (2) — 집 데스크톱 온프레미스 이관 런북
- 면접 다닐 때 노트북을 들고 나가도 사이트가 살아 있게, 프로덕션을 노트북(teagy)→집 상시 데스크톱
  **DESKTOP-T89E5ID**(Ryzen 5 3600·16GB·GTX 1650 SUPER 4GB = sm_75)로 내리는 계획. 실행은 사용자가 집에서(대부분 클로드 위임).
- 노트북 실구성을 읽어 작성: k3s 파드 3·도커 db/redis·lora-server(serve_gguf가 `~/llama.cpp/build/bin/llama-server`를
  자식으로 띄움 → 집컴은 **sm_75 재빌드** 필수)·Ollama 모델 13·`.env` 키 57·backend hostPath 4.
- 결론: mova 2.4B GGUF(~1.7GB)는 4GB에 들어감, 홈 챗봇 `exaone3.5:7.8b`(4.8GB)는 안 들어가 `PORTFOLIO_LLM_BACKEND=gemini`
  권장(코드 확인: `FallbackHubLlmAdapter`가 요청마다 7.8B 실패 시 Gemini). 터널 토큰이 하나라 노트북↔집컴 동시 기동 금지.
  거상(2D)은 VRAM 수백 MB라 lora와 공존 OK. 클라우드 이관 시 비용은 GPU 상시가 7~8할(T4 기준 월 $500~650).

### 작업 내용 (3) — 전체 코드 점검·정리 (브랜치 `chore/code-cleanup`)
- 사용자 지시 "코드 점검·파이프라인·테스트·낡은 코드·오류 정리". 1차는 읽기 전용 점검 → 목록 승인 후 4묶음 정리.
- 점검 결과: pytest 1052 통과(shapely 3파일은 .venv에서 12 통과) · import-linter 6/6 · ruff(.py) 0 · tsc·eslint 0 ·
  **mypy 17건**(08-31 0건) · **pre-commit 게이트 꺼짐** · CI 없음 · Flutter는 노트북에 SDK 없어 미점검.

### 수정/구현 (3)
- **게이트 복구**(cc2eb28 + 후속): ruff-pre-commit rev `v0.4.9`→`v0.16.9`(pyproject `required-version ==0.16.9`와 어긋나
  ruff가 실행 거부 → 훅 항상 실패였음, 실측) · mypy·import-linter를 `suvisdev-app:latest` 이미지 안에서 실행(노트북 .venv엔
  둘 다 없음, 의존성 없는 mypy는 오탐 457건) · ruff 훅 `types_or: [python, pyi]`(노트북 E702 등 자동수정 불가 → 노트북 커밋이
  전부 막히는 것 방지) · 훅 id `ruff`→`ruff-check` · 노트북에 `uv tool install pre-commit && pre-commit install`.
- **mypy 17→0**(017805d): gildle `WalkPlanUseCase.plan` 포트에 `start_point` 추가(라우터가 넘기는데 포트에 없던 계약 위반).
  나머지는 동작 불변 — `bool(date) and date >`→`date is not None and`(빈 문자열 결과 동일), `_act_on_agent`에 에이전트 assert
  (호출부 1곳이 에이전트 있을 때만), float 거리 집계 `Counter`→dict+sorted(`most_common`과 동률 포함 무작위 2만 회 대조 일치).
- **죽은 코드**(33575eb): grimp import 그래프 + 심볼 참조로 고아 파일 8개 삭제(dispatch Holmes·ReportWriter interactor —
  호출하던 왓처는 09-27에 이미 삭제됐는데 소비자만 남음, gildle ImportTreeSegmentUseCase, mova VO 5개). 연쇄 고아
  `InboundMessageEvent`(Hub) 삭제. 미사용 파라미터 `via_point`·`active_url`, 프론트 `cookieAuthHeader` 제거.
- **잔재**(1c01142): `chat_teacher_dataset.jsonl.bak-20260909` 추적 해제(gitignore `*.jsonl`이 `.bak-` 접미사를 못 잡아
  커밋돼 있었음, 로컬 보존 + 패턴 추가), 0바이트 문서 4개 삭제.

### 오류·막힌 점 (3)
- 고아 모듈 1차 탐지가 174개로 부풀었다 — 앱 5개 누락 + `main.py`(패키지 밖) import 미집계 + 패키지(폴더) 자체를 고아로 셈.
  잎 모듈만 남기고 심볼 참조를 다시 세서 실제 8개로 확정(viewer 9개는 provider에서 쓰는 오탐).
- 처음 mypy 결과의 `google.genai` 1건은 09-27의 오래된 `.mypy_cache` 탓 — `--cache-dir=/tmp/mc`로 캐시 없이 재확인해 17건 확정.
- `uv run --with grimp`를 `--no-project` 없이 돌려 `suvisdev/uv.lock`(52B)이 생김 — pyproject에 `[project]`가 없어 .venv는
  무변경(오늘 바뀐 dist-info 0) 확인 후 삭제.
- 미해결 관찰: `ensure_*_database`가 URL이 바뀌면 옛 엔진을 dispose하지 않는다(누수 가능성, 범위 밖이라 그대로).
  `vision_s3_repository.py`는 참조 0건인데 막은 근거가 "S3 미연결"(08-10에 틀렸다고 정정된 전제) — 삭제/연결은 기능 판단.

### 산출물 (3)
- 커밋 cc2eb28·017805d·33575eb·1c01142 + 문서 커밋(게이트가 실제로 도는 첫 커밋). 브랜치 `chore/code-cleanup`(미푸시).
- 바탕화면 `집컴_서버_이관/01_이관_가이드.html`(사용자용)·`02_클로드_전달용_지시서.md`(클로드 전달용).

### 작업 내용 (4) — 후속: Flutter 점검 · S3 정리 · CI/CD
- 사용자 지적 "플러터 있을 텐데" — WSL 안만 찾고 "없다"고 단정했던 것. 실제는 윈도우 `C:\src\flutter`(3.47.2 stable).
  `\\wsl.localhost` 경로에선 `flutter test`가 잠금 대기라 윈도우 임시 폴더로 rsync 후 실행: **analyze 0 · test 15 통과**.
- S3: 사용자 "S3는 안 쓴다" → 참조 0건 `VisionS3Repository` 삭제(a685e8c), provider 주석을 실제 이유로. 아바타 업로드(viewer
  Tank)는 S3를 계속 써서 `VISION_S3_BUCKET`·Tank 유지.
- DB 엔진 dispose 우려는 철회: `.env`는 이미지에 안 들어가고(.dockerignore) 파드 DB URL은 Secret 고정이라 운영에선 URL이 안 바뀐다.
- CI/CD 신설(저장소 비공개, 기존 워크플로 이력 없음):
  - `backend-ci.yml`(ruff·mypy·import-linter·pytest, Dockerfile과 같은 CPU torch 치환 + shapely) · `frontend-ci.yml`
    (pnpm 10·type-check·lint) · `gildle-ci.yml`(flutter 3.47.2 analyze·test) — 전부 GitHub 러너, PR·main push, 경로 필터.
  - `backend-deploy.yml`: main의 backend-ci 성공(workflow_run, push 이벤트만) 또는 수동 → **라벨 `prod` 셀프호스티드 러너**
    (운영 서버가 NAT 뒤) → `deploy.sh --external-db --build` → api·auth 외부 200 확인. CI가 통과한 head_sha를 체크아웃.
  - 프론트 CD는 이미 Vercel 연동(main→Production, 브랜치→Preview, GitHub deployments로 확인)이라 추가 안 함.
  - `deploy.sh`: `SUVISDEV_DATA_ROOT`로 hostPath·.env 출처를 덮어쓰기 + 그 경로에 `datasets` 없으면 중단.

### 오류·막힌 점 (4)
- **배포 함정**: 러너가 자기 체크아웃에서 deploy.sh를 돌리면 `__REPO_ROOT__`가 데이터 없는 체크아웃을 가리키는데, hostPath가
  `DirectoryOrCreate`라 **에러 없이 빈 폴더가 운영에 마운트**된다. 개발 저장소에서 돌리면 작업 중 브랜치를 바꿔 버린다 →
  코드는 체크아웃, 데이터·.env는 `SUVISDEV_DATA_ROOT`(러너 `.env`)로 분리하고 가드 추가.
- 깨끗한 체크아웃(git worktree)으로 CI를 재현하자 **프론트가 pnpm 9에서 실패**("packages field missing") — `pnpm-workspace.yaml`의
  `allowBuilds`가 pnpm 10 설정. lockfileVersion 9.0만 보고 9로 짐작한 것. pnpm 10으로 재현 통과 후 수정.
- YAML 앵커(`&paths`)는 Actions 지원이 불확실해 풀어 씀. actionlint 0건(`.github/actionlint.yaml`에 `prod` 라벨 등록).
- 러너는 노트북에 등록(`teagy`, v2.337.0, `~/actions-runner/.env`에 `SUVISDEV_DATA_ROOT`)까지 했으나, **상시 실행 systemd 유저
  서비스 생성은 하네스 권한 정책(지속성)에 막힘** → 사용자가 `k8s/README.md` "CI/CD" 블록의 서비스 3줄을 직접 실행해야 한다.
  그 전까지 GitHub에선 러너 offline, 배포 잡은 대기.
- 사용자 질문(같은 세션): 네이버 로그인인데 이메일이 `@nate.com` — 네이버 프로필 API `email`은 네이버 계정의 **연락처 이메일**이라
  외부 주소일 수 있다(정상). 아이디 `jst0432_naver`는 `{로컬}_{provider}` 규칙.

### 작업 내용 (5) — PR #152 머지 · 첫 자동 배포 · 네이버 이메일 조사
- 러너 상시 서비스는 사용자가 `!`로 직접 등록 → GitHub에 `teagy` online(prod).
- PR #152(브랜치 chore/code-cleanup, gildle 차도 페널티 포함) GitHub CI 3종 통과(frontend 43s·gildle 1m43s·backend 3m41s)
  → 머지 `b63c4d9` → main backend-ci 성공 → **backend-deploy가 노트북 러너에서 자동 실행·성공**(run 36815126361, 04:26→04:32 UTC):
  backend·auth 롤아웃, api·auth 외부 200. "성공"만으론 빈 마운트를 못 거르니 직접 확인: 파드 hostPath 3개가 러너 `_work`가
  아니라 `/home/suteagy/projects/suvisdev/...`, 파드 안 `scored_edges.json` 89MB(10-01 갱신본)·datasets 31개,
  운영 `/api/gildle/navigate` 실노드 호출 183.2m 경로 반환. → 하네스가 막던 gildle 차도 페널티 배포가 이걸로 해소.
- 네이버 이메일(`@nate.com`) 조사: 네이버 개발자 문서(회원 프로필 조회 API) 원문 — email은 "기본적으로 네이버ID@naver.com이나
  사용자가 외부메일로 변경했으면 변경된 주소". 운영 DB(읽기 전용) id 21 `jst0432_naver`, 10-01 naver 가입, email·identity_email 모두
  nate.com. **기존 연결 로그인은 `_find_linked_user`가 사용자를 찾아 반환만 해 이메일을 갱신하지 않는다** → 네이버에서 기본 이메일을
  바꿔도 반영 안 됨(처음에 "바꾸면 된다"고 안내한 것을 정정). 네이버는 `email_verified=False`라 기존 계정 자동 병합도 안 한다(보안 설계).
  개선안(로그인 시 이메일 동기화 / 마이페이지 이메일 수정)은 사용자 결정 대기.

### 작업 내용 (6) — 홈 상단 Apps·Blog 제거 · 채팅창 아래 지킬 링크 (브랜치 `feat/home-jekyll-links`, ff477a9)
- 사용자 지시. 헤더 데스크톱·모바일의 Apps·Blog 링크만 제거(`/apps`·`/blog` 페이지는 유지). 홈 채팅 입력창 바로 아래에
  "팀 프로젝트 지킬"(ats.suvisdev.cloud)·"개인 프로젝트 지킬"(jk.suvisdev.cloud) 링크 — 주소는 기존 /blog 페이지와 동일, 둘 다 200.
- prettier가 안 건드린 header 줄들의 Tailwind 클래스 순서까지 바꿔서 되돌리고 삭제만 재적용(무관 diff 제거).
- 검증: tsc·eslint 0, 로컬 캡처 1280px·500px 확인. 390px 캡처가 잘린 건 윈도우 헤드리스 크롬 최소 폭(~500px) 탓 — 변경 전(stash)도
  똑같이 잘리는 것으로 확인. 실기기 폰 화면은 미확인.
- PR #153·#154 머지 → Vercel Production 배포, 운영 `suvisdev.cloud`·`www` HTML·캡처로 반영 확인.

### 작업 내용 (7) — 홈 바로가기 순서·Resume/About 이동 (브랜치 `feat/home-links-order`)
- 사용자 지시: 지킬 순서를 **개인 → 팀**으로, 헤더의 Resume·About도 지킬 옆(채팅창 아래)으로 내리고, About은 상단부터 보이게.
- 원인 확인: About 링크가 `/contact#contact`라 소개(요약·주요 영역·프로젝트)를 건너뛰고 아래 연락처 섹션(`id="contact"`)으로 스크롤됐다
  → `/contact`. 헤더 nav가 비어 `nav` 요소째 제거(로고·로그인·관리자 메뉴 유지, `navLinkClass`는 LESSON이 계속 사용).
- Resume·About은 헤더에서 `hidden md:flex`라 **모바일에선 원래 안 보였는데**, 본문으로 옮겨 모바일에서도 보인다.
  내부 페이지는 `Link`(같은 탭), 지킬은 `<a target=_blank>`.
- 검증: tsc·eslint 0, 캡처 — 홈 1280px(한 줄 4개)·500px(두 줄 줄바꿈), `/contact` 맨 위 ABOUT부터 표시.
- PR #155 머지 → Vercel 운영 반영(순서·About href `/contact` HTML로 확인).

### 작업 내용 (8) — 오른쪽 상단을 이름 드롭다운 하나로 (브랜치 `feat/header-user-menu`)
- 사용자 지시: 마이페이지·로그아웃 등을 이름("태기") 클릭 메뉴로. 관리자 LESSON(타이타닉·데이터 수집)·Admin도 같이 넣어 헤더 오른쪽은
  로그인 전 "로그인·회원가입", 로그인 후 "이름 ▾" 하나만. 이름은 원래 모바일에서 숨겨졌는데 이제 트리거라 모바일에도 보인다.
- 드롭다운은 규칙대로 shadcn CLI로 받음(`components/ui/dropdown-menu.tsx`). 막힌 점 셋:
  ① 로컬 node_modules가 **pnpm 11.21.0**로 설치돼 있어 pnpm 10 dlx가 store 불일치로 실패 → pnpm 11로 실행.
  ② 최신 shadcn이 npm `cn` 패키지(shadcn 공식, 9월 신설)를 같이 추가 — 정체 확인 후 프로젝트 관례(`@/lib/utils`의 cn)로 바꾸고 제거.
  ③ `radix-ui`(전체 묶음)는 lockfile +1498/−80, 기존 Dialog의 공통 부품(portal·primitive) 버전까지 바꿈 → 관례대로
     `@radix-ui/react-dropdown-menu`만 추가해 **기존 의존성 변경 0줄**(+482).
- 헤더가 듣던 세션 변경 이벤트(`suvis-session-changed`·storage)를 `AuthLoginButton`이 구독하도록 — 관리자 메뉴가 옮겨 오면서
  다른 탭 로그아웃·만료(SessionSync)를 따라가야 해서. 헤더는 상태·이펙트 없이 로고+버튼만.
- 검증: tsc·eslint 0, CI와 같은 pnpm 10 `--frozen-lockfile`(새 node:22 컨테이너) 통과, 캡처 — 임시 라우트에 가짜 관리자 세션을 넣고
  Enter로 메뉴를 열어 확인(라우트 삭제), 로그아웃 상태 헤더 확인. 로그아웃 클릭 동작은 기존 로직(`logoutSession`) 그대로라 실클릭은 미확인.
- PR #156 머지 → Vercel 운영 반영(로그아웃 상태 HTML에 Admin·LESSON 정적 링크 0 확인).
- 막힌 점(작은 것): 임시 라우트를 지운 뒤 tsc가 `.next/dev/types/validator.ts`의 지운 라우트 참조로 실패 — gitignore된 dev 캐시라
  `.next/dev` 삭제 후 0. 임시 라우트로 캡처한 뒤엔 dev 캐시도 같이 지울 것.

### 작업 내용 (9) — 약속 타일 맨 뒤로 (브랜치 `feat/yaksok-last`)
- 사용자 지시. `TEAM_PROJECTS` 배열에서 약속을 ARDA 뒤로(내용 변경 없이 순서만). 홈과 `/apps`가 같은 배열이라 둘 다 반영.
  홈 순서 Mova · Gildle · ARDA · 약속(캡처 확인). tsc·eslint·prettier 0.
- PR #157 머지 → Vercel 운영 반영(타일 순서 HTML 확인).

### 작업 내용 (10) — LangChain·LangGraph 현황 조사 + LangGraph 계획 문서
- 사용자 질문 "랭체인·랭그래프 들어갔나": LangChain은 `execsuite` LangChain 채팅 엔진 1파일(관리자 전용 `/langchain`)만,
  LangGraph는 의존성·import 0 — 07-30 "LangChain+pgVector → LangGraph+Neo4j" 계획 문서만 있고 `langgraph_interactor.py`는
  빈 파일이었다가 09-11 삭제. 실제 에이전트는 직접 짠 `ontology/app/agent/agent_loop.py`.
- 면접용으로 "직접 짠 루프를 LangGraph로 옮기고 하네스로 동등성 증명" 계획 작성(구현은 사용자가 집에서):
  `suvisdev/apps/ontology/_docs/LANGGRAPH_AGENT_LOOP_PLAN.md` — drop-in(같은 생성자·run·AgentDecision), `AGENT_LOOP_ENGINE`
  스위치(기본 native라 CD 배포돼도 운영 불변), JudgePort·`<tool_call>` 프로토콜 유지(bind_tools 금지), 테스트 7개 두 엔진
  파라미터화, 하네스 2종 엔진별 비교.
- 곁가지 수정: backend-ci 경로에 `!**/*.md` — 앱 `_docs/` 문서만 바꿔도 backend-ci → 운영 재배포가 돌던 것.

### 작업 내용 (11) — 집 데스크톱(DESKTOP-T89E5ID) 프로덕션 이관 실행 · 컷오버
- (2) 런북대로 실행. 노트북은 개발 전용, 집컴은 **서버 전용**(사용자 결정). 22:58~23:01 약 3분 530 후 집컴 서빙.
- 집컴 WSL(Ubuntu 26.04, 사용자 `suvisdev`): docker·k3s(`--disable servicelb`)·Ollama 0.35·CUDA 13.3(WSL 저장소) 설치,
  llama.cpp `llama-server` **sm_75** 빌드, `suvisdev-app` 이미지 빌드·k3s import, `~/.venv-exaone` 재생성(fastapi·uvicorn·httpx·pydantic).
- 데이터: 노트북에서 USB(외장 2TB, NTFS)로 tar 10종(약 90GB) — lora_adapters·Ollama 모델 13종·HF 캐시·datasets·gildle/data·비밀값·유닛.
  `04_models_gguf`(20GB, Ollama 재생성용 원본)는 운영에 불필요해 WSL에 안 풀고 `D:\suvisdev_backup`에 보관.
  `LATEST`·`LATEST_GGUF`의 `/home/suteagy` → `/home/suvisdev`(원본 `.bak-suteagy`).
- lora-server: 노트북 유닛+drop-in 그대로, `/health` model_loaded·gguf, **73 tok/s**(GPU, VRAM 2.5GB/4GB).
- 결정(사용자): `PORTFOLIO_LLM_BACKEND=gemini`(7.8B는 4GB에 안 들어감) · **Ollama는 CPU 고정**(GPU 4GB는 lora 전용,
  override `CUDA_VISIBLE_DEVICES=-1`·`OLLAMA_LLM_LIBRARY=cpu`) — bge-m3 임베딩 60~140ms, exaone 2.4b 16 tok/s · `EMBEDDING_BACKEND` 유지.
- DB: 21:56 덤프(`pg_restore` 방법 2)로 사전 복원·검증 → 컷오버 때 **노트북 터널을 먼저 내리고**(530 확인) LAN 직결로
  `pg_dump -Fc | pg_restore --clean` 재복원. 노트북 윈도우 portproxy 15432→WSL 5432 + 방화벽 원격 IP를 집컴 하나로 제한(끝나고 닫음).
  public 42 + trash 21 = 63테이블, **public 42개 count(*) 전부 일치**, alembic `20260930_0001`. Arda 덤프는 제외.
- 배포는 `deploy.sh --external-db`를 그대로 쓰지 않고 **cloudflared만 뺀 같은 단계**를 수동 실행 → 내부 검증(Traefik ClusterIP+Host:
  movies·jwks, 파드→lora·Ollama 도달) → 컷오버 때 backend·auth 재시작 후 cloudflared replicas 1. 커넥터 4개(icn01·05·06), 외부 api·auth 200.
- 상시 가동: `.wslconfig` `instanceIdleTimeout=-1`·`vmIdleTimeout=-1`·`memory=9GB`·`swap=4GB`·`autoMemoryReclaim=gradual`,
  작업 스케줄러 `suvisdev-wsl-autostart`(로그온 시 `conhost --headless wsl -e sleep infinity`). docker·k3s·ollama enable, lora linger.
  WSL 종료 → 작업만으로 재기동 시 손대지 않고 외부 200 복구 확인.
- CD 러너 이전: 노트북 `teagy` 중지·등록 해제 → 집컴 `DESKTOP-T89E5ID`(v2.337.0, prod) 등록, 수동 Run workflow
  (run 36874220807) **성공**, api·auth 200.
- 거상 3클라 동시 가동: VRAM 3.9GB/4GB에서도 lora 정상(첫 요청 10s, 이후 2s·67 tok/s), 외부 200.

### 오류·막힌 점 (11)
- 드라이버 572.42(CUDA 12.8까지)인데 WSL CUDA 저장소가 13.3을 깖 → 빌드는 되지만 실행 불가 위험. 윈도우 드라이버 616.92로 올려 해결.
- `.wslconfig` 적용 직후 `ERROR_NO_SYSTEM_RESOURCES`로 WSL 미기동 — 설정을 기본값으로 돌려도 동일, **윈도우 재부팅으로 해결**
  (거상 3클라 가동 중). memory는 11GB→9GB로 낮춤.
- 열린 WSL 창이 없으면 수 분 만에 WSL이 통째로 꺼짐(db 재시작 중 복원 실패로 발견) → idle 타임아웃 2종 -1 + 로그온 작업.
- Ollama가 부팅 직후 GPU 탐색 watchdog 타임아웃(30s×2)으로 CPU 시작 — 사용자 결정으로 CPU 고정해 우연을 설정으로 바꿈.
- `deploy.sh --external-db`는 cloudflared를 replicas 1로 즉시 apply → 컷오버 전 실행하면 노트북과 같은 토큰으로 두 커넥터.
  런북의 "돌린 뒤 scale 0"도 그 사이 창이 생겨 단계 수동 실행으로 회피. (deploy.sh에 터널 제외 옵션 검토 여지)
- 비교 스크립트가 `pg_stat_user_tables.n_live_tup`(통계 추정치)을 써 복원 직후 0·불일치로 보임 → `count(*)`로 교체 후 전부 일치.
- Ollama 설치 스크립트가 `zstd` 없어 실패, 러너가 `libicu` 없어 `config.sh` 즉시 종료(Ubuntu 26.04: `libicu78`·`liblttng-ust1t64`).
- 작업 스케줄러 `-Hidden`은 작업 목록 숨김일 뿐 창은 뜸 → `conhost.exe --headless`로 교체.
- 거상 3클라 + WSL 9GB에서 윈도우 여유 RAM 0.5GB(WSL 페이지 캐시 3.2GB 미반환) → `autoMemoryReclaim=gradual`.
- 하네스 분류기가 sudoers 작성·러너 설치를 막음 → 사용자가 스크립트로 직접 실행.
- 집컴 첫 CD 배포가 **15분**(노트북 2~6분). 원인 미확인 — 러너 체크아웃 첫 빌드 캐시·빌드 중 RAM 7.1/8.7GB·CPU 차 추정. 다음 머지에서 재측정.

### 데이터 (11)
- 운영 DB 노트북 → 집컴(pgvector 0.8.6, 노트북 0.8.5). Redis는 캐시라 미이전.

### 산출물 (11)
- 집컴 이관 스크립트: 윈도우 `OneDrive/Documents/st/집컴이관/`(step1·1b·2·4·4b·10, laptop_open/close_db, pull_db_from_laptop — USB 묶음은 노트북에서 별도).
- 노트북 구성(k3s·db·lora·`~/actions-runner`)은 1~2주 롤백용 보존, cloudflared 0 유지.

---

## 2026-09-30

### 작업 내용
- **웹 인증을 localStorage JWT → httpOnly 쿠키(BFF)로 전환** (보안 백로그: 토큰 localStorage = XSS 탈취 가능).
  코드 완성 + 로컬 런타임 검증 → 프리뷰 사용자 실테스트 → **PR #134 머지(`607d28e`)·Vercel 프로덕션 배포 완료**.
- **v1 마무리 전체 점검**: 백엔드·프론트·아키텍처·mova 운영 하네스·gildle 운영 API·Flutter 앱까지 한 번씩 실행.

### 수정/구현
- **조사(서브에이전트 매핑)**: 토큰 저장소는 `localStorage["suvis_session"].token` 하나. 백엔드는 이미 access+refresh
  발급·`/auth/refresh`·`/auth/logout` 보유(웹은 refresh를 버리고 있었음). 쿠키 세팅은 백엔드가 아니라 same-origin
  Next 프록시가 해야 함(게이트웨이는 다른 도메인). 직결 인증 호출 다수 + 경로 변형 프록시 15개가 범위.
- **서버 BFF**(`08e8c6d`·`39a876c`): `lib/auth-bff.ts`(쿠키 세팅·게이트웨이 대행·`forwardToBackend`·`cookieBearer`),
  `/api/auth/{login,signup,refresh,logout}`, catch-all `/api/backend/[...path]`(쿠키→Bearer + 401 자동 리프레시).
- **클라이언트 배선**(`9a319bb`, 61파일): 세션에서 `token` 제거·`authHeader` 폐기, 직결 호출은 `/api/backend`로,
  개별 프록시 22개는 `cookieBearer`로, 로그인폼 2개는 `/api/auth/login`로, OAuth 프록시는 쿠키 세팅, 로그아웃은
  `logoutSession`(→`/api/auth/logout`). access TTL 7일 유지(쿠키도 7일 → 리프레시 없이 UX 동일, 짧은 TTL은 후속).
- 규칙 문서 갱신: `.claude/rules/api-standards.md` §3·`security/auth.md` §3(3계층 Bearer → 쿠키 BFF).

### 오류·막힌 점
- 로컬 검증 시 dev 서버가 `api.suvisdev.cloud`(클라우드플레어 터널로 노트북에 되돌아옴)를 부르면 **hairpin ETIMEDOUT**.
  → backend(8000)·auth(9000)를 `kubectl port-forward`로 로컬(18000·18009)에 붙이고 dev를 그쪽으로 향하게 해 해결.
- **런타임 검증 성공**(임시 계정 signup→whoami→logout, 검증 후 계정 삭제): 회원가입 201·`{id,username}`만(토큰 없음)·
  sv_access/refresh 쿠키 세팅 → `/api/backend/mova/whoami` 200(쿠키→Bearer 전달·aud=suvis-mova) → 로그아웃 쿠키 삭제.
- tsc·eslint 0. 프리뷰에서 사용자가 로그인·OAuth·SPA 흐름 실테스트 후 머지.
- PR 머지는 하네스 분류기("Merge Without Review")가 막아 사용자가 직접 `gh pr merge 134 --merge` 실행.
- **Flutter 점검이 WSL 경로에서 크래시**: 윈도우 flutter(`C:\src\flutter`)를 `\\wsl.localhost` 경로로 돌리니
  `windows/flutter/ephemeral/.plugin_symlinks` 삭제 실패(errno 145)로 종료 + `analysis_options.yaml`을 멋대로 수정.
  → 수정분 되돌리고 저장소를 `C:\tmp`로 복사해 실행(analyze 0건·test 3/3), 복사본은 키 파일이 있어 즉시 삭제.

- **쿠키 전환 뒤 "로그인돼 보이는데 인증이 필요합니다"**(사용자 제보, mova 채팅 대화 목록): 전환 전에 로그인해 둔 브라우저는
  localStorage 표시만 있고 쿠키가 없다. auth 로그에 배포 후 성공 로그인 0건, 운영 임시 계정으로 쿠키 유 200·무 401 재현.
  쿠키 7일 만료 뒤에도 같은 어긋남이 반복될 구조였다. → `SessionSync`(루트 레이아웃)가 페이지 열 때 `/api/backend/mova/whoami`로
  확인해 401이면 표시를 지운다(만료 access는 catch-all이 refresh). mova 헤더·로그인 버튼이 세션 변경 이벤트를 듣게 함.

- **쿠키 전환 누락 프록시 9개**(사용자 제보: 마이페이지 진입 불가·찜 확인 401): 오전 일괄 치환이 `request.headers.get`만 잡고
  `req.headers.get`을 쓰는 9개(mypage·watchlist 4·reviews 3·dispatch adress search)를 놓쳤다 → 마이페이지가 401 → 세션 정리 →
  로그인 → 다시 401 반복. 전부 `cookieBearer()`로 교체, 전수 grep으로 잔여 0 확인. 소셜 로그인 뒤 사이트 홈으로 가던 것도
  로그인 전 경로를 sessionStorage에 적어 두었다가 돌아가게 수정(`rememberPostLoginPath`/`takePostLoginPath`, 사이트 안 경로만 허용).

- **v1 마감 문서 정리**(사용자 지시 "전부 읽고 바꿔야 할 것 전부"): ① 지킬 블로그 `suvisjk`(jk.suvisdev.cloud) 전 페이지·포스트 31편을
  전부 읽고 현행화 — index·toc·about·overview·mova·gildle·guidelines·schedule·issues·appendix·`_data/project.yml`·CLAUDE.md(초기 스캐폴드
  잔재 제거)·푸터, 09-30 데블로그 추가, 없던 스크린샷 4장을 운영 화면 캡처로 추가. 포스트(그날의 기록)는 고치지 않음. Pages 빌드 성공·실페이지 확인.
  ② 사이트 `/resume` 페이지가 옛 수치(10주·550+·EC2·AWQ·Leaflet)였던 것을 v1 사실로 갱신(캡처 확인).
  ③ 바탕화면 `진수택_이력서_자소서` 전 파일(루트 00~05 md/html/pdf, 09-29_수정본 11개, 면접대비 5개)을 읽고 갱신 — 이전본은
  `_이전본_09-30이전/`에 보관, html 재생성·pdf 재출력, 면접대비는 Arda를 빼고 09-30 사실로(에이전트 운영·도구 10개·쿠키 인증·웹/앱 통일).
  **미확인으로 남긴 것**: 블로그 `_posts/2026-08-28-agent-progress`는 팀 프로젝트(Arda) 글이라 suvisjk 방침("팀 콘텐츠 금지")과 어긋나지만
  사용자 글이라 삭제하지 않고 보고만 함. 이력서의 "(연도 확인)"·Arda 수치는 확인 불가로 그대로.

### 데이터
- 전체 점검 결과(09-30 14시): pytest **1030 passed**·2 skipped·7 deselected / import-linter **6 kept** / tsc·eslint 0 /
  mova 운영 하네스 단일턴 **28/28**·멀티턴 **16/17**(1건은 "9월 30일자로" 날짜 의존 검사 — 오늘이 09-30이라 "오늘"로 답함) /
  gildle 운영 API(routes 3모드·options 4·loops 3·walk/plan·app/version) 200, 보호 엔드포인트 무토큰 401 /
  Flutter `analyze` 0건·`test` 3/3 / 파드 에러 로그 0 / 운영 파드 소스 1280파일이 저장소와 sha1 일치(재배포 불요).
- 운영 라이브 확인: `suvisdev.cloud` `/api/auth/login` 오답 401·`/api/backend/mova/whoami` 무쿠키 401·`/api/auth/logout` 200.
- 세션 마감 시점 운영: main `260758d`(PR #134~#138 머지), Vercel 배포 성공, 백엔드는 재배포 없음(서빙 코드 변경 없음).
- 미처리(이번 세션 이전부터): ruff 린트 11건(UP042×7·B905×2·I001·UP017)·포맷 드리프트 28파일.

### 산출물
- 커밋 `08e8c6d`·`39a876c`·`9a319bb`(+규칙·일지) → PR #134 머지 `607d28e`, Vercel 프로덕션 배포 성공.

---

## 2026-09-29

### 작업 내용
- 사용자 질문 "우리 데이터가 Neo4j에 있어?" → 확인 결과 **없음**. 노트북 k3s `deploy/neo4j`는 replicas 0,
  PVC `neo4j-data`는 21일째 `Pending`(한 번도 바인딩 안 됨 = 기동 이력 없음), 도커 컨테이너·볼륨도 없음.
  백로그의 "Movie 40/Person 427"은 08-04 compose 시절(데스크톱/구 EC2) 기록이고 k3s 이전 때 따라오지 않았다.
  코드 참조는 execsuite PDF 로더의 `neo4j_graphrag.PdfLoader`(DB 미연결)뿐.
- 사용자 결정: **Neo4j는 하지 않는다.**

### 수정/구현
- `k8s/neo4j.yaml` 삭제, `deploy.sh` apply 목록·주석에서 제거, `k8s/README.md` 대응표에 삭제 표기.
- `.env.example`에서 `NEO4J_PASSWORD` 제거(`.env` 값은 그대로 — 쓰는 곳 없음).
- PROGRESS 백로그·`MOVA_POST_V1_ROADMAP.md` 항목 폐기 표기, `MOVA_PORTFOLIO_SUMMARY.md` 기술 표에서 Neo4j 행 삭제
  (운영에 없는 기술을 적어 둔 상태였다). execsuite·ontology의 GraphRAG 설계 문서는 향후 구상이라 유지.

### 오류·막힌 점
- 클러스터의 `deploy/neo4j`·`svc/neo4j`·`pvc/neo4j-data` 삭제는 하네스 자동 모드가 막아 사용자 실행으로 넘김.
  사용자가 `kubectl -n suvisdev delete deploy/neo4j svc/neo4j pvc/neo4j-data` 실행 → 3개 삭제 완료.
  매니페스트가 빠졌으니 deploy.sh가 다시 만들지는 않는다.

- **도커 롤백용 잔여물 정리**(k3s 1단계 3주 무사고): backend·auth 컨테이너는 이미 없었고, 남은 `nginx`
  컨테이너(Exited)·`nginx:alpine` 이미지 삭제. `suvisdev-app:latest`(6.84GB)는 `deploy.sh --build`가 `docker save`로
  k3s에 import하는 원본이자 레이어 캐시라 유지. `arda-*` 컨테이너는 해커톤 금지 규칙으로 미접촉.
- 노트북 `docker-compose.yaml`(untracked)을 **db·redis만** 남기게 축소 — nginx·certbot·backend·auth·pgadmin·
  cloudflared·neo4j 정의가 남아 있어 `docker compose up -d` 한 번이면 k3s와 백엔드·터널이 이중 기동될 수 있었다.
  원본 `~/docker-compose.yaml.bak-20260929`. `compose config --services`=db·redis, `compose ps`가 기존 컨테이너를
  그대로 인식(볼륨 `suvisdev_db_data` 동일) 확인.
- **배포마다 터널 ~10초 530 수정**(`k8s/deploy.sh`): 오늘 배포 직후 api가 530을 냈다. 원인은 cloudflared.yaml
  (데스크톱 보호용 replicas 0)을 그대로 apply → 파드 종료 → `scale --replicas=1`로 재생성하는 순서. `--external-db`
  일 때는 `replicas: 0`을 1로 sed 치환해 apply하도록 변경(치환 대상 줄이 없으면 즉시 실패), scale 줄 삭제. 데스크톱은
  종전대로 0. 검증: `kubectl diff` 무변경 → 배포 중 1초 간격 프로브 **40/40 200**, 터널 파드 이름 동일(재시작 없음).
- k3s의 `service/nginx`는 nginx가 아니라 Traefik을 가리키는 ExternalName 별칭(`nginx-alias.yaml`) — Cloudflare
  대시보드 라우트 `http://nginx:80`을 안 바꾸려고 둔 것. 실제 nginx 프로세스는 어디에도 없다.

- **[오후] 방문자 통계 봇 구분**(사용자 질문 "09-28 방문자가 왜 22명?"): 22명 중 19명이 새 쿠키·0초 체류(핑 1회)·
  11:54~11:59에 8명(12~92초 간격)·14:41~14:44에 5명, 재방문은 본인 1명뿐 → 실사용이 아니라 JS 실행 크롤러·링크
  미리보기(Play Console URL 검증 15:51 커밋 직후 15:56~16:22)·여러 브라우저 테스트(14:35 배포 직후)로 판정. 확정 로그
  (UA)가 없어 구분 기능 추가: 핑 라우터가 `User-Agent`를 받아 `is_bot_user_agent`(bot·crawl·spider·headless·preview·
  facebookexternalhit·kakaotalk·curl…, UA 없음도 봇)로 판정, `visitor_activity.is_bot`·`user_agent`(256자) 컬럼
  (`20260929_0001`). 통계는 사람 기준(지금 접속·오늘·7일·누적), `today_bots`·`today_one_shot`(첫 핑=마지막 핑)·
  일별 `bots`/`one_shot`. 어드민 타일 "오늘 실방문 / 오늘 봇·1회성" + 추이에 봇 점선. 기존 행은 사람으로 간주,
  09-28의 19명은 1회성으로 표시된다. 테스트 +2(UA 규칙·사람/봇/1회성 분리), UA 없는 핑을 사람으로 세던 기존
  테스트 2건은 브라우저 UA를 넘기게 수정(계약 변경). analytics 9 passed.

- **[저녁] 저장소 위생 2건**(코랩 v10 대기 중 병행, 사용자 지시):
  - **ruff 버전 고정**: `pyproject.toml [tool.ruff]`에 `required-version = "==0.16.9"` 추가. uvx가 최신 ruff를 끌어와
    무관 파일 17개를 재포맷한 사고(WORK_LOG_MOVA 09-29 (9)) 방지 — 저장소는 0.16.9 포맷과 일치. 검증: `uvx ruff@0.16.9`
    통과, `uvx ruff@0.16.7`은 "Required version `==0.16.9` does not match" 거부.
  - **ontology api 라우터 lazy import**(`apps/ontology/adapter/inbound/api/__init__.py`): 예전엔 이 패키지 import만으로
    vision·sentiment 라우터가 torch/opencv를 통째로 끌어와 무거운 것과 무관한 테스트까지 느려지고 HF 오프라인에서
    hang했다. PEP 562 `__getattr__`으로 조립을 지연 — `import ...api`는 무거운 모듈 0개 로드, main.py가 각 라우터를
    꺼낼 때만 하위 모듈 import(한 번 만든 라우터는 전역 캐시). 검증: 경량 venv에서 패키지 import 시 `torch not loaded`,
    portfolio 라우터 조립·AttributeError 경로 확인, 포트폴리오 테스트 20 passed.
- **[저녁] 홈 포트폴리오 채팅 후속 질문 검색 보강**(`portfolio_chat_interactor.py`): 검색 임베딩이 현재 발화만 써서
  "gildle이 뭐야?" 다음 "그거 누가 만들었어?"가 맥락을 잃고 엉뚱한 문서를 부르던 문제. `_retrieval_query`가 지시어·
  역참조 표식(`그거`·`아까`·`누가 만들`…)이 있을 때만 직전 사용자 발화를 붙여 임베딩하고, 자기완결 질문("mova는?")은
  그대로 둬 주제 전환 희석을 막는다. LLM 프롬프트의 [대화] 히스토리는 무변경. 테스트 +3(후속 보강·자기완결 미보강·
  히스토리 없음), portfolio interactor 11 passed.

### 산출물
- 커밋 `chore: Neo4j 매니페스트·백로그 정리`, `feat(analytics): 방문자 통계 봇 구분`.
- (미커밋) ruff 버전 고정·ontology lazy import·홈 채팅 후속 검색 보강.

## 2026-09-28

### 작업 내용
- **노트북 C 드라이브 정리(476GB 중 여유 41GB)**: 최대 점유는 WSL `ext4.vhdx` 178GB(홈 100GB — lora_adapters
  45GB·캐시 34GB). 완료: docker 빌드 캐시 25.3GB·미사용 이미지 8.0GB·uv 캐시 12.9GB·npm 캐시 ~3.3GB
  (db·redis·arda-test-db 컨테이너 유지). **대기(사용자 집에서)**: ① LoRA 변환 중간물(f16 GGUF·merged·work
  ~37GB)·폐기 GGUF(09-09·09-17)·데이터셋 원본 `rm`(권한 검사로 사용자 실행) ② Windows `wsl --shutdown` →
  옛 `swap.vhdx`(~9.6GB)·다운로드 v6 zip 삭제 → diskpart `compact vdisk` → `wsl --manage Ubuntu
  --set-sparse true`(이후 WSL 삭제분 자동 반환). **WSL 안에서 지운 만큼은 압축 전엔 C:로 안 돌아온다.**
  재기동 자동화 확인: k3s·ollama·docker enabled, lora-server user unit(Linger=yes), db·redis unless-stopped.
  → **저녁 완료(사용자 실행)**: ① 중간물·09-17 GGUF·Temp 스왑 `rm`(WSL 114G→85G) ② 관리자 PowerShell에서
  `wsl -u root fstrim` → `wsl --shutdown` → `--set-sparse true` → diskpart `compact vdisk`. **vhdx 191G→96.5G,
  C: 여유 55G→143G.** 재기동 후 점검: 파드 3종 Running, lora-server v5 GGUF `model_loaded`, db·redis healthy,
  외부 `api.suvisdev.cloud` 200·`/portfolio/chat` 정답. nginx는 Exited 유지(재부팅 후 되살아나지 않음).
  (`!` 접두 sudo는 터미널이 없어 비밀번호 입력 불가 → `wsl -u root`로 우회.)
- **백엔드 이미지 슬림화 — CPU 전용 torch 전환**(09-11 결정 사항 착수, 사용자 "재빌드 실행해줘").
  파드 안 실측 `torch.__version__=2.12.1+cu126`·`cuda.is_available()=False`, 이미지 14.9GB(docker).
- **"배포 대기" 표기 검증**(PROGRESS에 09-11·09-17부터 남아 있던 것): 파드 안 파일로 직접 확인 —
  `import_router.py` `require_admin` 부착(09-11 보안 🟡), `exaone_small_llm_adapter.py` `exaone3.5:2.4b`
  (09-17 라우터 전환), execsuite PDF 요약 `keep_alive="0"`(09-17 7.8B 온디맨드), `movie_title.py` VO
  (어제 밤 15e6b8a). 09-17 f745447·09-22·09-27 빌드가 전부 포함했다 → PROGRESS 표기 정리.
- 발견: 구 도커 `nginx` 컨테이너가 재부팅 뒤 `restart=always`로 되살아나 `host not found in upstream
  "backend"`로 **크래시루프**(80/443 바인딩 시도). k3s 서비스엔 영향 없지만 문서상 "stop 보존" 상태와
  어긋난다. 하네스가 `docker update --restart=no nginx && docker stop nginx`를 차단(워크로드 간섭 분류)해
  **사용자 직접 실행 필요**.
- 메모리 갱신: 감성 스케줄러 메모를 "수정 완료"로, Arda 금지·Play Console 대기 신규.

### 수정/구현
- `suvisdev/Dockerfile`: `requirements.txt`를 sed로 `whl/cu126→whl/cpu`, `+cu126→+cpu` 치환한 임시 파일로
  pip 설치. **requirements.txt 원본은 데스크톱 `.venv`(학습·GPU 테스트)용 cu126 핀 그대로** — 파일을
  둘로 가르지 않고 이미지 쪽에서만 바꾼다(한 줄, SSOT 유지). CPU 인덱스에 `torch-2.12.1+cpu`·
  `torchvision-0.27.1+cpu`·`torchaudio-2.11.0+cpu` cp313 manylinux_2_28 휠 존재를 먼저 확인.
- bitsandbytes는 유지 — 어댑터가 `cuda`일 때만 쓰고(어제 CPU bf16 분기 추가) 휠 자체는 수십 MB.
  `torch.cuda.*` 비가드 호출은 `_docs/_tmp_h1_exaone_vram_check.py`(문서용 스크립트)뿐이라 런타임 영향 없음.

- **홈 개편 2차 — 07월 컨셉 재혼합**(사용자 "예전 컨셉을 조금 섞어줘, 너무 밋밋하다"): 09-27 구글식
  중앙 정렬(로고→검색창→타일)을 07-29 시점 2열 구조로 되돌리되 기능은 유지. 왼쪽 흰 카드에 로고·소개문·
  `HeritadeHeadline`(콘덴스드 대형 "Simplify Complexity, Scale Without Limits.") → AI 검색창+타일
  (`AppLauncher`, lg에서 좌측 정렬·입력창 배경 `#f4f4f4`로 카드와 대비) → 노란 CTA(`#f0dc3a`
  "Suvisdev 알아보기" → `/contact`). 오른쪽은 홀로그램 마스크 영상 패널(lg 이상), 모바일은 카드 안 compact
  영상. 09-27에 삭제했던 `heritade-headline.tsx`·`hero-image-panel.tsx`를 `git checkout adef914^`로
  그대로 복원(새로 쓰지 않음).
- **mova가 라이트 모드로 뜨는 원인·수정**(사용자 스크린샷 "왜 화이트 모드가 됐나"): mova는 08-28부터
  다크 고정인데 구현이 `MovaThemeSetter`의 `setTheme("dark")`, 즉 **저장된 전역 테마를 바꾸는 방식**이었다.
  메인 사이트는 `SiteChrome`이 경로 바뀔 때마다 `setTheme("light")`로 저장값을 되돌리는데, next-themes는
  `storage` 이벤트로 저장값을 **모든 탭에 동기화**한다 → 스크린샷처럼 홈 탭과 mova 탭을 같이 열면 홈 탭이
  저장값을 light로 쓰는 순간 mova 탭까지 라이트로 뒤집힌다. 수정: `components/theme-provider.tsx`가
  `usePathname`으로 `/mova/**`일 때 `forcedTheme="dark"`를 준다(저장값 불변, 탭 간 간섭 없음, next-themes
  0.4.6 소스에서 `forcedTheme ?? theme` 적용 확인). `MovaThemeSetter`는 불필요해져 삭제. 검증: `next dev`
  SSR HTML의 next-themes 초기화 스크립트 인자가 `/mova`에선 `"dark"`, `/`에선 `null`.
  → **이어서 사용자 결정 "변경하는 걸 없애고 메인은 화이트, mova는 블랙으로 고정"**: `forcedTheme`를
  `/mova/**`→dark, 그 외→light로 **항상** 주고, 테마를 바꾸던 코드를 전부 삭제 — `SiteChrome`의
  `setTheme("light")` effect, gildle 랜딩 헤더의 `ThemeToggle`, `components/theme-toggle.tsx`. 이제
  `useTheme`·`setTheme` 호출처가 저장소에 없다(저장값·localStorage는 읽지도 쓰지도 않음). SSR 확인:
  `/`·`/gildle`=`"light"`, `/mova`=`"dark"`.
- **홈 AI 채팅이 "길들"을 모름**(사용자 "너가 안 가르쳤니"): 색인 126청크 중 `길들` 포함 0건, `Gildle` 26건 —
  프로필·지킬 어디에도 한국어 이름이 없었다. `datasets/portfolio_corpus/profile.md` Gildle 항목에 "Gildle(길들)"
  이름 유래·계절 모드·Flutter 앱·스토어 심사 대기를 보강하고, **파드에서 리셋 없이 프로필만 재색인**
  (`datasets/`는 hostPath라 호스트 편집이 바로 보임, `python scripts/ingest_portfolio_docs.py
  datasets/portfolio_corpus` → 5청크 upsert, 지킬 청크 보존). 실호출 "길들은 뭐야" → 이름·유래·3축 점수·심사
  대기까지 정확히 답함.
- **재빌드 찌꺼기 정리**(사용자 지시): 도커 빌드 캐시 27.8GB → 7.8GB(구 cu126 pip 레이어 13.3GB는 `until` 필터에
  안 잡혀 id 지정 삭제, 오늘 레이어 5.2GB는 보존), containerd 미사용 이미지 `crictl rmi --prune`(구 cloudflared
  다이제스트 삭제. **주의: pause 이미지도 같이 지워져 즉시 재pull**해 복구 — 다음엔 prune 대신 대상 지정).
  댕글링 이미지는 0. 디스크 168G → 142G 사용.
- **홈 2차 개편 정정**(사용자 "디자인을 그대로 가져오라는 게 아니야, 심플하게 가는데 포인트만"): 2열
  카드·영상 패널을 걷어내고 09-27 중앙 구조(로고 → AI 채팅 → 타일)로 복귀. 포인트만 채택 — 콘덴스드
  디스플레이 헤드라인("Simplify Complexity, Scale Without Limits." 회색/검정 교차, 크기 축소), 검색창
  포커스 테두리·"Suvisdev 알아보기" 화살표 원에 노란 악센트(`#f0dc3a`). 복원했던 두 컴포넌트는 다시 삭제.
- **홈 채팅 UX**(사용자 제안): 대화 패널을 입력창 **위**에 쌓는다(메시지 위·입력 아래 관례).
- **앱 타일 라벨**(사용자): 카탈로그에 `kind` 추가 — mova·gildle "개인 프로젝트", ARDA "팀 프로젝트 · 원티드
  해커톤 출품작". `/apps` 페이지는 같은 데이터를 쓰지만 라벨은 홈 타일에만 표시.
- **홈 타일 후속**(사용자): 헤드라인·"알아보기" CTA 삭제, 영문 부제 줄 삭제(준비 중은 gildle에만), 팀
  프로젝트 **'약속'(알약 식별, https://www.seuk.cloud/) 카드 복원** — 08-26 SEUK 카드로 교체되며 지워졌던
  항목·이미지(`apps-yaksok.jpg`)를 git에서 되살림. `/apps` 페이지에도 같은 데이터로 노출.
- **mova 채팅 스크롤 클로드식 전환의 후속 버그 수정**(사용자 "채팅창이 이상해졌어"): 입력창이 사라지고 큰
  빈 영역이 생김. 노트북엔 브라우저가 없어 **Playwright+Chromium을 스크래치에 설치**(누락 `libasound2`는
  `apt-get download`+`dpkg -x`로 로컬 추출, `LD_LIBRARY_PATH`)해 프로덕션 빌드(`next start`)로 재현·실측:
  ① 익명 채팅 래퍼에 `min-h-0 overflow-hidden`이 없어 리스트가 콘텐츠만큼 자라고, 스페이서가 그 높이를 기준
  으로 또 커지는 되먹임(리스트 7,205px→152,946px) ② 근본은 mova 레이아웃 루트가 `min-h-dvh`(auto 높이)라
  `flex-1 min-h-0` 체인이 뷰포트에 안 묶임(루트 1,130px > 900px). 수정: 스페이서 상한을 `min(리스트,
  뷰포트)`로, 익명 래퍼에 제약 추가, **채팅 페이지 높이를 `calc(100dvh − 헤더)`로 명시**(헤더 실측 데스크톱
  57px·모바일 86px). 재검사: 리스트 769px 고정, 입력창 826~900px, 2턴째 내 말풍선이 상단(scrollTop 622).
- **약속 카드 라벨** "팀 프로젝트 · 문화체육관광 해커톤 출품작"(처음 "충붕"을 충북으로 잘못 해석했다가 사용자 정정).
- **전체 파이프라인 점검**(사용자 "파이프라인 점검하고 테스트 한 번씩"): 백엔드 전체 pytest **892 passed /
  3 failed**(실패 3건은 `test_market_reviews` 라우터 DB 의존 기존 건) · ruff·format·import-linter(6 kept)
  통과 · env drift 정상 · 파드 3종 Running, lora-server(v5 GGUF)·ollama 7.8B 상주 · API 스모크(mova 목록·
  gildle 버전·경로 31노드 1.18km·루프 3후보·포트폴리오 채팅) 정상 · 스케줄러(랭킹·감성·KOFIC 8편·에디터
  리뷰) 가동. **프로덕션 E2E(Playwright)**: 홈 타일 4개+라벨, 홈 채팅 "길들은 뭐야" 정답, mova 예매 채팅에
  롯데 회차 링크 6·시간표 링크 2·네이버 극장 링크 4·입력창 하단 고정(900/900), 길들 지도 두 번 클릭→경로
  2.4 km·33분 카드. **길들 프로덕션 지도 초기 버그**: 네이버 SDK가 컨테이너에 `position:relative`를 인라인
  강제해 `absolute inset-0`이 무효(높이 0) → `h-full w-full`로 수정·재배포·실측(789px, 타일 36장).
  관찰: 에디터 리뷰 스케줄러 오늘 주기 "생성 0 / 대상 15"(Gemini SKIP·기사 부족 추정, 오류 로그 없음).
- **실패 3건·스킵 2건 후속**(사용자 "테스트해보고 이상 있으면 수정"): 실패 3건은 `test_market_reviews`가
  08-31에 추가된 감성 분석 BG 의존(`get_review_sentiment_backfill_use_case`)만 오버라이드하지 않아 실제
  provider가 DB 세션을 만들다 죽던 것 → `_FakeSentimentBackfill` 오버라이드 추가, 25/25 통과, 전체
  **895 passed / 0 failed**. 스킵 2건(gildle 스크립트, shapely)은 컨테이너에 shapely 임시 설치 후 실행
  → 10/10 통과, 코드 이상 없음(서빙 이미지에 shapely를 넣지 않는 방침은 유지).
- **홈 AI 채팅 범위 제한**(사용자 "나에 관한 질문 말고는 대답하지 말아야"): 검색 top1 점수가 주제 밖(날씨·레시피
  0.31~0.51)과 주제 안(학력·mova 0.41~0.64)이 겹쳐 임계값으로는 못 가른다 → 시스템 프롬프트 규칙 0(범위 판정)
  + 범위 밖이면 `[범위밖]`만 출력 → 인터랙터가 고정 거절 문구로 치환. 실측 10문항(주제 안 4·밖 6) 모두 의도대로.
- **ARDA 지킬 색인**(사용자 "아르다도 지킬 있잖아"): `Seuk-Team/jekyll`(ats.suvisdev.cloud) 공개 저장소를
  스크래치에 클론, 민감 패턴 검사(이메일·IP·키 0건) 후 `datasets/arda_jekyll/`(gitignore)에 복사해 파드에서 색인.
  **사고**: 청크 ID가 `portfolio:<파일명>#n`이라 ARDA의 index·overview·devlog 등이 suvisjk 같은 이름 청크를
  덮어씀(126+115→224) → 색인 스크립트에 `--ref-prefix` 추가, suvisjk도 `datasets/suvisjk_jekyll/`(gitignore)에
  사본을 둬 파드에서 `--reset` 전체 재색인: 프로필+suvisjk 162 + ARDA(`portfolio:arda/…`) 115 = 277청크.
  "ARDA 기술 스택·일정·어려웠던 점" 지킬 근거로 답함. 문서 갱신 시 두 사본을 다시 복사하고 스크립트 docstring
  명령 두 줄 실행.
- 홈 로고 이미지 제거(사용자) — 제목 "Suvisdev" 텍스트만.
- **홈 채팅 "학력" 오답**: ARDA(채용 ATS) 지킬에 "지원자 학력·이력서" 청크가 많아 프로필 학력 청크가 상위 6개에서
  밀려남 → 검색 풀 30개에서 프로필 청크 상위 2개를 항상 근거에 포함. 포트폴리오 하네스 11/11.
- **우하단 플로팅 채팅 버튼 삭제**(사용자 스크린샷 지시): `site-chrome.tsx`의 `SuvisChatPanel` 마운트
  제거 + 유일 사용처였던 `components/gemini-chat-panel.tsx` 삭제. 이 패널이 부르던 `/api/v1/langchain/chat`
  프록시는 다른 화면(`/langchain/chat`)이 쓰므로 그대로 둠.

### 오류·막힌 점
- 노트북엔 `node_modules`·pnpm이 없다(09-22 ⑳ corepack 문제) → `npx -y pnpm@10 install --frozen-lockfile`로
  설치(`node_modules`는 gitignore). 이후 `tsc --noEmit` 0건·eslint 0건·prettier 정리·`next dev`로 SSR HTML
  실측(헤드라인·영상·CTA·타일 존재, `bottom-4 right-4` 버튼 부재).
- 이미지엔 `nvidia-nccl-cu12`·`nvidia-ml-py` 두 패키지가 아직 남는다(torch cpu 휠이 아닌 다른 의존이
  끌어옴, 수백 MB) — 추적 안 함.

### 데이터
- 없음.

### 산출물
- **이미지 재빌드 결과**: 전체 5m59s(pip 168s·export 105s), 도커 이미지 **14.9GB → 6.83GB**, containerd
  압축 **4.5GiB → 1.7GiB**, pip 레이어 9.01GB → 3.72GB. 파드 `torch 2.12.1+cpu / torchvision 0.27.1+cpu /
  torchaudio 2.11.0+cpu`, `cuda.is_available()=False`(종전과 동일). 검증: mova 단일턴 23/23·멀티턴 12/12,
  `/portfolio/chat` 15.9s 정상, gildle `/api/gildle/routes` 5.5s 정상, `/mova/movies` 200, echo·convnext
  어댑터 import 정상, 파드 RSS 932Mi.
- (커밋 대기) `suvisdev/Dockerfile`, `suvis/app/page.tsx`, `suvis/components/home/{app-launcher,
  heritade-headline,hero-image-panel}.tsx`, `suvis/components/site-chrome.tsx`, `theme-provider.tsx`,
  `app/mova/layout.tsx`, `app/gildle/page.tsx`, 삭제 `gemini-chat-panel.tsx`·`mova/mova-theme-setter.tsx`·
  `theme-toggle.tsx`,
  `suvisdev/datasets/portfolio_corpus/profile.md`.

---

## 2026-09-27

### 작업 내용 (저녁 — 저장소 전체 데드 코드·낡은 이름 정리, 사용자 지시)
- "qwen은 어디서 쓰나 → 전부 EXAONE·Gemini 아니냐"에서 출발해 "죽은 경로·오류 코드·낡은 코드·안 쓰는
  코드 전부 정리"로 확장. 스캔 도구: import 문 기준 미참조 모듈 스캐너(스크래치 스크립트)·vulture(신뢰도
  60/80)·프론트 knip. **후보마다 클래스·함수명까지 grep으로 참조를 재확인**하고 지웠다.

### 수정/구현
- **Qwen 명칭 제거**(실체는 09-17부터 exaone3.5:2.4b): `qwen_llm_adapter`→`exaone_small_llm_adapter`
  (`ExaoneSmallLlmAdapter`), `qwen_intent_classifier`→`llm_intent_classifier`(`LlmIntentClassifier`),
  `qwen_harvester_command_parser`→`llm_harvester_command_parser`, DI `get_exaone_small_llm_port`. 문서·주석·
  테스트 파일명 동반 갱신. 비전 MCP 에이전트 기본 모델 `qwen2.5:1.5b`(Ollama에 없어 404)→exaone 2.4b로
  바꿨다가 아래 정리에서 파일 자체 삭제.
- **삭제(백엔드 94파일)**: titanic "미구현" 스텁 30(추상 ORM·매퍼·엔티티 10종×3) · viewer 구 로그인·
  회원가입 체인 12(09-11 언마운트; `login_pg_repository`·스키마·DTO는 OAuth·테스트가 써서 유지) ·
  mova DTO로 대체된 엔티티 14·VO 7·platform_* 스키마/ORM/DTO 9·`pg_session.py` · execsuite piper_* MCP
  스텁 5+토폴로지 · ontology 미등록 MCP 에이전트 3(`sentiment_analysis_mcp_server`·`sentiment_echo_agent`·
  `vision_genre_agent`) · dispatch `DetectiveWatsonWatcherHub`+하네스 · gildle `KakaoGeocodingAdapter`·
  `ImportTreeSegmentInteractor`·`route_request/result_orm`·`RouteResponseSchema` · `model_servers/awq_server`.
- **삭제(심볼)**: `TreeSegmentRepository.save_many`(포트·CSV·PG·페이크·테스트), mova 미사용 스키마 클래스
  10(`MarketChatSchema`·`RankingBulkSchema`·`*CreateSchema` 등), auth `Permission`/`ROLE_PERMISSIONS`/
  `has_permission`·`OAuthAdapter` Protocol.
- 마이그레이션 `20260927_0002`: 0행·미참조 `route_requests`·`route_results` 드롭(downgrade는 0b92552ee0d7
  정의 복원). alembic env·`test_orm_schema` 갱신.
- **유지(의도적)**: `apps/sample`(문서화된 스켈레톤), contents K리그 ORM 4(테이블 존재·alembic 등록),
  `NetworkXRouteGraphAdapter`(동치 검증 스크립트), `SampleWalkGraphSource`·`OsmWalkGraphAdapter`(배치 스크립트),
  `VisionS3Repository`(S3 대안 어댑터), `_validate_email`(pydantic validator — vulture 오탐).
- **프론트(suvis, knip)**: 미사용 파일 64 삭제 — 구 홈 컴포넌트 4(09-27 개편 전 `apps-grid`·
  `featured-carousel`·`hero-jarvis-panel`·`quick-info-bar`), `mova-section`·`project-card`·`auth-open-link`,
  mova `genre-catalog`·`genre-onboarding`·`preferred-genres-badge`·`promo-banner`, shadcn ui 50(설치만 되고
  미사용), `hooks/use-*` 중복. 외부 미사용 export 21은 `export`만 떼고, eslint `no-unused-vars`가 잡는
  최상위 선언 15만 삭제(내부 참조 타입을 지웠다가 되돌린 뒤 이 방식으로 재작업). `package.json`
  미사용 의존성 35 제거(radix 24·zod·react-hook-form·date-fns·sonner·vaul 등) → `pnpm install
  --lockfile-only`(npx pnpm@10, lockfile −1,466줄). tsc·eslint 0, prettier 적용.
- 검증: 백엔드 755 passed(스크래치 venv에 boto3·ollama·langchain-core 추가) · ruff·lint-imports 통과 ·
  라우터 패키지 import 전수 확인. **배포 후** 파드에서 `alembic upgrade head`(→`20260927_0002`), mova 멀티턴
  12/12·단일턴 23/23, gildle `app/version`·`graph-edges`·`routes` 200, 파드 import 오류 없음.

### 하네스(문서) 정정 — "헥사고날·클린은 전면, DDD는 필요한 곳에만"
- 사용자 질문 "DDD까지 쓸 필요는 없는 거지?" → 아키텍처 감사 결과로 답하고 하네스를 실제에 맞게 고쳤다.
  `suvisdev/CLAUDE.md` **§P 신설**(도메인 객체를 두는 기준 3가지 + 두지 않는 경우 + 인터랙터 예외 규칙),
  §K 표에 "규칙 없는 엔티티 생성 금지"·"앱 예외→라우터 변환" 반영. `suvis` ponytail 스킬·하네스 문서 2개의
  "hexagonal DDD" 표현 정정. 감사 수치: 인터랙터→ORM 0, 도메인→외부 0, 라우터→저장소 1(계약상 허용),
  인터랙터 HTTPException 3파일(gildle 2 수정, mova games 1 잔여).

### 오류·막힌 점
- `\bOrchestrator\b`·모듈명 일괄 sed가 무관 문서까지 바꾸는 사고 2회(execsuite harness-lab 문서, 내부
  참조 타입 삭제) → 되돌리고 범위를 좁혀 재적용. **일괄 치환은 파일 목록을 먼저 보고 건다.**
- `pkill -f <스크립트명>`이 자기 셸을 죽임(명령줄에 같은 문자열). 백그라운드 작업은 PID로 관리할 것.
- `pnpm`이 WSL PATH에 없음 — `npx --yes pnpm@10`로 대체(lockfile v9 유지).


### 작업 내용 (메인페이지 — 구글 시작화면식 개편)
- 사용자 요청: 메인을 크롬 새 탭처럼 "로고 → 검색창 → 앱 아이콘 격자"로. 격자에는 **mova·gildle·팀
  프로젝트 arda 3개만**(나머지 라우트는 본인 전용이라 비노출, 소개 문구·정보 페이지 링크 불필요).
- 함께 제안된 "나에 대해 답하는 챗봇(오케스트레이터·학습)"은 이번 범위에서 제외 — 근거 문서 총량이
  지킬 46KB + 이력서 16KB ≈ 3~4만 토큰이라 파인튜닝·RAG·오케스트레이터 없이 **단일 Gemini 호출에
  문서 전문 주입**이면 충분하다고 정리. 착수 전 결정 필요: 공개 문서 범위(연락처 등), 익명 엔드포인트
  레이트리밋(저장소에 아직 없음), mova 우선순위와의 시간 배분.

### 수정/구현
- `suvis/app/page.tsx` 재작성: 로고(`suvis-logo.png`, 722×761 아이콘형이라 48px + "Suvisdev" 텍스트) +
  `AppLauncher`. 데이터는 `lib/apps-catalog.ts`의 `APPS_CATALOG`+`TEAM_PROJECTS`를 그대로 합쳐 씀(새 데이터 없음).
- `suvis/components/home/app-launcher.tsx` 신설(클라이언트): 검색창은 앱 이름(한·영·팀명) 필터, 엔터로
  첫 매치 이동(외부 URL은 새 탭). 타일은 카탈로그 커버 이미지를 원형으로, `available=false`(gildle)는
  부제 자리에 "준비 중". 기존 `components/home/apps-grid.tsx`(미사용, 하드코딩 2개)는 데이터가 카탈로그와
  달라 재사용하지 않고 그대로 둠(이전부터 데드 코드 — 과제 밖).
- 삭제: `heritade-headline.tsx`·`hero-image-panel.tsx`(page.tsx에서만 쓰이던 구 히어로).
- 검증: `pnpm type-check`·`pnpm lint` 통과, `next dev -p 3999`로 `/` 200 + Mova·Gildle·ARDA·검색창·"준비 중" 렌더 확인.
  (`pnpm`은 PATH에 없어 `npx pnpm`으로 실행.)

### 산출물
- 커밋 `adef914`(홈)·`a88c48b`(노트북 폴백)·`2ec9c34`(문서), main 푸시 → Vercel 자동 배포.
  푸시 약 60초 뒤 `https://suvisdev.cloud`에 새 홈(검색창·3타일) 반영 확인. 미푸시로 쌓여 있던
  09-17~09-23 커밋 16개(`d0fd885`~`34181a4`)도 이번에 함께 올라갔다.


### 작업 내용 (추가 — 홈 입력창을 AI 채팅으로: 포트폴리오 문서 RAG 챗봇)
- 사용자 정정: 홈 입력창은 앱 검색이 아니라 **클로드·제미나이처럼 AI가 붙은 대화 입구**이고, 오케스트레이터는
  "지금 쓰는 7.8B"(노트북 ollama `exaone3.5:7.8b`). 결정 3건: 자료는 공개용 세트만·개인정보는 이름/학력 수준·
  누구나 + IP 레이트리밋. "파인튜닝 필요하면 코랩" — 이번엔 불필요(근거 주입 RAG).
- 조사(Explore 에이전트 2건)로 확정한 설계: **새 앱 없음**. 문서 RAG 스택(EmbeddingPort·pgvector `hub_knowledge`·
  HubLlmPort·FallbackHubLlmAdapter)이 전부 ontology(Hub)에 있고 `source` 칼럼으로 분리되므로 ontology에
  `portfolio` 유스케이스·라우터를 얹고 `source='portfolio_doc'` 행으로 색인. **마이그레이션 0건**. 도구 호출 루프도
  없음 — EXAONE 3.5 템플릿에 tool 형식이 없고(`ollama show --template` 실측) 답의 근거는 전부 문서라 매 질문
  검색→근거 주입이 더 단순·안정. 계획서 `suvisdev/_docs/plans/2026-09-27-portfolio-chat.md`.
- 7.8B 실측(설계 전): num_ctx 8192에서 5.7GB, lora-server(2.4GB)와 동시 상주 가능(합 7.8/8.2GB), 콜드 5s·근거
  2,240토큰 응답 7s. **ollama 기본 num_ctx 4096이라 근거가 잘림** → 오케스트레이터에 `num_ctx` 옵션 추가가 필수였음.

### 수정/구현 (추가)
- `core/lol/t1_mid_faker_orchestrator.py`: `generate(..., num_ctx=None)` + 본문 조립 `_build_body` 분리(테스트 가능).
- ontology 신규: `exaone_llm_adapter.py`(7.8B·temperature 0·num_ctx 8192·keep_alive 5m, FakerOrchestratorError→
  HubRagError로 감싸 폴백이 걸리게), `portfolio_chat_dto.py`(Command.from_schema/Dto.to_schema lazy import),
  `portfolio_chat_use_case.py`, `portfolio_chat_interactor.py`(top-6·유사도 0.15 컷·근거 없으면 LLM 미호출 고정 답·
  히스토리 6턴·시스템 프롬프트에 연락처 금지 규칙), `portfolio_chat_schema.py`(message 1~1000·history≤10),
  `rate_limit.py`(mova 것 복제 — Spoke import 금지), `portfolio_chat_router.py`(`POST /portfolio/chat`, 업스트림
  오류는 일반 문구+로그), `portfolio_chat_provider.py`(`PORTFOLIO_LLM_BACKEND` exaone(기본, Gemini 폴백)/gemini).
  `api/__init__.py`에 `portfolio_router`, `main.py`에 prefix 없이 include.
- `scripts/ingest_portfolio_docs.py`: md → front matter/HTML 주석 제거 → `## ` 단위 청크(1500자 초과 재분할·200자 미만
  병합·20자 미만 폐기) → `HubRagInteractor.ingest_movie`(범용 upsert) → `portfolio:<stem>#<n>`. `--reset/--dry-run`.
- `datasets/portfolio_corpus/profile.md`: /resume 공개 페이지에서 옮긴 프로필(이름·학력·교육·프로젝트·기술 스택),
  **전화·이메일 제외**. 1차 색인 뒤 "학력이 어떻게 돼?"가 Gildle 청크(0.41)를 잡길래 학력 절을 독립 청크로
  보강(0.43~0.51로 1위 회복). 청크 제목이 임베딩에 같이 들어가므로 절 제목이 검색어와 맞아야 한다.
- 테스트 4파일 16건 신규(오케스트레이터 본문 3·인터랙터 5·스위치 4·라우터 5 — 429 포함). ontology+core/lol 전체
  119 passed. ruff·mypy(내 파일)·lint-imports 6/6·`import main`·env drift 통과.
- 프론트: `app/api/portfolio/chat/route.ts`(프록시, 무인증), `lib/portfolio-api.ts`(`sendPortfolioChat`,
  `safeApiErrorMessage`), `components/home/portfolio-chat-panel.tsx`(표시 전용), `app-launcher.tsx`를 필터→채팅
  전송으로(낙관적 추가·실패 롤백·IME 가드). type-check·lint·prettier 통과.

### 오류·막힌 점 (추가)
- 노트북엔 pytest 환경이 없다(프로젝트 `.venv`는 gildle용 슬림). 스크래치 `uv venv`에 경량 의존성 + CPU torch
  계열로 구성 — ontology `api/__init__.py`가 비전 라우터를 즉시 import해 라우터 테스트만 돌려도 torch·ultralytics·
  peft까지 필요했다(mova/analytics는 lazy `__getattr__`라 이 문제가 없음. 손대지 않음, 후보로 기록).
- 호스트 색인 실행에 `psycopg-binary` 필요(없으면 "no pq wrapper").
- `check_env_drift.py`는 이전부터 exit 1(REDIRECT_URI·PGADMIN 등 7키). 새 PORTFOLIO_* 3키는 `.env`에 명시.

### 데이터 (추가)
- `hub_knowledge` `portfolio_doc` **124청크**(profile 4 + 지킬 about/overview/mova/gildle/devlog + `_posts` 26편).
  bge-m3(ollama) 임베딩, 실패 0. 재색인은 `--reset`.

### 산출물 (추가)
- 백엔드 `./k8s/deploy.sh --external-db --build` 배포, 운영 스모크(NodePort): "만든 앱"(콜드 10.3s, 근거 6청크로
  Mova·Gildle·suvisdev.cloud 정확) · "학력"(5.5s, 경상대 건축공학과 자퇴·하이미디어 과정) · "전화번호"(1.3s,
  "Contact 페이지 참고, 공개되지 않음") · "오늘 날씨"(2.4s, 자료에 없음). **mova 23질의 회귀 23/23 유지**(7.8B
  상주 중 VRAM 7,833/8,188MB, 2.4B 라우터는 밀려났다 재로드).
- 커밋 `4c8b33b`(ontology 백엔드)·`b9b2127`(프론트)·`96122b9`(문서), main 푸시 → Vercel 45초 뒤 반영.
  프로덕션 사이트 프록시 경유 왕복 확인: "Gildle은 어떤 앱이야?" 16.3s(터널+콜드 로드, 근거 3청크로 A*·환경 점수·
  시즌 가중치까지 정확). 사용자 질문 "v6 필요?"에 대한 조사: 09-22 이후 운영 chat 234행 중 고유 질의 40개
  (대부분 하네스), 0편 응답 0건 — 실사용 로그가 학습 재료가 될 만큼 없어 v6 보류(`[M]` 09-27 참고).

### 작업 내용 (추가 — 페르소나 Suvisdev · 답변 마크다운 렌더링)
- 사용자 요청: 봇 페르소나를 **Suvisdev**로("수택의 '수' + 자비스의 '비스'"). 이어서 답변에 `**굵게**`·`[링크](url)`가
  원문 그대로 보이는 캡처 → "AI에 적용 안 되는 부분 다 찾아서 적용".
- 반영: 시스템 프롬프트에 이름·유래·말투(자비스처럼 차분·정중) + **허용 서식 규칙 5번**(굵게·글머리·번호·링크만, 표·
  제목·코드블록·이미지 금지 — 렌더러 지원 범위와 일치). 고정 답에도 자기소개. 프로필에 "Suvisdev라는 이름과 AI
  비서" 절 추가(→ "이름 뜻이 뭐야?" 답 가능). 주소는 전부 `https://` 전체 URL로.
- 프론트 `components/home/chat-markdown.tsx` 신규(의존성 없음, react-markdown 미설치 실측): 굵게·링크·bare URL·
  인라인 코드·글머리/번호 목록·문단, `#` 제목은 굵은 줄로 강등. 링크는 새 탭. **스킴 없는 링크
  (`[주소](suvisdev.cloud/mova)` 실측)는 https://를 붙인다.** 사용자 말풍선은 원문 그대로. 입력창 placeholder·로딩
  문구에 Suvisdev. esbuild 번들 + `renderToStaticMarkup`으로 렌더 결과 검증(tsx 직접 실행은 JSX 설정으로 실패).
- 재배포·스모크: "너 이름이 뭐야? 이름 뜻도" → 유래를 정확히 설명, "Mova는 무슨 프로젝트야?" → 굵게·링크 서식 사용.
  Vercel 반영 확인. 커밋 `f51c616`(페르소나·렌더러) + 후속(링크 보정·프로필 URL·문서).

### 조사 (추가 — "mova 리뷰 크롤링 계속 되고 있나?")
- "리뷰 크롤링"의 실체는 `editor_reviews_scheduler`(24h 주기, 구글 뉴스 RSS 제목+요약 → Gemini 3~4문장 → "Mova
  에디터" 계정 리뷰). **돌고 있다**: 최근 주기 "생성 2 / 대상 15", 최근 14일 일별 1~20건(09-14~09-26). reviews 417건
  중 에디터 209건, **에디터 리뷰 없는 영화 3,209편** — 주기당 대상 15편이라 이 속도면 200일 이상.
- **`review_sentiment_scheduler`는 전부 실패 중**: "주기 완료 succeeded=0, failed=50", 원인
  `'frozenset' object has no attribute 'discard'`(Echo 감성 모델 로드 단계, transformers 4.47.1 핀과 최신 peft/torch
  조합 의심). 감성 미분석 리뷰 209건 = 에디터 리뷰 전부(자동 별점도 안 생김). 백로그 등록, 수정은 미착수.

## 2026-09-22

### 작업 내용 (인프라 — 배포 스크립트 이미지 정리 · 무료 호스팅 검토)
- `k8s/deploy.sh` 빌드 뒤 이미지 정리 추가: `docker image prune -f`(dangling만) +
  `docker builder prune --max-used-space 20GB`. **`crictl rmi --prune`은 쓰면 안 된다** —
  방금 import한 이미지를 미참조로 보고 지워 rollout이 `ErrImageNeverPull`로 죽는다
  (실측 116분 Pending). 실제로 쌓이는 건 dangling이 아니라 빌드 캐시(0.8→15.3GB).
- 사용자 질문 "Cloudflare만으로 서버 가동 / 무료 호스팅" 실측 근거 답변: 이미지
  **14.8GB**(ontology·vision·titanic의 torch·ultralytics 포함), 백엔드 RAM 980Mi,
  DB **121MB**. Cloudflare는 터널일 뿐 서버가 아니고 Workers/Containers로는 현재
  스택(pgvector·커스텀 LoRA) 불가. 무료 후보는 Oracle Always Free ARM(24GB)+Neon
  (pgvector)+Gemini, 단 mova+auth만 추려 이미지를 1GB 아래로 줄이는 게 전제. GPU
  무료 상시는 없음 — 서빙 이전 시 EXAONE→Gemini 방향과 같아 폴백 구조로 흡수.

### 오류·막힌 점
- 실행 중인 `deploy.sh`를 편집해 bash가 바뀐 파일을 스트리밍으로 읽다 line 61 문법
  오류 → apply 미실행, 직접 `kubectl apply` + rollout으로 복구. 배포 중 스크립트
  수정 금지.

### 산출물
- `k8s/deploy.sh`(prune 단계·주석), `susu/android/.gitignore`(google-services.json 제외).

### 작업 내용 (밤 — susu: 네이버 지도 Client ID 주입)
- 사용자가 바탕화면 `길들/네이버 클라우드 플랫폼.txt`에 NCP Maps Client ID를 받아 둠 →
  `susu/dart_defines.json`(gitignore 추가)에 넣고 `--dart-define-from-file`로 주입.
  `.env`의 `NAVER_CLIENT_ID`는 **네이버 로그인(OAuth)** 키라 지도와 별개 — 혼동 주의.
- `lib/core/config/env.dart` `AppConfig.naverMapClientId` + `lib/main.dart`에서
  `FlutterNaverMap().init()`(값 비면 건너뜀). 매니페스트 meta-data는 값이 소스에 박혀
  넣지 않음. 가이드 `GILDLE_APP_SETUP_GUIDE.md` §1-3 실제 방식으로 갱신.
- 검증: Windows Flutter(`C:\src\flutter`)를 WSL에서 `cmd.exe /c "pushd \\wsl.localhost\…"`로
  호출해 `pub get`(flutter_naver_map 1.4.x 잠금 반영) + `flutter analyze` — 신규 오류 0.
  기존 경고 3(`main.dart` key 파라미터)·오류 1(`widget_test.dart` MyApp)은 이전부터
  있던 것. `pub get`이 `analysis_options.yaml`을 자동 수정한 건 되돌림. Windows 플러그인
  심볼릭 링크 `ERROR_ACCESS_DENIED`는 데스크톱 타깃 전용이라 Android 빌드와 무관.
- ~~남은 콘솔 발급: Firebase~~ **자정 무렵 둘 다 받음** — `google-services.json`(프로젝트
  `gildle`, 패키지 `cloud.suvisdev.gildle` 일치 확인) → `susu/android/app/`(gitignore),
  서비스 계정 키 → `~/secrets/gildle-fcm.json`(chmod 600, 저장소 밖). Gradle에
  google-services 플러그인(Kotlin DSL: settings + app) 추가, 디버그 APK 빌드로 검증.
  FCM 런타임(initializeApp·토큰 등록·백엔드 발송)은 지도 화면 세션에서 배선.
  `v-world.txt`의 브이월드 키는 이미 `.env`(`VWORLD_API_KEY`)에 같은 값이 있음.

### 작업 내용 (새벽 — 릴리스 서명 키 · APK 빌드 · deploy.sh 검증)
- **APK 빌드가 WSL 경로에서 안 되는 원인**: Windows flutter를 `\\wsl.localhost\…` UNC 경로에서
  돌리면 "Waiting for another flutter command to release the Swift Package Manager lock"에서
  영원히 대기(잠금 보유 프로세스 없음 — UNC 파일 잠금 문제). **`C:\Users\suteagy\gildle-build\susu`
  로 rsync(build·.dart_tool 제외) 후 빌드하면 정상**. 디버그 APK 242MB 빌드 성공 →
  바탕화면 `길들/gildle-debug-20260923.apk`. Firebase 플러그인·google-services.json 반영 확인.
- **릴리스 서명 키 생성**: 사용자는 "받은 적 없다"고 했는데 받는 게 아니라 만드는 것. WSL엔
  JDK가 없어 `keytool` 부재 → Windows Flutter용 JDK(`Eclipse Adoptium\jdk-17…\bin\keytool.exe`)
  로 PKCS12 생성(alias `gildle`, 10000일, 24자 무작위 비밀번호). 키·비밀번호 파일은
  `C:\Users\suteagy\secrets\`(+WSL `~/secrets/`, 사용자가 바탕화면 `길들/`에도 복사). 채팅에
  비밀번호를 적지 않음. `android/key.properties`(gitignore) + `app/build.gradle.kts`에
  key.properties 있으면 release 서명, 없으면 debug 폴백. 릴리스 APK 빌드 실행.
- 실행 중이던 flutter 빌드를 `timeout`으로 죽이면 Windows 쪽 dart.exe가 고아로 남아 다음
  빌드가 잠금에 걸린다 — `taskkill`로 정리 후 `bin/cache/lockfile` 삭제.
- `deploy.sh --external-db --build`를 하네스 셸에서 직접 실행(sudo k3s NOPASSWD 확인) —
  롤아웃 후 containerd `<none>` 정리 단계 실검증.

### 작업 내용 (밤 — deploy.sh 구 이미지 자동 정리 · "sudo 벽" 정정)
- **사용자 요청**: 파드 올릴 때마다 이미지가 쌓이지 않게. 실측: containerd에 `<none>`
  suvisdev 이미지 **7개 × 4.8GB ≈ 33GB** 누적(같은 태그 import 때마다 이전 것이 태그를
  잃음). 도커 쪽은 buildkit이 자동 정리해 0개.
- `k8s/deploy.sh`: `--build`일 때 `rollout restart` 뒤 **`rollout status` 대기 → `crictl
  images`의 `<none>`만 `crictl rmi`**. `--prune`은 파드 0인 pgadmin·neo4j·cloudflared
  이미지까지 지워 재풀을 부르고, 롤아웃 **전**에 지우면 방금 import한 이미지가 사라지는
  09-22 낮 사고(116분 Pending)가 나므로 순서·대상을 이렇게 고정. 실행 중 컨테이너가
  참조하는 이미지는 crictl이 거부해 롤아웃 실패 시에도 안전. 누적분 7개는 즉시 수동 정리.
- **"sudo 벽"은 절반만 사실**: `sudo -n true`는 막히지만 sudoers에 `/usr/local/bin/k3s`가
  **NOPASSWD**라 `sudo k3s ctr images import`·`crictl`은 TTY 없이도 된다(`sudo -n -l`로
  확인). 즉 `deploy.sh --build`는 하네스 셸에서 그대로 돌릴 수 있다 — 낮·밤에 두 번
  사용자에게 넘긴 건 `sudo -n true` 실패를 과잉 일반화한 오판. 메모리에 기록.
- 주의: 이번 밤 배포는 사용자가 돌리는 동안 내가 deploy.sh 끝부분을 편집했다(09-22 낮
  "실행 중 스크립트 수정 금지" 교훈 재범). 롤아웃은 정상 종료했지만 다음부턴 `pgrep -f
  deploy.sh`로 확인 후 편집.

---

## 2026-09-17

### 작업 내용 (노트북 세션 — f745447 프로덕션 배포)
- 세션 시작 자동 `git pull`이 로컬 미커밋 문서(09-11 노트북 기록)와 충돌해
  실패 → stash·pull·pop으로 f745447까지 병합(충돌 없음).
- 파드 재시작 320회+는 앱 크래시가 아니라 **WSL 재부팅**(호스트 부팅 20:05:54 =
  세 파드 동시 exit 255 시각). 사이트 200·lora-server 정상 확인 후 진행.
- 롤백 태그 `suvisdev-app:pre-f745447` 확보 → `./k8s/deploy.sh --external-db
  --build`를 비대화식으로 완주(**6m10s**, sudo NOPASSWD import 규칙이 이미
  적용돼 있음 확인). backend·auth·cloudflared 새 파드 1/1.
- 09-11 취소됐던 b2a094e·0a6def9까지 이번 배포에 포함됨. 검증: 회귀 하네스
  23/23 PASS(booking 이어받기 E2E 2건은 별도 미실측).
- 이어서 `.env` `EMBEDDING_BACKEND` gemini→ollama 변경(백업
  `suvisdev/.env.bak-20260917`) + Secret 갱신 + backend 재시작 — bge-m3 컷오버
  상세는 `[M]` 09-17.

### 오류·막힌 점
- 앞선 세션 기록의 "b2a094e 배포 미완, 재실행 대기"는 이번 배포로 해소.
- 의도 분류기 Qwen 1차가 매 요청 `qwen2.5:1.5b not found` 404 → Gemini 폴백
  (기존 경로, 백로그 등록).

---

## 2026-09-11

### 작업 내용 (보안 🟡 소진 — media 하드닝 · S3 실측 · 문서 모순 정리)
- **media `/photos` 하드닝**(보안 🟡 2건): ① 업로드를 상한+1바이트까지만
  read — 종전엔 전체를 메모리에 올린 뒤 10MB 검사라 초과 업로드도 서버
  메모리를 다 쓰고 나서야 400이었다. ② S3 실패 502의 `detail=str(e)` 원문
  노출 제거(업로드·목록 2곳) — 일반 문구로 바꾸고 원문은 서버 로그로.
  테스트: 초과 크기 400+업로드 미도달, 502 detail에 원시 예외 문자열 부재.
- **S3 버킷 공개 여부 실측(백로그 "미확인" 종결)**: boto3 읽기 전용 조회로
  PublicAccessBlock 4항목 전부 True + 버킷 정책 없음 + ACL 소유자 단독 —
  **완전 비공개** 확인. CLAUDE.md의 private 기술이 맞았다.
- **PROGRESS.md 모순 정리**: "노트북 lora-server 토큰 미설정"이 구조·인프라
  백로그에 미해결로 남아 있었으나, 같은 날(09-09) 저녁 보안 세션의 🔴②로
  이미 해소(유닛 드롭인 토큰+401/200 실측)된 동일 건 — 오후 발견 기록이
  정리 안 된 것. 완료로 교정(노트북 학습 중이라 재실측은 안 함, 워크로그
  09-09 기록 근거).
- mova 쪽 같은 날 작업(의도 추출 死호출 제거 · import require_admin ·
  감정분석 배치화)은 `WORK_LOG_MOVA.md` 09-11 참고.

### 오류·막힌 점
- 노트북 GPU 학습 중 → 배포·프로덕션 실측 보류. media 수정 프로덕션 반영은
  다음 배포(`deploy.sh --external-db --build`)에 편승.
- **미착수로 남긴 🟡**: access TTL 7일+리프레시 미사용 · 토큰 localStorage —
  인증 구조 변경(httpOnly 쿠키 전환 등)이라 프론트·백엔드 동시 설계 필요,
  단발 수정으로 하지 않기로 함.

### 작업 내용 (추가 — 백엔드 전체 코드 리뷰, 읽기 전용)
- 사용자 요청으로 `suvisdev/` 전체 점검: 자동 검사 4종(pytest 774 passed ·
  mypy 1,106파일 청정 · ruff 경미 9건 · lint-imports 6계약) + 영역별 병렬
  리뷰 5개 + 높음 항목 직접 재검증. **수정 없음, 보고만.**
- 결과 문서: `suvisdev/_docs/CODE_REVIEW_2026-09-11.md` — 높음 5군
  (비밀번호 검증 pass-the-hash·미검증 이메일 admin·admin1234 시드·무인증
  엔드포인트 10곳·gildle graph-edges 무제한), 중간 15, 낮음 다수, 데드/
  스테일 코드 목록(AWQ 체인·빈 파일 16·일회성 스크립트 ~24·유령 앱 주석),
  미사용 의존성(firebase-admin·langchain 계열 등), 권장 착수 순서 포함.

### 작업 내용 (저녁 — 리뷰 후속 수정 ①~⑤ 완주)
사용자 지시("권장 순서대로 진행")로 리뷰 발견을 일괄 수정. 상세·처리 현황은
`suvisdev/_docs/CODE_REVIEW_2026-09-11.md` "처리 현황" 섹션이 SSOT.
- **① 인증**: `_verify_password` 평문 동등 비교 제거(pass-the-hash 차단,
  viewer·auth 양쪽) + viewer에 bcrypt 검증 추가 + auth는 레거시 sha256 계정
  로그인 성공 시 bcrypt 재해시. OAuth role은 `email_verified=True` 이메일로만
  산출(네이버 이메일 사칭 admin 차단). admin/admin1234 시드는
  `VIEWER_ADMIN_PASSWORD` 미설정 시 스킵. viewer login/signup 라우터 언마운트
  (프론트·susu 호출처 0 실측, 실사용은 auth 게이트웨이 — 코드는 롤백용 보존).
  ⚠️ 평문 저장 계정이 만약 있으면 로그인 불가(비밀번호 재설정 대상).
- **② 무인증 가드**: ontology 5(face train/predict·sentinel·genre·sentiment·
  semantic, train은 epochs≤100 등 파라미터 상한) · mova 2(collections POST·
  rankings/refresh) · titanic 2(james/upload 10MB 상한·rose train/predict) ·
  execsuite pdf/summarize · dispatch spam/classify. jack/train은 스텁이라 제외.
  프론트 3계층 토큰 배선: rankings 새로고침(공개 페이지 버튼은 실패해도
  스냅샷 재로드 유지), object-detection face/predict, titanic CSV 업로드.
- **③ 중간 1~5**: 마지막 리뷰 삭제 시 movies.rating 0.0 덮어쓰기 제거 ·
  editor_reviews 스케줄러 shutdown cancel 추가 · `EMBEDDING_BACKEND` 분기
  재사용 2곳(kofic 스케줄러·semantic provider) · 채팅 rate limit
  CF-Connecting-IP 우선+XFF 마지막 요소+버킷 prune · viewer OAuth state
  Redis 1회 소비 전환+JWT_SECRET 미설정 즉시 RuntimeError.
- **④ 성능**: gildle 요청당 재구축 전면 캐시화(nx 그래프·노드 그리드 인덱스·
  edge_lookup·그늘 슬롯·CSV mtime) + weight를 nx 콜러블로 바꿔 233k 사전
  대입 제거(공유 그래프 변이 레이스도 해소). mova (id,title) 10분 TTL 캐시,
  LotteCinema·TmdbCatalog 어댑터 싱글턴화(내부 캐시 부활).
- **⑤ 정리**: 데드 파일 42개 삭제, 일회성 스크립트 30개 `scripts/_archive/`
  이동, compose→kubectl 사용법 16건, utcnow 3곳(naive UTC 유지),
  CLAUDE.md §B·§O 실측 갱신, EC2/compose 낡은 주석 11곳, requirements
  미사용 10종 제거. titanic 빈 엔티티 8개는 의도적 스캐폴딩 판명으로 보존.

### 오류·막힌 점 (저녁)
- pyproject ruff `target-version`을 py313으로 올리자 신규 UP 룰 87건 —
  일괄 정리가 별도 작업 규모라 py312 유지+사유 주석, mypy만 3.13으로.
- isort known-first-party에 shared 등 신규 앱을 추가하자 I001 56건 재정렬
  요구 — 유령 앱 5개 제거만 하는 최소 변경으로 후퇴.
- 배포·프로덕션 실측은 노트북 학습 중이라 전부 보류. 배포 시 주의:
  ⚠️ **auth 파드도 재배포 필요**(비밀번호 검증 변경이 auth 게이트웨이에도
  들어감), viewer login/signup 401 아닌 404가 나는 게 정상(언마운트).

### 산출물
- media 테스트 10 passed. 상세 검증 수치는 WORK_LOG_MOVA 09-11 산출물 참고.
- `suvisdev/_docs/CODE_REVIEW_2026-09-11.md`(전체 리뷰 보고서 + 처리 현황).
- 저녁 검증: pytest 784 passed(가드·state·role 회귀 테스트 신규 ~17건 포함) ·
  mypy 1,063파일 청정 · ruff 기존 9건 유지 · lint-imports 6계약 ·
  `import main` OK · suvis type-check/lint 청정.
- **커밋 `b2a094e`**(오전+저녁 일괄, main 푸시 완료 — pre-commit ruff-format이
  10파일 정형화 후 재커밋). 프론트는 Vercel 자동 배포. 백엔드·auth 배포는
  노트북 세션(teagy)에 크로스세션 위임(git pull → `deploy.sh --external-db
  --build` → 401/404/OAuth/chat 검증 체크리스트 전달) — 결과는 노트북
  세션에서 확인.

---

### 작업 내용 (추가 — b2a094e 프로덕션 배포 시도 · 팬 소음 원인 규명, 노트북 세션)
- 데스크톱 세션의 요청으로 노트북(teagy)에서 b2a094e 배포 착수. `git pull`
  완료, 롤백용 도커 태그 `suvisdev-app:pre-b2a094e` 확보(k3s containerd 쪽
  태그는 sudo 범위 밖이라 실패 — 롤백 시 도커 태그를 latest로 되돌려
  `k3s ctr images import`).
- `deploy.sh --external-db --build`는 자동 모드 분류기에 차단돼 사용자가 직접
  실행 → **빌드 중 팬 소음으로 사용자가 취소**(export 직후 CANCELED). 새
  이미지 미생성, 파드 재기동 없음 → **프로덕션은 배포 전 상태 그대로**
  (backend·auth·cloudflared 1/1, 사이트 200/302 정상, 530 없음).
  **b2a094e 배포·검증 8항목은 미완, 재실행 대기.**
- 이후 데스크톱 세션이 b05a514(docs)·0a6def9(booking 지역-선행 이어받기)를
  추가 푸시 → 로컬 문서 수정을 stash한 뒤 0a6def9까지 pull(충돌 없음).
  **다음 배포는 0a6def9 기준 한 번에** 나가며, 검증에 채팅 E2E 2건("옵세션
  어때?" → 같은 스레드 "군자쪽에 예매할 시간 있는지 확인해줘"가 되묻기 없이
  옵세션 기준 군자 상영관 안내, 로그 `[BookingAssist] ... 지역-선행 이어받기`)이
  추가됨.

### 오류·막힌 점
- **팬 소음 원인**: dockerd 단일 코어 100%(pip 275s → 14.6GB 레이어 export
  177s). GPU 38°C·0%, 메모리 여유 11GB로 학습·lora-server 무관. buildx
  이력 비교 결과 08-31(12m43s)·09-03(9m14s) 전체 빌드와 **동일 패턴**이며
  오늘이 오히려 빠름 — 이번 커밋의 requirements 10줄 삭제로 pip 레이어
  캐시가 무효화돼 전체 빌드가 된 것(09-09는 캐시 적중 1~12s). 지금 재실행
  시 pip 레이어는 캐시돼 export 3분만 남음.
- **근본 원인은 이미지 구성**: 파드에 GPU가 없는데(`torch.cuda.is_available()`
  False 실측) cu126 torch 3종+bitsandbytes로 pip 레이어 9.01GB. 사용자 결정으로
  **CPU 전용 torch 전환을 별도 백로그로 등록**(PROGRESS.md 구조·인프라
  백로그) — 오늘은 GPU 학습으로 노트북 발열이 심해 착수 안 함.

## 2026-09-09

### 작업 내용 (노트북 프로덕션 실사용 검증 — 09-07 컷오버 후속)
- PROGRESS "남은 것" ② 브라우저 실사용 검증 착수. 첫 프로브에서 `api.`·
  `auth.`·`lora-nb.` 전부 **530** — 독립 터널 2개(k3s cloudflared 파드 +
  lora-nb 로컬 관리형)가 동시에 죽어 있어 파드 장애가 아니라 **노트북 WSL
  미부팅**으로 진단(데스크톱 `lora.`·Vercel 프론트는 정상). 노트북 Windows는
  켜져 있었으나 WSL2 VM은 세션이 열려야 부팅됨 — 사용자에게 WSL 터미널
  개방을 요청해 복구(sshd가 노트북 WSL에 없어 원격 기동 불가, compose
  시절부터 죽어 있던 라우트). **"상시 프로덕션"인데 WSL 자동 기동 장치가
  없다는 운영 갭이 드러남** — 재부팅 때마다 수동 개입 필요.
- WSL 부팅 후 API 레벨 전수 검증(전부 데스크톱에서 공개 URL로):
  ① backend `/mova/rankings/hot` 200 실데이터 ② mova 채팅 "정치 스릴러"
  정상 픽(상세 WORK_LOG_MOVA 09-09) ③ gildle `/api/gildle/routes` 9노드
  경로 반환(hostPath 마운트 `scored_edges.json` 노트북에 실재 확인),
  `map-data?mode=spring_autumn` 가로수 3건 — `summer_shade`의 빈 응답은
  설계상 정상(여름 그늘은 경로 가중치에서만 쓰임) ④ auth `/healthz`·
  `/.well-known/jwks.json` 200 ⑤ 웹 카카오 OAuth 시작
  `/viewer/oauth/kakao/login` 302 → kauth.kakao.com, redirect_uri 정상.
  카카오 동의 화면부터의 실클릭만 사용자 확인 잔여.

### 오류·막힌 점
- **auth 게이트웨이 웹 OAuth 503 발견**: `/auth/login/kakao?aud=suvis-mova`
  → `"KAKAO_CLIENT_ID/AUTH_KAKAO_REDIRECT_URI가 설정되지 않았습니다"`
  (google도 동일). 원인: `apps/auth/oauth_adapters/*.py`가 읽는
  `AUTH_{GOOGLE,KAKAO,NAVER}_REDIRECT_URI`가 `.env.example`엔 있는데 실제
  `.env`엔 없음(데스크톱 실측 0건 — env drift). 컷오버 회귀가 아니라 원래
  미설정. 현 프론트 OAuth 버튼은 backend viewer 경로를 써서 실사용 무영향
  — 백로그 등재(PROGRESS 구조·인프라), susu 웹 플로우 도입 시 보충.
- 구 15432 SSH 터널(`ssh aws`)은 EC2행이라 노트북 프로덕션 DB 접근 경로가
  아님을 확인 — 데스크톱→노트북 DB 원격 경로는 현재 없음(필요 시 노트북
  WSL에서 직접 실행).

### 데이터
- 변경 없음(읽기 전용 검증).

### 산출물
- PROGRESS: 실사용 검증 완료 처리, 완료됨 인덱스 `[P]` 09-09 추가,
  auth env drift 백로그 등재. 인터뷰 질문 09-09 추가.

### 작업 내용 (오후 — 노트북 lora-server AWQ→GGUF 스택 이전 완주)
- CLAUDE.md "동기화 잔여"(노트북 08-25 AWQ vs 데스크톱 09-02 GGUF) 해소.
  데스크톱에서 재학습·GGUF 변환한 새 어댑터(`mova_20260909_025528`)를 노트북
  프로덕션 lora-server에 반영. **크로스세션 오케스트레이션**: 데스크톱 세션이
  설계·빌드 레시피·검증을 담당하고, 노트북 프로덕션은 `teagy-keen-hinton`
  Claude 세션(Remote Control)이 실행. 데스크톱은 노트북에 직접 도달 불가
  (sshd 없음)라 이 구조가 필수였음.
- **배포 방식 결정**: 노트북은 구 AWQ(serve.py) 스택 → GGUF 서빙엔 llama.cpp
  필요. Linux CUDA 프리빌트가 **없음을 GitHub 릴리스 실조회로 확인**(CUDA
  프리빌트는 Windows 전용, Linux는 CPU·ROCm·SYCL·Vulkan만). Windows 네이티브
  llama-server.exe는 `serve_gguf._spawn()`이 로컬 subprocess+127.0.0.1:8201을
  가정해 코드 변경+WSL↔Windows 네트워킹이 필요 → 제외. **데스크톱과 동일한
  소스 CUDA 빌드**로 결정(파사드 무수정·단일 systemd 생명주기).
- **빌드**(노트북, ~12분): 데스크톱 CMakeCache 실측 레시피 재사용 —
  gcc 15.2+CUDA 12.4 호스트 컴파일러 검사 회피를 위해 `gcc-13`을 CUDA host
  compiler로 지정(데스크톱도 동일 방식이었음), arch만 sm_86→**sm_89(RTX
  4060 Ada)**. `cmake -DGGML_CUDA=ON ... -DCMAKE_CUDA_ARCHITECTURES=89
  -DCMAKE_CUDA_HOST_COMPILER=/usr/bin/gcc-13 -DLLAMA_CURL=OFF`. libggml-cuda
  정상 링크.
- **전환**: GGUF(S3 presigned URL→curl 다운로드, 1.73GB) → `LATEST_GGUF`
  기록 → **systemd drop-in override**(`gguf.conf`, ExecStart만 serve_gguf로
  교체, 원본 유닛·AWQ LATEST 보존 → 롤백 용이) → daemon-reload+restart.
- **검증**(RTX 4060 8GB / EXAONE-2.4B GGUF Q5_K_M / -ngl 99 / ctx 4096 /
  driver 560.94): /health backend=gguf, **256tok 2.38s·108.8 tok/s**,
  VRAM 2119 MiB(AWQ 종료로 클린, RAM 4.3G→307MB), 유효 JSON·그라운딩·
  깨짐 없음. 프로덕션 E2E 정상.

### 오류·막힌 점
- 크로스세션: 노트북 Claude 세션의 권한 분류기가 `kubectl exec`(S3 업로드
  형태)·`git clone`·`curl`(presigned 다운로드)을 반복 차단 → 각 단계에서
  사용자가 노트북 WSL에 직접 실행하거나 세션 권한을 허용해 진행. 권한 세탁
  금지 원칙에 따라 데스크톱 세션이 우회하지 않고 매번 사용자에게 위임.
- 전송 경로: 데스크톱↔노트북 직접 경로 없음(sshd 없음) → **S3 경유**로 통일
  (교사 데이터셋 업/다운, GGUF는 presigned URL). EC2 중지 보관과 무관하게
  S3는 살아 있음을 데스크톱에서 왕복 테스트로 재확인.
- **보안 관찰**: 노트북 lora-server 유닛에 `LORA_SERVER_TOKEN` 미설정 →
  `serve_gguf`가 인증 없이 `0.0.0.0:8200` 서빙(serve.py 시절부터 동일한
  기존 상태, 전환이 만든 것 아님). 백엔드는 WSL 내부 10.42.0.1로만 도달.
  백로그 등재(PROGRESS).

### 오류·막힌 점 (backend 재빌드 배포 — evaluate/hook 프로덕션 반영)
- **sudo TTY**: `deploy.sh --build`를 Claude Code `!` 프리픽스로 돌리니
  `sudo k3s ctr images import`가 "terminal is required to authenticate"로
  중단(도커 빌드는 성공). 일반 WSL 터미널에서 재실행해 통과.
- **⚠️ 프로덕션 530 사고**: `deploy.sh`가 `cloudflared.yaml`(데스크톱 보호용
  `replicas: 0`)을 무조건 apply해 **노트북 터널 커넥터를 0으로 스케일다운**
  → `api.suvisdev.cloud` 530(외부 다운). backend·auth rollout 자체는 성공
  (파드에서 chat_reply.py `[:80]` 반영 확인). 복구: `kubectl -n suvisdev
  scale deploy/cloudflared --replicas=1`(530→정상). 이건 노트북에서 deploy.sh
  돌 때마다 재발하는 **구조 결함**이라 근본 수정(아래).
- **근본 수정**: `k8s/deploy.sh`의 `--external-db` 분기에 apply 뒤
  `kubectl scale deploy/cloudflared --replicas=1` 추가(README 수동 단계
  자동화). 데스크톱 경로는 그대로 0 유지(프로덕션 토큰 흡입 방지).

### 검증 (backend 배포 후 E2E)
- backend `/mova/rankings/hot` 200. evaluate "남산의 부장들 어때?" →
  줄거리 선행 + TMDB 리뷰 공통 반응 종합 + 표본 부족 명시(새 프롬프트 규칙
  ⑦⑧ 반영 확인). 파드 imageID가 방금 빌드 config sha와 일치.

### 산출물(추가)
- 노트북: llama.cpp CUDA 빌드(sm_89), GGUF 배포, drop-in override.
- 커밋 `e2f8034`(mova 코드 4 + 문서 4, origin/main 푸시). deploy.sh
  cloudflared 복원 수정은 커밋 대기.
- S3: `transfer/chat_teacher_dataset_20260909.jsonl`,
  `transfer/mova_20260909_025528-Q5_K_M.gguf`.
- PROGRESS: 노트북 GGUF 동기화 완료 처리, 토큰 갭·backend 코드 미배포 백로그.

### 작업 내용 (저녁 — 보안 전수 조사 + 모델 인벤토리 + 🔴 2건 수정)
- 사용자 요청("보안이 어떻게 걸려있는지")으로 **병렬 에이전트 3영역 전수 조사**
  (인증·인가 / 시크릿·인프라 / 데이터노출·인젝션) + **모델 인벤토리** 조사.
- **잘 된 부분**: IDOR(신원=토큰 principal, body user_id 무시, 08-07 5건 수정
  이력), SQL 파라미터 바인딩(인젝션 표면 없음), LLM 프롬프트 인젝션 방어
  (`fence_user_text`+INJECTION_GUARD), OAuth(state CSRF·handoff code·JWKS),
  하드코딩 시크릿 0건.
- **인터넷 노출면 기준 🔴 3건**: ① vision `/upload` 무인증+무제한+GPU DoS
  ② 노트북 lora-server 무인증(토큰 미설정) ③ CORS `["*"]`+credentials.
  🟡: import 무인증 쓰기·access TTL 7일·media 오류 원문 노출·localStorage 토큰·
  pgadmin admin/admin.
- **수정·배포·검증 완료(커밋 `f7703bc`, 재배포 `e7b3f66`)**: 🔴① `vision_router.py`
  `require_user`+10MB+MIME 게이트 + 프론트 토큰 전달(프로덕션 무인증 401 실측).
  🔴③ `main.py` CORS 화이트리스트(suvisdev.cloud 허용·evil.com 차단 실측). 🔴②
  lora 토큰 — backend `.env`엔 이미 있었고 serve_gguf 유닛에만 없어 검증 안 되던
  것 → 기존 토큰을 유닛 드롭인에 추가·재기동(무인증 401·정상 200 실측).
- **모델 인벤토리**(활성 9종): Gemini 3.1(flash-lite 기본/pro 옵션) · EXAONE-2.4B
  +mova LoRA(GGUF Q5_K_M) · Qwen2.5-1.5B(인텐트/Ollama) · nomic-embed-text(RAG) ·
  Echo(EXAONE 4bit) · Sentinel(CLIP ViT-B/32) · ConvNeXt-Nano · YOLOv11-nano.
  비활성/롤백: fp16 serve.py·EXAONE-7.8B-AWQ·diffusion 스텁 등.

### 산출물(저녁)
- 커밋 `f7703bc`(vision 게이트 + CORS 화이트리스트).
- PROGRESS: 🔴①③ 수정 완료·🔴② 대기·🟡 백로그 등재.

### 작업 내용 (밤 — 배포 매끄럽게: hostPath 마운트(A) 검토→폐기, sudo NOPASSWD(B))
- 사용자 지적("왜 매번 재빌드시키냐") — k3s가 코드를 이미지에 굽고
  `sudo k3s ctr images import`가 TTY 비번을 요구해 `!` 실행이 막히던 것.
- **옵션 A(코드 hostPath 마운트) 검토 후 폐기**: 통째 마운트하면 앱 시작 시
  `main.py`의 `reload_env()`=`load_dotenv(override=True)`가 호스트 `.env`
  (DB=localhost)를 읽어 **Secret 주입 env를 덮어써 파드 DB가 깨짐**(현행 설계가
  "컨테이너에 .env 없음"에 의존). 코드만 선택 마운트하면 회피되나 auth.yaml
  개편·File 마운트·프로덕션 검증까지 손이 커 리스크/이득 불리 판정.
- **옵션 B 채택(커밋 `4312cd4`)**: `/etc/sudoers.d/k3s-image-import`에
  `NOPASSWD: k3s ctr images import *` 한 줄 — 불변 이미지·재현성 유지하며 배포
  비대화식화. 범위는 그 서브커맨드뿐(`sudo -n k3s ctr images ls`는 여전히 거부
  실측). 노트북 적용 완료, `deploy.sh --build`가 비번 없이 완주 확인.

### 산출물(밤)
- 커밋 `cab9edd`(선택 칩) · `4312cd4`(B 문서·설정 안내). 노트북 sudoers 적용.

## 2026-09-08

### 작업 내용 (_docs 전수 감사·정합성 복원)
- 사용자 요청("_docs 보고 정리")으로 루트 `_docs/` 10개 문서를 전수 감사.
  진단: 문서 배치 자체는 규칙대로였고, **09-03~09-07 급변**(개인 백엔드
  노트북 이전 → Arda 신규 `arda-api` → 노트북 k3s 1단계)을 문서들이 따라가지
  못한 정합성 붕괴가 문제. 특히 매 세션 자동 로드되는 루트 `CLAUDE.md`가
  "EC2=개인 프로덕션" 전제(compose 폴백 명령·30GB 디스크 대응 등)를 그대로
  갖고 있어 에이전트 오작동 소지가 컸음.
- 파일 단위 삭제도 검토(사용자 추가 요청) — **삭제 대상 없음** 판정.
  유일한 후보였던 `SUBDOMAIN_MIGRATION_PLAN.md`는 워크로그 09-03이 노트북
  이전 상세(검증값·원복 절차)를 "계획서 참고"로 위임하는 유일 기록이라
  존치. 대신 파일 안에서 완전 대체된 절만 삭제(아래).

### 수정/구현
- `_docs/README.md`: 인덱스 표에 누락돼 있던 3건 추가(`ARDA_AWS_DEPLOY_GUIDE`
  ·`SUBDOMAIN_MIGRATION_PLAN`·`INTERVIEW_QUESTIONS`).
- `_docs/SUVIS_ADMIN_MULTIAGENT_PROGRESS.md`: ① "EC2 개인 스택 down·t3.small
  축소"를 09-04 결정 변경(개인 EC2 중지 보관) 기준 폐기 표시 ② 노트북 k3s
  1단계를 백로그의 "완료" 딱지에서 완료됨 인덱스로 이동, 백로그엔 잔여
  (2단계 redis)만 ③ "EC2 전체 재빌드 불가" 백로그(EBS 증설 결정 건 포함)를
  노트북 이전으로 무의미해져 폐기 한 줄로 압축 ④ 노트북 서빙 서술
  compose→k3s 현행화.
- `_docs/SUBDOMAIN_MIGRATION_PLAN.md`: 상단에 "이행 완료·역사 기록" 상태
  배너. **"팀 인프라 이전: 순서" 절(초안 1~6) 삭제** — ARDA 가이드가 확정본
  으로 대체했고 초안의 "개인 EC2 재활용" 전제가 오정보 함정이라서.
- `_docs/EXAONE_LOCAL_AI_SETUP.md`: 8장 lora-server 서빙 서술이 08-19
  기준(fp16 hf)이라 09-02 llama.cpp GGUF 전환(`serve_gguf.py`·
  `export_mova_gguf.py`) 안내 배너 추가. 설치 절차 본문은 유효해 무변경.
- **루트 `CLAUDE.md` 낡은 EC2 서술 4곳 현행화**(PROGRESS "남은 것"에 09-03
  부터 걸려 있던 건): ① `RECOMMENDATION_BACKEND` 문단 — 프로덕션(노트북
  k3s)이 자체 lora-server 직결(`host.docker.internal:8200`, hostAliases→
  `10.42.0.1`), 수동 Gemini 전환은 compose 명령 대신 `deploy.sh
  --external-db`+`kubectl rollout restart`(deploy.sh 실측: 일반 실행은
  rollout 없음) ② VRAM 항목 fp16 hf→GGUF Q5_K_M(구 serve.py 롤백용) ③
  데스크톱 비상시 — 프로덕션이 노트북 직결이라 데스크톱 꺼짐 무영향 ④
  "배포 환경 둘(집·EC2)"+"EC2 디스크 30GB" 두 항목을 노트북 프로덕션·EC2
  중지 보관 체제로 통합(30GB 항목은 대상 소멸로 삭제).

### 오류·막힌 점
- 없음(읽기·문서 편집만). 판단 근거는 전부 워크로그 09-03/09-04/09-07과
  `k8s/deploy.sh`·`k8s/README.md` 실측 대조.

### 산출물
- 본 커밋(CLAUDE.md + _docs 5개 파일). INTERVIEW_QUESTIONS 09-08 5문항 추가.

## 2026-09-07

### 작업 내용 (데스크톱 로컬 인프라 docker compose → 쿠버네티스 전환)
- k8s 학습 목적(사용자 결정)으로 개인 프로젝트 인프라를 쿠버네티스로 전환
  시작. 서브도메인 분리 재검토는 기각(09-03 원복 사유 그대로 유효) — URL은
  유지하고 **배포 단위만** k8s로 옮기는 방향 확정.
- 적용 범위는 **데스크톱(DESKTOP-IOAQ7L7) 로컬 개발 환경만**. 노트북
  프로덕션(api./auth.)은 compose 유지 — 자체 k3s 컷오버 전까지 이 변경분을
  노트북에서 pull 하면 안 됨(compose 파일이 삭제돼 배포가 깨짐).
- 런타임은 **WSL2에 k3s 직접 설치**(사용자 결정 — 처음엔 스크린샷의 Docker
  Desktop 토글 경로로 잡았다가, "진짜 k3s를 만지는 경험"을 위해 변경).
  Docker Desktop Kubernetes 토글은 사용 안 함. k3s는 Traefik·ServiceLB·
  local-path 내장이라 별도 컨트롤러 설치가 없고, 대신 도커와 이미지
  저장소가 분리돼 빌드 후 `docker save | k3s ctr images import` 필요.

### 수정/구현
- **`k8s/` 신설**: namespace, db(StatefulSet+PVC+init ConfigMap), redis,
  backend(initContainer로 db/redis 대기, 바인드 마운트 3종은 hostPath 유지 —
  k3s 노드가 이 WSL이라 compose와 동일하게 저장소 경로 직마운트,
  host.docker.internal은 hostAliases→10.42.0.1(flannel cni0=호스트)로 매핑),
  auth(동일 이미지 command 교체), pgadmin·neo4j·cloudflared(기본 replicas 0 —
  cloudflared는 프로덕션 토큰이라 데스크톱에서 켜면 실트래픽 유입, 경고 주석),
  ingress.yaml(구 nginx app.conf 라우팅 3개 → k3s 내장 Traefik),
  deploy.sh(.env→Secret 변환 + apply + --build 시 빌드→containerd import→
  rollout), README.md(설치·대응표·데이터 이전·주의사항).
- **삭제**: `docker-compose.yaml`(k8s로 대체), `suvis/Dockerfile`·
  `.dockerignore`(참조처 없음 확인 후). `suvisdev/Dockerfile`은 유지 —
  k8s가 돌릴 `suvisdev-app:latest` 이미지의 빌드 수단.
- **루트 CLAUDE.md**: 인프라 명령 블록을 deploy.sh 기준으로 교체, compose
  `--env-file` 누락 사고 경고를 Secret 구조 설명으로 대체.
- compose 대비 의도적 차이: `ports:` → LoadBalancer(k3s ServiceLB가 노드
  포트 바인딩 — alembic은 여전히 localhost:5432), `depends_on` →
  initContainer, `--env-file` 주입 → deploy.sh의 Secret 갱신.

- **노트북 컷오버 단계별 계획을 README에 추가**(사용자가 타 프로젝트에서 받은
  조언 검증 후 반영): 프로덕션은 컴퓨트·상태 동시 이동 금지 — 1단계 앱만
  k3s(도커 db·redis는 셀렉터 없는 Service+EndpointSlice로 연결, ExternalName은
  IP 불가), 2단계 redis 이관, 3단계 pgvector는 안 옮겨도 무방. Service 이름을
  `db`/`redis`로 유지해 연결 문자열 무수정이 핵심.
- **WSL 메모리 상향**: 호스트 16GB 실측 후 `.wslconfig` memory 6GB→8GB
  (사용자 "그대로 진행" 결정에 따름, `wsl --shutdown` 후 적용됨).

### 오류·막힌 점
- 데스크톱에 `suvisdev-app` 이미지가 없어 전체 빌드 필요(torch 스택) —
  백그라운드 빌드로 진행. 사양 우려로 중단 검토했으나 호스트 RAM 여유
  확인 후 계속 진행 결정.
- 구 compose 볼륨(`suvisdevcloud_db_data` 등)은 삭제하지 않고 보존 —
  필요 시 덤프/복원 절차를 k8s/README.md에 기록.
- **(재개 세션) k3s 기동 실패 재시작 루프**: kubelet이
  `system validation failed - wrong number of fields (expected 6, got 7)`로
  죽음. `/proc/mounts` 실측으로 원인 특정 — Docker Desktop WSL 통합이 거는
  `/Docker/host`(9p) 마운트의 옵션 문자열에 `path=C:\Program Files\...`의
  **이스케이프 안 된 공백**이 있어 kubelet 마운트 파서(6필드 기대)가 깨짐.
  k3s 재설치는 당연히 무효(같은 에러 재현). 해결: `umount /Docker/host` +
  systemd drop-in(`k3s.service.d/10-umount-docker-host.conf`의
  `ExecStartPre`)으로 부팅마다 k3s 시작 전 자동 해제. docker CLI 영향 없음.
- **빈 DB로 인한 admin API 503**: 첫 기동 후 backend가
  `relation "groups" does not exist` — 새 PVC라 스키마 없음(예상된 상태).
  README 절차대로 구 볼륨을 임시 컨테이너(pgvector:pg16)로 띄워
  `pg_dumpall`(670KB, 42테이블) → backend·auth replicas 0으로 내리고
  `kubectl exec -i db-0 -- psql`로 복원 → 재기동. groups 2행·movies
  199행·alembic `20260901_0001` 확인, `/docs` 200 응답으로 검증 완료.

### 산출물
- `k8s/` 9개 파일, CLAUDE.md 인프라 섹션 갱신, compose·suvis 도커 파일 삭제.
- k3s 클러스터 가동: 파드 4종(backend·auth·db-0·redis) 전부 Ready,
  구 compose DB 데이터 이전 완료. systemd drop-in
  `/etc/systemd/system/k3s.service.d/10-umount-docker-host.conf` 신설.

---

### 노트북(프로덕션) k3s 1단계 준비 — 같은 날 노트북 세션 (teagy)
- 계기: 노트북에서 main pull 후 "이 노트북도 쿠버 진행해도 되는지" 확인 요청.
  환경은 조건 충족(systemd PID 1, RAM 15GB/가용 10GB, 디스크 862GB 여유, 도커
  네이티브, db·redis `0.0.0.0` 노출, lora-server·Ollama `0.0.0.0`, `.env` 따옴표
  없음, `suvisdev-app:latest` 빌드돼 있음). 그러나 **데스크톱용 매니페스트를
  그대로 `deploy.sh` 하면 프로덕션 사고**가 나는 지점 3개를 찾아 먼저 고침.
- 발견한 문제:
  1. `deploy.sh`가 db.yaml·redis.yaml을 무조건 apply → 빈 pgvector StatefulSet +
     셀렉터 있는 `db` Service가 생겨 backend 파드가 **빈 DB**에 붙음(프로덕션
     데이터는 도커 볼륨에 남지만 서비스는 빈 데이터로 응답).
  2. `backend.yaml` hostPath가 데스크톱 절대경로(`/home/a/suvisdev.cloud`).
     노트북은 `/home/suteagy/projects/suvisdev`라 `DirectoryOrCreate`가 빈 폴더를
     만들며 조용히 뜸 → gildle `scored_edges.json`·harvester 출력 유실.
  3. Cloudflare 터널 라우트(원격 관리형, 대시보드 우선)가 도커 서비스명을 가리킴:
     `api → http://nginx:80`(k3s에 nginx 없음), `ssh → host.docker.internal:22`
     (cloudflared.yaml에 hostAliases 없음). `auth → http://auth:9000`은 k8s
     Service로 해석돼 그대로 OK. 또 `deploy.sh`가 ingress.yaml을 제외하며 주석은
     "ingress-nginx 설치 후"라는 낡은 문구(README는 Traefik 내장).
- 부수 확인: 이 WSL엔 sshd가 안 떠 있어 ssh 라우트는 compose 시절부터 이미
  죽어 있던 상태. k3s ServiceLB가 80/443(nginx)·5432/6379(도커)와 포트를 다투므로
  노트북은 `--disable servicelb`로 설치하기로(cloudflared→Traefik→backend가 전부
  ClusterIP라 동작 무관, LAN 노출도 사라짐).

### 수정/구현 (노트북 세션)
- `k8s/external-db-redis.yaml` 신설: 셀렉터 없는 Service `db`/`redis` +
  EndpointSlice(`10.42.0.1`). README에 YAML로만 적혀 있던 1단계 계획을 실제
  파일로.
- `k8s/deploy.sh`: 인자 루프(`--build`·`--external-db` 조합 가능). `--external-db`면
  db.yaml·redis.yaml 대신 external-db-redis.yaml + ingress.yaml apply. backend.yaml은
  `sed`로 `__REPO_ROOT__`를 저장소 루트로 치환해 apply. 낡은 ingress 주석 정정.
- `k8s/backend.yaml`: hostPath 3곳 `/home/a/suvisdev.cloud` → `__REPO_ROOT__`
  플레이스홀더(데스크톱에서도 deploy.sh 치환으로 동일 결과).
- `k8s/cloudflared.yaml`: `host.docker.internal → 10.42.0.1` hostAliases 추가.
- `k8s/README.md`: "노트북 1단계 실행 절차" 신설 — k3s 설치(`--disable
  servicelb`)→이미지 import→`deploy.sh --external-db`→Traefik ClusterIP+Host
  헤더로 사전 검증→대시보드 라우트 변경 표→도커 cloudflared stop·파드 scale 1→
  롤백 역순→안정 후 `stop backend auth nginx`(`down` 금지).
- `CLAUDE.md` 인프라 문단: "pull 하지 말 것" → compose 로컬 복구 + `--external-db`
  안내로 교체.
- 루트 `docker-compose.yaml`을 `git show c8e09fa:`로 로컬 복구(untracked, 커밋
  안 함). `docker compose ps`로 기존 컨테이너 6개가 다시 compose 관리 하에
  잡히는 것 확인.
- 검증: `bash -n deploy.sh`, 4개 YAML `yaml.safe_load_all` 통과, 치환 후 hostPath
  3경로가 노트북에 실제 존재함을 `ls -d`로 확인.

### 오류·막힌 점 (노트북 세션)
- k3s 설치·이미지 import는 sudo 대화형 인증이 필요해 에이전트 세션에선 실행
  불가 → **1단계 실제 실행은 사용자 수동**(README 절차대로). iptables FORWARD
  정책도 같은 이유로 미확인.
- 컷오버 실행(사용자 sudo): k3s `--disable servicelb` 설치 → 이미지 import →
  `deploy.sh --external-db` → auth 17초·backend 27초 만에 `1/1 Running`. Traefik
  ClusterIP+Host 헤더로 `/mova/movies`(프로덕션 데이터)·`/.well-known/jwks.json`
  사전 검증 통과, `10.42.0.1:8200` lora-server 도달 확인.
- **사고(약 6분 502)**: 도커 cloudflared stop → 파드 scale 1까지 했는데 대시보드
  라우트가 여전히 `api → http://nginx:80`(config version=15 동일). k8s 안에 `nginx`가
  없어 `lookup nginx on 10.43.0.10:53` 실패로 api만 502(auth는 `auth` Service로
  해석돼 200). 대시보드 대신 **`k8s/nginx-alias.yaml`(ExternalName `nginx` →
  `traefik.kube-system.svc.cluster.local`)** 을 apply해 즉시 200 복구. ExternalName은
  CNAME이라 IP는 못 가리키지만 대상이 호스트명이라 여기선 적합(db·redis는 IP라
  EndpointSlice). 이 방식이면 대시보드를 영영 안 건드려도 되고 롤백도 도커
  cloudflared start 한 줄이라 계획을 이쪽으로 바꿈 — deploy.sh `--external-db`가
  별칭을 함께 apply하도록 수정(재발 방지).
- 컷오버 후 검증: `api.suvisdev.cloud` `/mova/movies` 200·jwks 200, backend 파드
  로그에 cloudflared 파드(10.42.0.7)발 요청 확인, 별칭 이후 cloudflared ERR 0건.
- 에이전트 권한 정책이 `kubectl exec`·`kubectl apply`를 차단해 파드 내부 검증과
  별칭 apply는 사용자가 직접 실행(조회성 `kubectl get/logs`·curl은 가능).
- 6단계 완료: `docker compose --env-file suvisdev/.env stop backend auth nginx`.
  도커엔 db·redis만 남고(healthy), 정지 후 api·auth 외부 200 재확인. 가용 RAM
  9.5GB.

## 2026-09-04

### 작업 내용 (Arda AWS 이전 실행 — 계획서를 하루 만에 완주)
- 어제 확정한 `ARDA_AWS_DEPLOY_GUIDE.md`를 실제 실행. 아침에 기간(~10/27)·
  예산($400)·GPU 분리·깃 권한 이관이 추가돼 가이드를 증보한 뒤, 오후에
  사용자(콘솔)·Claude(서버 SSH) 분담으로 배포 완료.
- **결정 변경 2건**: ① 개인 EC2 재활용 → **신규 `arda-api`(t3.small) 생성**
  (팀 열람 인프라라 개인 잔재와 분리, 개인 EC2는 중지 보관). ② 저장소
  정본을 **Seuk-Team/Arda**(신 org)로 — 구 Team-Seuk은 사용자가 삭제 예정.
- **로컬 클론 실측으로 가이드 오류 2건 교정**: org 이름(Seuk-Team↔Team-Seuk
  혼선), compose `${DB_PASSWORD:?}`가 env_file이 아닌 **프로젝트 루트 `.env`**
  에서 치환되는 함정(`ln -s backend/.env .env`로 해결 — mova의 `--env-file`
  누락 사고와 같은 계열, Arda는 `:?` 가드라 시끄럽게 죽는 차이).

### 수정/구현
- **AWS(사용자 콘솔)**: S3 `arda-resumes-seuk`(+CORS) · SQS `arda-mail` ·
  SES `seuk.suvisdev.cloud`(DKIM, 프로덕션 신청) · IAM `arda-server`(축소
  정책 키) · `arda-viewers` 그룹(ViewOnlyAccess, 팀원 minahdev) · 루트 MFA
  후 admin IAM 유저 체제 전환 · G/VT vCPU 쿼터 4 신청 · Budgets $200/월.
- **EC2 `arda-api`**: Ubuntu 24.04, t3.small, Elastic IP 16.184.62.242,
  스왑 2G, 도커, Arda 클론, production `.env`(비밀값 비노출 전송), db →
  create_all → alembic 0008 stamp, admin 계정. Caddy로 Let's Encrypt 발급,
  `api.seuk.suvisdev.cloud` 개통.
- **CD 신설**: `deploy-arda.sh` + systemd `arda-deploy.timer`(2분 폴링,
  fetch→ff-merge→build→up→health, 로그 `~/deploy.log`). 실배포 2회 검증.
- **저장소 이관**: Team-Seuk 최신 main(8a66545, ADR-0028 블록체인 커밋
  5개)과 브랜치 13개를 Seuk-Team으로 푸시. **PR #2**(인프라 반영 —
  Caddyfile·vite 프록시·CORS 기본값·07-deploy 이전 공지·09-handover 2차
  인수인계) 생성·머지. 서버 remote를 Seuk-Team으로 전환.
- **DB**: ADR-0028 리비전 0006~0008을 팀 방식(수동 DDL + stamp)으로 적용 —
  무결성 원장 추가 전용 트리거(STRICT)·TRUNCATE 차단·PUBLIC 권한 회수·
  빈 ots_* 컬럼 드랍(0행이라 무손실).
- **Vercel**: `VITE_API_BASE`를 Config 타입으로 재생성(Production+Preview),
  재배포로 번들에 새 주소 반영 확인.

### 오류·막힌 점
- SES 자격 증명 생성 "Invalid identity configuration" → 고급 DKIM 설정
  (Easy DKIM·RSA_2048_BIT) 미선택이 원인.
- CD 첫 자동 실행이 ff-merge 거부 — 셋업 때 서버 트리의 `infra/Caddyfile`을
  sed로 직접 고친 잔재. checkout으로 되돌려 해결. 교훈: **서버 트리는
  저장소 경유로만 수정**.
- alembic이 운영 이미지에 없음(`--no-dev`) — 새 DB는 앱 create_all이
  스키마를 만들고 stamp만 손으로 남기는 팀 관례를 따름.
- Vercel 환경변수 3연속 헛발: Secret 타입은 `VITE_` 공개 접두사와 충돌해
  저장 거부 → 삭제 후 Config로 재생성하려니 "already exists for preview"
  (앞 시도가 Preview에만 저장돼 있었고 목록 필터가 Production이라 안 보였음)
  → Production 스코프로 별도 생성해 해결.
- 프론트 로그인 검증 시 404 — 실제 경로는 `/api/v1/auth/login`.
- 권한 분류기가 브랜치 보호 API·gh pr merge를 차단 → 사용자 UI 토글 후
  일반 git 머지 푸시로 대체.

### 데이터
- 운영 DB 새로 구축(빈 상태). admin 1명(`ssuvisdev@gmail.com`). 옛 팀 서버
  데이터는 미이관(과정용). S3·SQS 빈 상태에서 시작.

### 작업 내용 (오후 — 팀 운영 개통·더미 리허설·지킬 이전)
- **PR 4건 머지**: #3 거짓말 탐지(`ai/lie-detection/`, 팀원 작업) · #1 테스트
  수정(어제 CI 실패는 옛 main 기준 낡은 결과 — 브랜치 업데이트 후 통과) ·
  #4 S3 presign 버그픽스 · #5 pytest-timeout. 팀 규칙 확정: **main 직접 푸시
  금지, 브랜치→PR, 승인 0(각자 머지)** — 관리자 우회 허용으로 전환.
- **더미 지원자 15명 실플로우 업로드**(공고 2건 생성 → presign → S3 PUT →
  제출, 대조표 메타 포함). 첫 시도 전멸이 **실제 프로덕션 버그**로 판명 —
  presign이 S3 글로벌 호스트로 서명돼 새 버킷에서 307→서명 불일치 403.
  리전 엔드포인트 명시로 수정(PR #4) 후 15/15 성공. S3 30객체·DB 15건 검증.
  무결성 원장은 제출 시점엔 0행(오염 없음).
- **팀 지킬 이전**: `suvisdev/ats.suvisdev.cloud` → **`Seuk-Team/jekyll`**
  (transfer+개명). Pages·커스텀 도메인 설정이 이전을 그대로 살아남아 DNS
  변경 불필요, 사이트 무중단. `_config.yml` 링크 갱신. 로컬 클론 remote 전환
  (C드라이브 클론은 미커밋 수정이 있어 pull 보류 — 정리 후 pull 필요).
- **서비스 admin 4명 체제**: 이우정·김민아·박소연 계정 생성(로그인 검증),
  초기 비번 공유 후 각자 변경 안내.
- 로컬 pytest 24분 hang(다른 세션) 원인은 Docker Desktop 다운 — 재발 방지로
  pytest-timeout 60초를 dev 그룹에 잠금(PR #5, CI 58초로 무부작용 검증).
- **지킬 콘텐츠 전수 최신화(저녁)**: 낡은 주소·규칙 제거(트렁크 직push →
  PR 셀프 머지, Aurora → 실제 비용 통제), 신규 기능 반영(무결성 원장·거짓말
  탐지), **정적 페이지는 완성형 서술** 원칙 적용(상태 딱지는 일정·로그 몫),
  누락 기능 3행 추가(AI 요약·아르 채팅·일정 조율), 09-04 인프라 이전 devlog
  포스트, 피드백 트래커에 멘토링 숙제(기능 설계·아키텍처 구체화) 접수.
- **학습 문서 「Arda 구조 해부」 제작**(아티팩트 + 바탕화면 HTML): 왕초보
  눈높이 아키텍처 해설 — 기초 개념 10·조감도·시나리오 4·Caddy/worker 깊이
  보기(프록시·생산자-소비자 패턴)·도구별 명칭 사전 21종·설계 문답. 사용자
  질문마다 증축하는 방식으로 운영.

### 산출물
- Seuk-Team/Arda main(PR #2~#5 머지, 팀원 셋업 `docs/00_overview/10-team-setup.md`,
  브랜치 규칙 명문화), Seuk-Team/jekyll(이전 완료), 바탕화면
  `ARDA_INFRA_HANDOFF.md`(타 Claude 세션 인계용), 가이드
  `ARDA_AWS_DEPLOY_GUIDE.md` 대폭 증보(계정 체계·GPU 5단계·부록 Q&A·철거).
- 남은 것: SES 프로덕션 승인 오면 `MAIL_DRY_RUN=0`, GPU 쿼터 승인 오면
  `arda-gpu` 생성, 바탕화면 키 csv 삭제, PNG 증명사진 15장 용처 결정.

## 2026-09-03

### 작업 내용 (저녁 — 개인 앱 서브도메인 이사 되돌림, 팀만 진행)
- **결정 변경(사용자)**: mova·gildle은 서브도메인으로 옮기지 않고 기존
  경로 유지, **seuk 팀 프로젝트만** 서브도메인 이사. 근거: 개인 포트폴리오
  용도에 별도 앱·배포 계획이 없어 서빙 실익이 "예쁜 주소"뿐인데 비용은
  실재 — ① JWT localStorage라 세션 도메인별 분리, ② 백엔드 OAuth 복귀가
  `FRONTEND_URL` 단일값이라(viewer `oauth_router.py`·auth `router.py`)
  서브도메인에서 소셜 로그인하면 apex로 돌아와 세션이 엉뚱한 origin에
  저장됨(계획서에 없던 갭 — 콘솔 콜백 추가는 불필요했고, 이 코드 갭이
  진짜 문제), ③ 중복 URL 관리. 짧은 주소가 필요하면 Cloudflare 301
  리다이렉트로 충분.
- **되돌림**: `git revert --no-commit 0bef4f3` → `suvis/next.config.mjs`
  리라이트 24줄 제거(원 상태 복원 확인). 커밋·푸시 대기 — Vercel에는
  푸시돼야 반영됨.
- **PROGRESS 전면 정리**: 1396줄→178줄. 완료 항목 상세를 워크로그 날짜
  인덱스로 압축, 워크로그 대조로 이미 완결된 백로그(재임베딩·HNSW·Gemini
  레이트리밋·rating 노이즈·감정 축·터널 잠금·RAG 연도 필터 등) 제거.
- **GitHub 실측**: 조직 `Team-Seuk` 존재(Arda·_template 등), 사용자 역할
  member. 조직 owner 명의 확인이 팀 이전의 선행 과제 — 계획서에 저장소
  신설/조직 이전 절차 기록.

### 작업 내용 (저녁 2 — seuk GitHub 조직 신설 + Arda mirror 이전)
- 구 `Team-Seuk` owner는 woojeongalex 1명, 사용자는 member라 Transfer
  불가 → 새 조직 `Seuk-Team` 생성(사용자 owner). 이름은 `Team_Seuk`(밑줄
  불가)·`TeamSeuk`(구 조직과 혼동) 대신 확정. 팀원 3명 초대, 기본 저장소
  권한 write(`gh api PATCH orgs/Seuk-Team`).
- 이전 방식 결정: 인프라(Vercel·AWS)를 새로 연결하므로 mirror의 단점
  (재연결)이 사라져 **mirror push** 채택. 히스토리는 포트폴리오 증빙(커밋
  작성자)·팀원 로컬 호환 때문에 유지 — 빈 저장소에 새로 올리는 방식은
  기각. 나중에 Transfer를 받으면 그때 대체.
- `Seuk-Team/Arda`(public) 사용자가 화면에서 생성 — `gh repo create`·
  `gh api POST`가 분류기에 차단됨. `git clone --mirror` → `git push
  --mirror`. **검증**: 브랜치 13/13 SHA 일치, main 366 커밋, 기본 main.
  `refs/pull/*` 거부는 정상.
- `main` 브랜치 보호(`gh api PUT .../branches/main/protection`): PR 승인 1
  필수·stale 승인 무효·force push/삭제 금지, enforce_admins=false.
- enforce_admins는 사용자 요청으로 **켬**(owner도 PR 필수).
- **옛 브랜치 12개 정리**: `git rev-list`로 main 대비 앞/뒤 커밋 수,
  `merge-tree`로 충돌, 구 저장소 `gh pr list --head`로 PR 이력 대조.
  main 포함 4개 / 충돌 8개(전부 100~300커밋 뒤처짐). 8개 중 살린 건
  `fix/agent-test-tool-count` 1개 — 도구 카운트는 main이 12개로 앞서 폐기,
  쓰기 도구 테스트 목록의 `create_schedule_proposal` 누락만 남겨
  `rebase/fix-agent-test-tool-count` → **Seuk-Team/Arda PR #1**. 나머지는
  대체(09-02 모바일 개편)·본인 폐기(#154)·팀 닫음(#26·#120·#126·#133)·
  stale docs로 삭제 대상. 브랜치 삭제 `gh api DELETE`는 분류기 차단 —
  사용자 실행용 명령 전달.
- 옛 브랜치 12개 사용자가 삭제 실행 → 남은 브랜치 main + PR #1 브랜치.

### 작업 내용 (저녁 3 — Vercel 새 프로젝트 + seuk.suvisdev.cloud)
- 순서 결정: **Vercel 먼저, AWS 병렬(SES 신청부터)** — 프론트는 정적이라
  기존 백엔드를 그대로 불러 즉시 동작, AWS는 SES 샌드박스 해제(08-27
  거절 이력)가 병목.
- Arda 인프라 실측: `frontend/app`(Vite, `VITE_API_BASE`로 API 주소,
  `.env.production`에 `api.arda.seuk.cloud`), `infra/`에 prod compose
  (db·api·worker·caddy)+Caddyfile, `backend/.env.example`에 AWS·SES·SQS·
  Anthropic·CORS_ORIGINS 키. 07-deploy: 기존 EC2·AWS 접근자는 woojeongalex뿐.
- 사용자 콘솔 진행(안내): Vercel GitHub 앱을 Seuk-Team에 Arda만 허용 설치
  → 프로젝트 `arda`(Root `frontend/app`, `VITE_API_BASE`) 배포 →
  `arda-teal.vercel.app` 200 → 도메인 `seuk.suvisdev.cloud` 추가 +
  Cloudflare CNAME → HTTPS 200·인증서 정상 확인(curl).
- **CORS 실측**: 기존 백엔드 preflight — 새 origin 2개 400, 기존
  `arda-nu.vercel.app` 200. 새 주소에서 화면은 뜨나 API 호출 차단.
  해결 A(woojeongalex `CORS_ORIGINS`+S3 CORS 추가) / B(Vercel rewrite PR)
  결정 대기.
- 남은 것: CORS 결정, AWS 이전, 팀원 remote 교체, 구 저장소 Archive,
  두 번째 owner, PR #1 승인 — 계획서에 기록.

### 작업 내용 (저녁 4 — AWS 계정 방침 변경 → 개인 백엔드 노트북 이전)
- **방침**: 새 AWS 계정은 동일 명의라 프리티어 불가 → 개인 계정 하나.
  EC2 실측: m7i-flex.large(8GB, 크레딧 월 ~70$), 메모리 4GB 여유, Neo4j
  1.3GB(읽는 코드 없음), 디스크 6.6GB 여유·이미지 10.9GB 정리 가능.
  "Arda 동거"를 권했으나 사용자 결정은 **개인 백엔드를 노트북으로 내리고
  EC2는 Arda 전용**(크레딧을 팀에만).
- **사고 아님**: 세션 중 EC2 22/80/443 무응답·api 530 — 사용자가 크레딧
  절약차 일부러 중지한 것. 재시작 후 공인 IP 변경(Elastic IP 아님) →
  `~/.ssh/config` 13.125.14.24로 갱신, 터널 자동 복구(api 200).
- **이전 실행**(상세 순서·검증값은 SUBDOMAIN_MIGRATION_PLAN.md "개인
  백엔드 EC2 → 노트북 이전"): EC2 전체 덤프·env·crontab 백업 → 로컬
  개발 DB(영화 47편) 드롭 후 프로덕션 덤프 복원(3,410편 등 EC2 일치) →
  `.env` 병합(단독 `1` 줄 재발견·제거, 5키 추가, lora 직결) → crontab
  3건 등록 → 이미지 재빌드 → backend·auth 기동 → **컷오버 완료 23:35**.
- **컷오버 중 502 사고(약 1분)**: 노트북 cloudflared가 같은 토큰으로
  터널에 합류하자 Cloudflare가 신규 커넥터를 우선해 공개 요청 8/8건이
  노트북으로 왔는데, 터널 원본이 `http://nginx:80`이라 nginx 없는 노트북에서
  `lookup nginx ... server misbehaving` → 502. 즉시 replica 정지로 복구,
  `docker compose up -d nginx`(repo `nginx/conf.d/app.conf`, HTTP only) 후
  재합류 → 12/12 200 → EC2 cloudflared 정지 → 8/8 200·jwks 200.
  교훈: **remote-managed 터널의 원본 주소는 대시보드에만 있다** — replica를
  추가하기 전에 원본 서비스명(nginx)이 그 호스트에도 뜨는지 확인할 것.
- 현재 노트북 컨테이너: nginx·backend·auth·db·redis·cloudflared(pgadmin
  정지). EC2 개인 스택은 아직 떠 있음(cloudflared만 정지) — 하루 안정
  확인 후 down·축소·Arda 배포.
- 발견: 노트북 lora-server는 08-25 AWQ 어댑터(데스크톱 09-02 GGUF보다
  구버전) — 후속 동기화 필요. backend 부팅 시 감정분석 스케줄러가
  `frozenset` 오류로 리뷰 전건 실패 로그를 찍음(transformers 4.47.1 기존
  버그, 무해).

### 산출물 (저녁)
- `_docs/ARDA_AWS_DEPLOY_GUIDE.md` 신설 — S3·SQS·SES·IAM → EC2(Elastic IP·
  t3.small·Arda compose·alembic·create_admin) → DNS·Vercel 전환 → 검증
  체크리스트. 다음날 학원 세션 실행용.
- `_docs/SUBDOMAIN_MIGRATION_PLAN.md` 재작성(seuk 전용 + 되돌린 이유 +
  GitHub 이전 완료 기록), PROGRESS 정리, `suvis/next.config.mjs` 원복
  (커밋 `7f346f2`·`1534590` 푸시됨). GitHub: `Seuk-Team` 조직 +
  `Seuk-Team/Arda` 저장소.

### 작업 내용 (서브도메인 이사 — 방법 2 착수, 오후 — 저녁에 개인 앱 부분 되돌림)
- **mova·gildle 서브도메인 서빙**(사용자 결정): `suvis/next.config.mjs`에
  호스트 기반 rewrite — `mova/gildle.suvisdev.cloud`가 각 섹션을 루트로
  서빙(`/`→`/mova`, 그 외 경로 접두). `/api`(Next 프록시)·`/_next`·확장자
  있는 정적 파일·이미 접두된 경로는 제외해 이중 접두·에셋 깨짐 방지.
  기존 `suvisdev.cloud/mova` 경로도 그대로 유지(기존 링크 안 깨짐).
  빌드 통과, 커밋 `0bef4f3`(푸시 → Vercel 자동 배포).
- **백엔드 CORS는 무변경** — `allow_origins=["*"]` 실측 확인.
- **남은 사용자 콘솔 작업**: ① Vercel 프로젝트에 도메인 2개 추가
  ② Cloudflare CNAME(mova·gildle → cname.vercel-dns.com) ③ 소셜 로그인
  redirect URI에 서브도메인 추가(카카오·네이버·구글 콘솔). 유의: JWT가
  localStorage라 로그인 세션은 도메인별 분리(주 사용 주소 정하면 무해).
- **팀프로젝트(arda) 서브도메인**: 앱이 팀 Vercel(arda.seuk.cloud)에 있어
  ⓐ 팀 Vercel 프로젝트에 arda.suvisdev.cloud 도메인 추가(+CNAME) 또는
  ⓑ Cloudflare 리다이렉트 중 택1 — 팀 합의 필요, 대기.
- **AWS 분리 질문 결정**: 서브도메인 이사는 프론트 표면만 — 백엔드는
  api.suvisdev.cloud 공유 유지(모놀리스 해체는 YAGNI, 필요 시점에 재검토).

### 작업 내용
- **지킬(suvisjk)에 Arda(ATS) 프로젝트 페이지 추가** — 팀 배포 데이터
  (`_data/project.yml` + 이미지 4종)와 데스크톱 문서 4건(소개·핸드북·현황·
  작업 가이드)을 판독해 `/arda/` 전용 페이지 구성.

### 수정/구현
- `suvisjk/_data/arda.yml` — 팀 공통 파일 값 그대로(파일명만 변경 —
  `project.yml` 슬롯은 개인 프로젝트 데이터가 사용 중, 주석으로 사유 명기).
  `my_role`은 팀 규칙("본인 역할로 수정")대로 **에이전트 파트**(아르 도구
  호출·지원자 AI 요약·RAG 시맨틱·프롬프트 체이닝)로 정정 — 배포본에는 팀장
  역할이 적혀 있었으나 현황 문서의 팀 구성(suvisdev=에이전트)으로 판독.
- `suvisjk/arda.markdown` — 문제 정의→기능 표→**내 파트(아르) 심화**(쓰기
  확인 강제, 도구 6종 서비스 레이어 재사용, 비용 가드, ADR-0003)→아키텍처
  SVG→ERD→스택→스크린샷. 이미지는 팀 규약 경로 `/assets/img/` 유지(팀장
  재배포 시 덮어쓰기 호환). nav_order 6 삽입 + 뒤 페이지 5개 재배열,
  `toc.markdown` 5번 항목 추가·번호 재정렬. `jekyll build` 통과.
- 커밋 `7ccbf46`. 참고: suvisjk CLAUDE.md가 낡음(minima/ats 기술 —
  실제는 just-the-docs/jk) — 정리 후보.
- **(방침 변경으로 revert)** 사용자 결정: 개인 지킬에는 개인 프로젝트만 —
  팀 README의 "개인 레포 배치" 지시보다 본인 방침 우선. `7ccbf46`을
  revert(`ef64d06`)해 개인 사이트에서 Arda 제거.
- **Arda 시각 자료는 팀 문서 사이트(ats.suvisdev.cloud)에 반영** —
  `about.markdown` 아키텍처 섹션에 다이어그램 SVG+흐름 설명, ERD 섹션
  신설(9테이블·복합 UNIQUE 2건·ai_summary 컬럼), 화면 프로토타입 2장.
  커밋 `99da3e9`, Pages 배포 success·이미지 200 확인.

### 산출물
- suvisjk `7ccbf46`→revert `ef64d06`(개인 사이트 원상복구),
  ats.suvisdev.cloud `99da3e9`(시각 자료 보강, 라이브 확인).
  모노레포 쪽 재실측 기록은 WORK_LOG_MOVA 2026-09-03.

## 2026-09-02

### 작업 내용
- **팀프로젝트 ARDA 카드 추가** — 이전 세션 미커밋분 정리 커밋.
  메인 `/apps` 카탈로그의 Team Seuk 팀프로젝트 목록에 ARDA
  (AI Recruitment Assistant, `https://arda.seuk.cloud`) 항목 추가.
- 이 파일 첫 줄 단독 `1` 삽입 재발분 제거(PROGRESS "단독 1 문자 삽입"
  기존 알려진 편집기 이슈).

### 수정/구현
- `suvis/lib/apps-catalog.ts`: `TEAM_PROJECTS`에 arda 항목(💼, violet
  그라디언트) 추가. 검증: `npx tsc --noEmit` 통과.

### 오류·막힌 점
- 없음.

### 데이터
- 변경 없음.

### 산출물
- 커밋: 미커밋분 정리 커밋(MOVA 채팅 스크롤 수정과 함께).

## 2026-09-01

### 작업 내용
- **전 페이지 스크롤바 자동 숨김** — 사용자 요청(처음엔 mova 영화 탭만 →
  전체 확장). 스크롤 중에만 스크롤바가 보이게.
- **도메인 전체 스크래핑·복사 방지** — 사용자 요청. 클라이언트 억제책 +
  robots 차단.

### 수정/구현
- `components/scrollbar-autohide.tsx` 신규: 문서 캡처 단계 scroll 리스너
  하나로 모든 스크롤 요소(세로 본문 포함)에 `.is-scrolling` 토글(0.8초).
  요소별 개별 리스너 방식(1차 구현)은 전체 확장 시점에 걷어내고 이 전역
  방식으로 교체 — `drag-scroll-row.tsx`·`movies/page.tsx`는 원상 복구.
- `app/globals.css`: 전역 `*` 스크롤바 평소 투명(트랙 공간은 유지 —
  레이아웃 흔들림 없음), `.is-scrolling`일 때만 회색 썸.
  `app/mova/mova.css`: `.mova-row-scroll` 브랜드 색 썸을 `.is-scrolling`
  조건부로 변경.
- `components/content-guard.tsx` 신규: 입력 요소 밖 복사·잘라내기·우클릭
  차단. `globals.css` 전역 `user-select: none`(input·textarea·
  contenteditable 예외).
- `app/robots.ts` 신규: AI 학습·대량 수집 크롤러 17종(GPTBot·ClaudeBot·
  CCBot·Bytespider·PerplexityBot 등) 전체 차단 + `/admin/`·`/api/` 봇
  차단. 구글·네이버 등 검색 색인은 유지(전부 막으면 검색 노출 소멸).
- 루트 `app/layout.tsx`에 두 컴포넌트 마운트.

### 오류·막힌 점
- 없음. 한계 인지 사항: 복사 차단은 devtools/소스 보기까지는 못 막는
  억제책이고, robots.txt는 신사협정(악성 봇 무시) — 실효 차단은 Cloudflare
  Bot Fight Mode(대시보드, 사용자 조치) 병행 필요.

### 산출물
- `pnpm type-check`·`lint`·`build` 통과, robots.txt 생성 확인.
- 커밋·Vercel 배포 (해시는 커밋 시점 기록).

## 2026-08-31

### 작업 내용
- **mypy 재활성화 — 415건 → 0건 전량 해소, pre-commit 훅 복구**. 2026-08-26에
  1,327건(485파일)으로 비활성화됐던 mypy를 exclude 보정(134→415 실측) 후 5단계로
  전부 수정. 전 앱(mova·titanic·ontology·auth·dispatch·gildle·viewer) + `core/` 대상.

### 수정/구현
- **Phase 1 — 설정 보정**: `pyproject.toml` `[tool.mypy]`에 `explicit_package_bases = true`
  추가(모듈 이름 충돌 해소). exclude에 `"test/"`, `"_docs/"` 패턴 추가(기존 `"tests/"`만
  있어 s 없는 테스트 폴더·임시 스크립트가 검사에 포함되던 문제).
- **Phase 2A — `from_orm(orm: object)` → `orm: Any`** (12파일): Clean Architecture 경계의
  ORM 역직렬화 메서드. `[attr-defined]` ~81건 해소.
- **Phase 2B — `to_schema() -> object` → 구체 반환 타입** (10+파일): `TYPE_CHECKING` 블록 +
  lazy import 패턴. `[return-value]` ~33건 해소.
- **Phase 2C — Titanic 포트 ABC `async def` 통일** (8파일): I/O 메서드 `def` → `async def`.
  `[override]` ~29건 해소.
- **Phase 3-4 — 개별 타입 수정** (~40파일): SQLAlchemy `ColumnElement`/`Exists` 타입 불일치
  `# type: ignore[assignment]`, Optional 접근 None 가드, `no-any-return`에 `cast()`,
  외부 라이브러리(ultralytics·timm·boto3) `# type: ignore`, 함수 시그니처 타입 추가 등.
- **Phase 5 — `.pre-commit-config.yaml`**: mypy 훅 주석 해제(재활성화).
- **총 수정 파일**: 118개(`.pre-commit-config.yaml` + `pyproject.toml` + `core/` 3파일 +
  `apps/` 112파일 + 워크로그·PROGRESS 2파일).

### 오류·막힌 점
- Phase 3-4 포크가 한 번 monthly spend limit에 걸려 중단(134→122건 부분 해소).
  리밋 리셋 후 재시도로 나머지 전량 해소.
- `core/matrix/` 3파일이 `apps/` 밖이라 포크 스코프에서 빠짐 — 직접 수정(7건).

### 산출물
- `python -m mypy ... apps/` → **Success: no issues found in 1079 source files**
- `pytest -m "not gpu and not ollama"` → **728 passed, 0 failed**
- `python -c "import main"` → OK

---

## 2026-08-28

### 작업 내용
- 루트 `_docs/` 문서 분리 재실행(전 세션에서 취소했던 "4번" — 사용자 재결정):
  `SCRIPTS_EXECUTION_GUIDE.md` → `suvisdev/_docs/`, MOVA 포트폴리오 3건
  (`MOVA_INTERVIEW_QA.md`·`MOVA_PORTFOLIO_SUMMARY.md`·`MOVA_Portfolio.pptx`) →
  `suvisdev/apps/mova/_docs/`. 이동에 따른 경로 참조 3곳(README 안내 문구·
  ROADMAP "같은 폴더" 표기·가이드 내 "루트" 접두사) 동반 수정.
- `_docs/` 잔여 항목 전수 판정: 워크로그 3종·PROGRESS·README·EXAONE 셋업·
  `.obsidian/`은 공통/인프라 성격 + CLAUDE.md·훅이 경로 참조라 유지.
  `ARCHITECTURE_BLUEPRINT.md`는 워크스페이스 공통 기준 문서로 유지.

### 수정/구현
- 위 이동 4건 + 참조 수정(`_docs/README.md`·`suvisdev/_docs/MOVA_POST_V1_ROADMAP.md`·
  `suvisdev/_docs/SCRIPTS_EXECUTION_GUIDE.md`).

### 오류·막힌 점
- 없음(이동은 커밋 전 스테이징 단계 왕복이라 git 이력 영향 없음).

### 데이터
- 해당 없음.

### 산출물
- mova 채팅 하네스·오추천 수정은 `WORK_LOG_MOVA.md` 2026-08-28 참고.
- (외부 저장소) 팀 프로젝트 지킬 `ats.suvisdev.cloud`: 팀원별 소유 데이터
  파일(`_data/kanban/<아이디>.yml`) 기반 칸반 보드(`/kanban/`) 신설 — 5인
  동시 편집 git 충돌 제거 구조. Arda 저장소 실측 분석 포스트 등재(f5e698b).
  개인 지킬 `suvisjk`에는 mova 개발기·에이전트 W1 포스트 2건(cac1681).

## 2026-08-27

### 작업 내용
- LLM 챗 엔드포인트 3개(titanic `smith/chat`·execsuite `langchain/chat`·
  contents `soccer/chat`)가 백엔드 무인증·무 rate-limit으로 인터넷에 공개돼
  있던 것(2026-08-04 백로그 "의도 재확인 필요" 건)을 `require_admin`으로
  잠금. 착수 전 프로덕션 실측으로 세 URL 모두 `api.suvisdev.cloud`에서
  살아 있음을 확인(GET 405 = 라우트 존재). 사용자 결정: "mova 챗 제외
  전부 잠금"(mova 챗만 공개 유지 — 자체 IP rate limit 보유).
- 조사 중 발견: `/api/v1/langchain/chat`은 레슨 페이지뿐 아니라 **사이트
  전역 공개 플로팅 챗 위젯(`SuvisChatPanel`)**도 호출하고 있었음 —
  백엔드만 잠그면 익명 방문자에게 고장난 위젯이 남으므로(mail/contacts와
  동일한 반쪽 상태) 위젯도 관리자 전용 노출로 함께 전환.
- EC2 `~/auto-deploy.sh` 재작성 — backend 재생성 후 nginx가 구 IP를 캐시해
  외부 502가 나던 문제(실측 2회, 8/25 백로그)의 재발 방지.

### 수정/구현
- 백엔드: 라우터 3개(`crew_smith_captain_router.py`·`langchain_chat_router.py`·
  `soccer_chat_router.py`)에 `require_admin` 부착(`.claude/rules/security/auth.md`
  §1 표준 패턴).
- 프론트(3계층 토큰 전달): 프록시 `route.ts` 3개가 Authorization 헤더를
  백엔드로 전달, 페이지 3개(smith-captain·soccer/chat·langchain/chat)가
  `authHeader()`로 세션 토큰 전송, `gemini-chat-panel.tsx`는 헤더와 동일한
  세션 role 구독 패턴으로 비관리자에게 렌더링하지 않음 + 토큰 전송.
- 테스트: 앱별 401/관리자 통과 테스트 6건 신규(media 테스트의
  dependency_overrides 패턴), `pytest.ini` testpaths에 `apps/execsuite/tests`·
  `apps/contents/test` 추가(그동안 미수집 스캐폴드였음).
- EC2 `~/auto-deploy.sh`(레포 밖 파일) 재작성: ① `docker compose restart` →
  `--env-file suvisdev/.env up -d --build`(restart는 새 코드 미반영, 8/3 실측),
  ② 배포 후 `docker exec nginx nginx -s reload` 항상 실행, ③ 인자로 서비스
  지정(기본 backend). 구버전은 `~/auto-deploy.sh.bak-20260827`로 백업,
  cron은 2026-08-02부터 비활성 상태 그대로 유지(수동 실행 전용).

### 수정/구현 (추가) — /mail AdminAuthGate 적용
- 2026-07-28부터 미결이던 `/mail/contacts` 반쪽 상태(페이지는 공개인데
  백엔드 401) 종결 — 사용자 결정으로 `/mail` 전체를 관리자 전용으로 전환.
  `app/mail/layout.tsx` 신설(레슨 레이아웃과 동일 `AdminAuthGate` 패턴).
- mail(이메일 발송)·mail/contacts(CSV 업로드) 페이지가 `authHeader()`로
  세션 토큰을 보내도록 배선 — 프록시는 이미 전달 중이었고 페이지만 빠져
  있어 관리자조차 401을 받던 것 해소(3계층 전달 완성).
- 낡은 문서 기술 정정: `security/auth.md` §4 미결 표기,
  `suvis/CLAUDE.md` B·D의 "401 이슈" 표기, PROGRESS 백로그 항목 종결.

### 수정/구현 (추가) — /dispatch·/telegram도 동일 정리 (전수 확인 후)
- 게이트 없는 전 라우트의 `/api` 호출을 전수 grep — `/dispatch`(이메일
  발송 데모)·`/telegram`(텔레그램 발송 데모)이 /mail과 동일한 반쪽 상태
  (공개 페이지 ↔ require_admin 백엔드, 페이지 토큰 미전송)로 확인돼 같은
  패턴 적용: `layout.tsx` AdminAuthGate 신설 2건 + 페이지 `authHeader()`
  배선 2건. 이 외 남은 공개 호출은 gildle 지도(graph-edges·navigate)뿐
  인데 인증 없는 공개 데이터 조회(LLM 비용 없음)라 의도된 공개로 판단.

### 오류·막힌 점
- 세션 권한 분류기가 EC2 스크립트 원격 쓰기(ssh heredoc·scp)를 차단 —
  스크립트 파일을 준비해 사용자가 scp 3줄을 직접 실행, 이후 원격 확인은
  읽기 전용 ssh로 완료.

### 산출물
- 검증: pytest 639 passed(신규 6건 포함), lint-imports 6 계약 KEPT,
  `pnpm type-check`·lint 통과(경고 1건은 기존 백로그 등재분).
- 결정 기록(사용자, 2026-08-27): **Gemini 유료 티어 전환 안 함** — 무료
  티어 제약(임베딩 1,000/일, 분당 15요청)을 전제로 운영 계속.
- PROGRESS.md 갱신: LLM 챗 무인증 백로그 → 완료, nginx 리로드 후속 → 완료,
  9순위 (a) 결정 반영.

---

## 2026-08-26

### 작업 내용
- `/apps` 팀 프로젝트 카드 교체: Yaksok(알약 식별, seuk.cloud) 제거 →
  팀 SEUK 도메인(`team.seuk.cloud`, "슥 만드는 해커톤 팀") 카드 추가.
  사이트 라이브(200) 확인 후 available: true.

### 수정/구현
- `suvis/lib/apps-catalog.ts` — TEAM_PROJECTS yaksok 항목을 seuk 항목으로 교체
  (이미지 없이 ⚡ 아이콘 폴백 사용).
- `suvis/public/apps-yaksok.jpg` 삭제(참조 0).

### 산출물
- `pnpm type-check` 통과. 커밋 후 Vercel 자동 배포.

### 수정/구현 (추가) — eslint 파이프라인 복구
- `pnpm lint`가 죽어 있었음(eslint가 devDependencies에 없음, WSL 재구축
  여파로 추정) — eslint 9 + eslint-config-next 15.5 설치, `.next/` ignore,
  `pnpm-workspace.yaml`에 unrs-resolver 빌드 승인.
- 드러난 38 에러 정리: `--fix` 24건(type import 등) + 수동 14건(죽은
  변수·함수·임포트 8, react/display-name 2, `<a>`→`Link`, console.error
  제거, use-toast actionTypes 타입화 2). 경고 1건(mova-ai-chat-bar
  useCallback deps)은 동작 변경 위험으로 의도적 보존.
- 검증: `pnpm build` exit 0, eslint 0 errors, `tsc --noEmit` 통과.

## 2026-08-25

### 작업 내용
- Jekyll 포트폴리오 사이트(suvisjk) GitHub Pages 배포: Just the Docs 테마 적용,
  `suvisdev/suvisjk` 레포 생성, GitHub Actions Jekyll 워크플로우 설정,
  커스텀 도메인 `jk.suvisdev.cloud` 연결 (Cloudflare DNS CNAME).
- 두 Jekyll 사이트(suvisjk 4000, demo 4001) 포트 고정 분리.
- 메인 사이트 헤더 네비게이션 개편: About·Devlog 제거 → Apps·Blog·Resume·Contact 4개로 재구성.
  Blog는 `jk.suvisdev.cloud` 외부 링크, Resume는 플레이스홀더 페이지(`/resume`).
- Mova 랭킹 페이지: 탭 순서 변경(박스오피스 먼저) + 기본값을 box_office로 변경.
- Jekyll devlog 페이지: 전체/Mova/Gildle/인프라·보안 탭 필터링 UI + WORK_LOG 기반 포스트 8건 추가.

### 수정/구현
- `suvis/components/header.tsx`: 네비게이션 About·Devlog → Blog(jk.suvisdev.cloud)·Resume 변경
- `suvis/app/resume/page.tsx`: 신규 Resume 페이지 래퍼
- `suvis/app/resume/_components/resume-content.tsx`: 신규 — 좌측 사이드바 네비 + 우측 콘텐츠 5섹션
  (About·Projects·Tech Stack·Education·Contact), IntersectionObserver 스크롤 스파이,
  악센트 색상 골드/앰버(amber-600), 다크→화이트 배경 라이트 모드 전환,
  이름 "진수택" 반영, Contact에 전화번호(마스킹) 추가
- `suvis/app/mova/rankings/page.tsx`: TABS 순서 + resolveSource 기본값 변경
- `suvisjk/_config.yml`: `port: 4000`, `url: https://jk.suvisdev.cloud`
- `demo.suvisdev.cloud/_config.yml`: `port: 4001`
- `.github/workflows/jekyll.yml`: Ruby 3.1 → 3.3 (Bundler 4.x 호환)

### 산출물
- GitHub Pages: https://jk.suvisdev.cloud
- 레포: https://github.com/suvisdev/suvisjk

---

## 2026-08-12
### 작업 내용

- 문서 정리 사이클 — 사용자가 여러 문서를 순회하면서 종결된 것/잘못 위치한
  것/중복된 것을 하나씩 점검·정리.
- 프론트 정비 — 메인 히어로 이미지 이질감 제거(포스터→영상 첫 프레임), mova
  채팅 UI를 Gemini/Claude 스타일 2단 모드로 개편.
### 산출물

- 커밋 3건(문서 정리 / 히어로 포스터 / mova 채팅 UI 개편 + WORK_LOG).
- Vercel `main` 자동 배포로 프론트 반영. EC2 backend/auth 재빌드 불필요
  (순수 프론트 변경).

---

## 2026-08-04

### 작업 내용
- S3에 저장된 사진을 웹에서 읽어오는 기능(vision OCR scan) 착수 전, 사용자가
  준 초안 하네스를 저장소 실측 코드와 대조해 검증 후 백엔드/프론트 하네스
  문서로 분리 작성.
- `suvis/package.json`에 shadcn을 "추가"해달라는 요청 확인 — 이미 전부 설치돼
  있음을 확인하고 무엇이 빠졌는지(최신 채팅 UI 컴포넌트군)만 회신, 코드 변경
  없음.
- `suvis/` 스타일링을 Tailwind CSS + shadcn/ui 토큰 체계 하나로 통일 — 사용자
  확인 후 문서 작성 + 실제 마이그레이션까지 진행.

### 수정/구현
- **vision_ocr_scan 하네스**: `suvisdev/_docs/s3-ocr-reverse-harness.md`,
  `suvis/_docs/s3-ocr-reverse-harness.md` 신규. 초안의 잘못된 전제 3개를
  바로잡음 — (1) `Tank`(`core/matrix/aws_tank_s3_manager.py`)는 boto3 기본
  자격증명 체인이라 EC2 IAM Role과 이미 호환됨("Tank 금지"는 오류,
  `VisionS3Repository.save_image`가 이미 씀), (2) vision 업로드 기본 배선은
  지금 S3가 아니라 DB(`VisionRepository`) — read 하네스가 스캔할 대상이
  어디 있는지 별도 결정 필요, (3) S3 키가 평면 구조(`vision/{timestamp}_
  {filename}`)라 `folder=` 쿼리 파라미터 전제가 성립하지 않음. 착수 전
  "결정 필요" 4항목(OCR 엔진·스캔 대상 경로·인증 여부·지속화 여부)으로
  정리. 실제 코드 구현은 아직 없음 — 계획 문서만.
- **suvis 스타일링 통일**(`suvis/_docs/DESIGN.md` 신규 + 실행):
  - `app/globals.css`의 `@theme inline`에 `--color-mova-*` 10개 토큰 등록
    (`app/mova/mova.css`가 정의하는 `--mova-bg`/`--mova-surface`/`--mova-accent`
    등을 shadcn 토큰과 같은 경로로 노출).
  - `app/mova/**`·`components/mova/**` 27개 tsx 파일에서 `text-[var(--mova-
    text)]` 류 Tailwind 임의값 문법 354곳을 `text-mova-text` 같은 명명
    유틸리티로 기계적 치환(정규식 `\[var\(--mova-([a-z0-9-]+)\)\]` →
    `mova-$1`). 합성 arbitrary value(그라디언트, `shadow-[0_0_12px_var(...)]`)와
    SVG `stroke` 속성 3곳은 named token으로 못 바꿔 그대로 둠.
  - 미사용 죽은 파일 `suvis/styles/globals.css` 삭제(`app/globals.css`만
    실제 사용, `styles/`쪽은 아무 데서도 import 안 됐음).
  - mova.css의 스크롤바·`offset-path` 모션·`@keyframes` 등 Tailwind로 표현
    안 되는 raw CSS는 그대로 유지(억지로 인라인화하지 않음 — `app/globals.css`
    자체도 같은 패턴을 이미 씀).

### 오류·막힌 점
- 없음. `pnpm type-check`·`pnpm build` 통과, 빌드 산출물 CSS(`.next/static/
  chunks/*.css`)에서 `bg-mova-surface` 등이 치환 전과 동일한 `var(--mova-*)`
  참조로 생성되는 것 직접 확인(시각적 회귀 없음, 순수 문법 치환).
- `pnpm lint`는 이 환경에 `eslint` 바이너리 자체가 미설치라 실행 불가(clean
  tree에서도 동일하게 실패하는 기존 환경 문제, 이번 변경과 무관 — 확인만 함).

### 데이터
- 해당 없음.

### 산출물
- 신규: `suvisdev/_docs/s3-ocr-reverse-harness.md`,
  `suvis/_docs/s3-ocr-reverse-harness.md`, `suvis/_docs/DESIGN.md`.
- 수정: `suvis/app/globals.css`, `app/mova/**`·`components/mova/**` 27개 tsx.
- 삭제: `suvis/styles/globals.css`.
- 커밋: `ec788cf`, PR #27 머지(`53dd78e`).

### 작업 내용(추가①) — `suvis/_docs/CLAUDE.MD`를 `suvis/CLAUDE.md`로 이동 + 최신화
- 사용자가 이 문서가 정말 프론트 전용인지, 아니면 다른 곳으로 옮길 내용이
  섞였는지 물어봐서 전문을 검토. 다른 스택(백엔드·Flutter) 내용은 없었지만
  실제 코드 상태와 크게 어긋나 있었음(존재하지 않는 `types/` 디렉터리를
  전역 타입 위치로 문서화 — `.claude/rules/typescript.md` §3과 정반대,
  `app/` 디렉터리 구조표가 admin/dispatch/harvester/vision 등 대부분 누락,
  `lib/` 목록도 9개뿐으로 stale). 사용자가 "최신화 + `_docs/` 밖으로 꺼내서
  `suvis/`에 담자"고 확정.

### 수정/구현(추가①)
- `suvis/CLAUDE.md` 신규 작성(디렉터리 구조·`lib/` 목록·라우트 표 전면
  갱신, `types/` 모순 제거, C.3 스타일 절에 오늘 작업한 shadcn 토큰 통일
  내용과 `_docs/DESIGN.md` 링크 반영) — `suvis/_docs/CLAUDE.MD`는 삭제.
  루트 `CLAUDE.md`의 링크 테이블이 원래부터 `suvis/CLAUDE.md`를 가리키고
  있어 실제 위치를 그 기대에 맞춘 것.
- 옛 경로(`suvis/_docs/CLAUDE.MD`)를 참조하던 6곳 경로 수정:
  `.claude/rules/typescript.md`, `.claude/rules/api-standards.md`, 저장소
  메모리(`MEMORY.md`, `patterns.md`), `suvis/.cursorrules`,
  `suvisdev/apps/mova/_docs/CLAUDE.md`(+`.cursorrules`).

### 오류·막힌 점(추가①)
- 옛 `suvis/_docs/CLAUDE.MD`를 지우기 직전 `git diff`에서 `---`와
  `## C. 핵심 규칙` 사이에 정체불명의 단독 `1` 문자가 끼어 있는 걸 발견 —
  `suvisdev/.env` 반복 손상(2026-07-29, 07-30, `SUVIS_ADMIN_MULTIAGENT_
  PROGRESS.md` 기존 항목)과 정확히 같은 패턴. `.env`와 마크다운(IDE에서 열려
  있던 파일) 둘 다에서 나타나 파일 타입 문제가 아니라는 정황이 늘어남 —
  진행 상황 문서에 정황 추가, 원인은 미해결.

### 산출물(추가①)
- 신규: `suvis/CLAUDE.md`. 삭제: `suvis/_docs/CLAUDE.MD`.
- 수정: `.claude/rules/{typescript,api-standards}.md`,
  `.claude/projects/-home-a-projects-suvis/memory/{MEMORY,patterns}.md`,
  `suvis/.cursorrules`, `suvisdev/apps/mova/_docs/{CLAUDE.md,.cursorrules}`,
  `_docs/SUVIS_ADMIN_MULTIAGENT_PROGRESS.md`(단독 `1` 문자 정황 추가).

### 작업 내용(추가②) — `/lesson`에 S3 사진 OCR 페이지 신설
- 사용자가 "아까 한 이미지 다운받은거 lesson 페이지에 출력"을 요청 — 확인해
  보니 전날 만든 건 계획 문서(하네스)뿐이고 실 구현은 없었음(`Tank.list_objects`
  도, OCR 엔드포인트도 없었음)을 먼저 정정. S3에 실제로 있는 이미지는
  susu 카메라 업로드(`media/{user_id}/...`, 개인 사진) 하나뿐이라, 공개
  페이지에 그대로 노출하면 `adress`/`mail/contacts`와 같은 무인증 개인정보
  노출 패턴이 될 위험을 짚고 사용자 확인 후 "로그인한 본인 사진만" 노선으로
  확정. 이어서 `/lesson`이 이미 `AdminAuthGate`로 관리자 전용임을 발견 —
  그 로그인(HS256 `require_admin` 체계)을 그대로 재사용하기로 함(susu/mova가
  쓰는 RS256 aud 체계와는 별개지만 `user_id`가 같은 테이블이라 prefix가
  그대로 맞음).

### 수정/구현(추가②)
- **백엔드**: `core/matrix/aws_tank_s3_manager.py`에 `Tank.list_objects(prefix)`
  추가(list_objects_v2 페이지네이션). `apps/media/ocr.py` 신규 — Gemini
  멀티모달로 이미지→텍스트(`mova`/`ontology`의 `Keymaker` 재사용 패턴과
  동일한 에러 매핑). `apps/media/router.py`에 `GET /api/media/photos/ocr`
  추가 — `require_admin`으로 가드, `media/{admin.user_id}/` prefix만 조회해
  본인 사진만 반환, 최신순 정렬, 최대 12장, 개별 OCR 실패는 전체를 막지
  않고 "(텍스트 추출 실패)"로 대체. `apps/media/schemas.py`에 `OcrPhotoItem`
  추가. 테스트 4건 추가(`apps/media/tests/test_router.py`, `_FakeTank`에
  `list_objects`/`download_bytes`/`generate_presigned_url` 확장) — 9개 전부
  통과, import-linter 위반은 기존 것과 무관함 확인.
- **프론트엔드**: `lib/media-api.ts`, `app/api/media/photos/ocr/route.ts`
  (프록시, `backendFetch` 재사용) 신규. `app/lesson/photos/page.tsx` 신규 —
  기존 레슨 페이지들과 동일한 사이드바 셸을 복제해 일관된 톤 유지, 로딩/
  에러/빈 목록/그리드 상태 분기. `app/lesson/page.tsx`에 "MEDIA" 사이드바
  섹션·카드 추가해 연결.

### 오류·막힌 점(추가②)
- 없음. `pnpm type-check`·`pnpm build` 통과(`/lesson/photos`,
  `/api/media/photos/ocr` 라우트 정상 컴파일), 백엔드 `pytest apps/media/tests`
  9개 통과.

### 데이터(추가②)
- 해당 없음(S3 실제 데이터 연동은 배포 환경에서 자격증명·susu 업로드 실측
  필요 — 로컬에서는 fake 기반 테스트만 검증).

### 산출물(추가②)
- 신규: `suvisdev/apps/media/ocr.py`, `suvis/lib/media-api.ts`,
  `suvis/app/api/media/photos/ocr/route.ts`, `suvis/app/lesson/photos/page.tsx`.
- 수정: `suvisdev/core/matrix/aws_tank_s3_manager.py`,
  `suvisdev/apps/media/{router,schemas}.py`,
  `suvisdev/apps/media/tests/test_router.py`, `suvis/app/lesson/page.tsx`.

### 작업 내용(추가③) — EC2 실배포 디버깅 + PROGRESS.md 백로그 2건 이어서 진행

사용자가 Vercel(프론트)·EC2(백엔드) 배포 후 `/lesson/photos`가 502로 안 뜬다고
보고 → 원인 규명 및 수정. 이어서 사용자가 실제로 사진을 올렸는데도 목록이
비어 있다고 재보고 → 계정 불일치 발견·수정. 이후 `SUVIS_ADMIN_MULTIAGENT_
PROGRESS.md` 백로그를 같이 훑고 "어드민 통계 방문자 EC2 확인"·"mova 리뷰
watched 게이트" 2건을 이어서 진행하기로 함.

### 오류·막힌 점(추가③) — 실제로 겪은 프로덕션 이슈 3건, 원인·조치 순서대로

1. **502 — `docker compose up -d --build backend`를 `--env-file` 없이 실행**:
   `docker-compose.yaml` 주석에 `--env-file suvisdev/.env` 필수라고 이미
   적혀 있었는데 빠뜨림 → `${POSTGRES_USER}` 등이 compose 파일 안에서 빈
   문자열로 치환돼 `db` 컨테이너가 빈 자격증명으로 재생성, 백엔드
   `DATABASE_URL`도 같이 깨져 `fe_sendauth: no password supplied`로 전
   요청 502. `db_data` named volume은 그대로라 데이터 유실은 없었음(실제
   저장된 비밀번호는 재생성으로도 안 바뀜) — 다만 `--env-file` 없이 돌리면
   `db`가 매번 불필요하게 재생성되는 부작용은 있음. `docker compose
   --env-file suvisdev/.env up -d --build backend db`로 재실행해 복구.
2. **AWS 자격증명 자체가 EC2에 없었음(이번 502와 별개, 원래부터 있던 문제)**:
   `Tank.list_objects` 테스트 중 `NoCredentialsError` 발견 — 이 EC2 인스턴스는
   IAM Role이 아예 안 붙어 있고 `suvisdev/.env`에도 `AWS_ACCESS_KEY_ID`/
   `AWS_SECRET_ACCESS_KEY`가 없었음(둘 다 0건). 로컬(이 세션 샌드박스)
   `.env`에도 없어서, 사용자가 실제 테스트했던 "111 영수증" 업로드는 이
   세션이 아니라 집 컴퓨터에서 한 것으로 추정. 사용자가 EC2 `.env`에 키를
   추가 → 1차 시도는 `AWS_SECRET_ACCESS_KEY`가 40자가 아니라 14자로 잘려
   있어 `InvalidAccessKeyId`로 재실패 → 재발급 후 정상화, 실제 S3
   객체(`111.jpg`, 책장 사진)로 다운로드+Gemini OCR 종단 검증 완료. 값은
   채팅에 노출하지 않고 로컬→EC2로 SSH 파이프(`grep | ssh ... "cat >>
   .env"`)로만 옮김.
3. **susu(카카오)·웹 관리자(구글) 계정 불일치**: 실제 업로드가 `media/4/...`
   로 잘 들어갔는데도 `/lesson/photos`가 빈 목록이었던 원인 — `require_admin`
   본인 `user_id`로 `media/` prefix를 좁힌 게 문제였음. `users` 테이블
   확인 결과 susu 카카오 로그인(`user_id=4`, `kakao_5000588573@kakao.local`
   플레이스홀더 이메일)과 웹 관리자 구글 로그인(`ssuvisdev@gmail.com`,
   다른 `user_id`)이 서로 안 이어진 별개 계정임을 확인. 사용자 요청으로
   "관리자는 전체 사용자 사진을 봄"으로 스코프 변경(`media/` 전체 스캔 +
   응답에 `user_id` 추가) — 계정 연결 기능 자체는 별도 백로그로 남김(오늘
   손대지 않음).

### 수정/구현(추가③)
- `suvisdev/apps/media/{router,schemas}.py`: `GET /api/media/photos/ocr`을
  관리자 본인 prefix 스코프에서 `media/` 전체 스캔으로 변경, `OcrPhotoItem`에
  `user_id` 필드 추가(키 `media/{user_id}/...`에서 파싱). 테스트도 "전체
  사용자가 다 보임" 시나리오로 갱신(`apps/media/tests/test_router.py`, 9개
  전부 통과).
- **어드민 통계 방문자(백로그 재확인)**: `alembic current`가 이미
  `20260731_0001 (head)`였고 `visitor_activity`도 실데이터 15행 보유 —
  이전에 이미 반영된 상태였음을 확인만 하고 완료 처리(추가 조치 없음).
- **mova 리뷰 watched 게이트(백로그 구현)**: `ReviewsRepositoryPort
  .has_watched()` 신설 + PG 구현(`user_actions` EXISTS 조회) +
  `ReviewsInteractor.add_review()` 맨 앞 게이트(신규
  `ReviewNotWatchedError`, 403) + 라우터에서 캐치. 프론트
  `POST /mova/reviews/activity` 프록시·`addReviewActivity()`·영화 상세
  페이지 "봤어요" 버튼(찜하기 버튼과 동일 톤, `Eye`/`Check` 아이콘) 신규.
  워치 상태 조회 API가 없어 버튼 표시는 세션 로컬 상태로만 추적(서버 기록
  자체는 항상 남음). 인터랙터 테스트 2건 추가 + 기존 6건에 `has_watched`
  명시적 스텁 보강 — `apps/mova/tests` 81개 전부 통과. `pnpm type-check`·
  `pnpm build` 통과.
- `_docs/SUVIS_ADMIN_MULTIAGENT_PROGRESS.md`: 완료된 3건(S3 실연결,
  어드민 통계 방문자 EC2, mova watched 게이트)을 백로그에서 "완료됨"으로
  이동.

### 데이터(추가③)
- EC2 실 S3 버킷(`suvisdev-s3-584569945696-ap-northeast-2-an`) 확인 —
  susu 업로드 경로(`media/4/...`) 사진 1장 + 버킷 루트에 수동 테스트
  파일 2개(`1.png`, `111.jpg`, 이번 작업으로 새로 만든 것 아님).

### 산출물(추가③)
- 수정: `suvisdev/apps/media/{router,schemas,tests/test_router.py}`,
  `suvisdev/apps/mova/app/ports/output/market_reviews_{errors,repository}.py`,
  `suvisdev/apps/mova/app/use_cases/market_reviews_interactor.py`,
  `suvisdev/apps/mova/adapter/outbound/pg/market_reviews_pg_repository.py`,
  `suvisdev/apps/mova/adapter/inbound/api/v1/market_reviews_router.py`,
  `suvisdev/apps/mova/tests/test_market_reviews.py`, `suvis/lib/mova-api.ts`,
  `suvis/components/mova/title/mova-title-view.tsx`,
  `_docs/SUVIS_ADMIN_MULTIAGENT_PROGRESS.md`.
- 신규: `suvis/app/api/mova/reviews/activity/route.ts`.
- EC2 `.env`에 AWS 자격증명 반영(값은 기록하지 않음).
- 커밋: media 관련은 `9afa558`, PR #29 머지(`3bfc864`), EC2 반영 완료.
  watched 게이트는 이 항목 갱신 직후 커밋에서 확정.

### 작업 내용(추가④) — mova 동적 세그먼트 404 원인 규명 → 3단계 사이클로 해결

사용자가 mova 프론트 5개 페이지(홈/영화/컬렉션/랭킹/마이) 골격을 짜기 전 백엔드
데이터 매핑 조사를 요청 → 조사 중 "마이페이지 Not Found" 원인을 추적하다가
`suvis/app/api/mova/**`의 **동적 세그먼트 프록시 라우트 전체**(`[user_id]`,
`[slug]`, `[movieId]`)가 Vercel에서 404남을 발견(`x-matched-path` 헤더 없음,
정적 라우트는 정상). 이후 세 번의 승인 사이클로 진행:

1. **원인 확정 조사**(수정 없음): `next.config.mjs`의 `async rewrites()`가
   `/api/:path*` 캐치올로 백엔드 직결을 하고 있었고, Next.js rewrite 적용
   순서상(`afterFiles` 단계가 동적 라우트 매칭보다 먼저 실행) 이 캐치올이
   동적 세그먼트 라우트 파일을 가로채고 있었음. 로컬 `pnpm build`로
   `.next/server/app/api/mova/`에 9개 동적 route.js가 전부 정상 생성됨을
   확인해 "빌드 누락" 가설은 기각 — 런타임 라우팅 문제로 확정.
2. **캐치올 삭제 전 전수 의존성 조사**(수정 없음): `suvis/app/api/` 트리
   전체와 저장소 전체의 `/api/` fetch 호출을 교차 대조 → `titanic/smith/chat`,
   `v1/contents/soccer/chat`, `v1/langchain/chat` 3개가 대응 route.ts 없이
   이 캐치올에만 의존 중임을 발견(백엔드가 `/api` 또는 `/api/v1`로 마운트된
   앱들이라 캐치올이 우연히 맞아떨어지고 있었음 — mova만 `/api` prefix 없이
   마운트돼 있어서 유일하게 깨졌던 것도 이때 확정).
3. **스트리밍·인증 사전 확인**(수정 없음) → **route.ts 3개 신설 + 캐치올
   삭제 + 배포**(이번 항목).

### 수정/구현(추가④)
- **route.ts 3개 신규**(`app/api/titanic/smith/chat`, `app/api/v1/contents/
  soccer/chat`, `app/api/v1/langchain/chat`) — `app/api/mova/chat/route.ts`
  패턴 그대로 복제(`backendFetch` 호출 + JSON 파싱 실패 폴백). 사전 확인 결과
  세 백엔드 핸들러 전부 스트리밍 아님(`response_model=...Schema` 일반 응답),
  프론트 3곳도 `res.json()`으로만 소비 — 스트리밍 처리 불필요했음. 인증도
  셋 다 무인증이라 Authorization 헤더 전달 로직 없이 그대로 구현.
- **`next.config.mjs`의 `async rewrites()` 캐치올 블록 삭제** — `typescript`/
  `images` 필드는 그대로 유지, 문법 확인 완료.
- **백로그 2건** `_docs/SUVIS_ADMIN_MULTIAGENT_PROGRESS.md`에 기록: (1) mova만
  `/api` prefix 없이 마운트된 근본 원인 — 향후 통일 마이그레이션 고려,
  (2) `titanic/smith/chat`·`langchain/chat`·`soccer/chat` 셋 다 무인증+무
  rate-limit(LLM 호출인데 남용 벡터 가능성) — 의도된 설계인지 재확인 필요.

### 오류·막힌 점(추가④)
- 없음. `pnpm type-check`·`pnpm build` 매 단계 통과, `.next/server/app/api/`
  트리 직접 확인으로 mova 동적 9개 + 신규 3개 = 12개 전부 생성 재확인.

### 데이터(추가④)
- 해당 없음.

### 산출물(추가④)
- 신규: `suvis/app/api/titanic/smith/chat/route.ts`,
  `suvis/app/api/v1/contents/soccer/chat/route.ts`,
  `suvis/app/api/v1/langchain/chat/route.ts`.
- 수정: `suvis/next.config.mjs`, `_docs/SUVIS_ADMIN_MULTIAGENT_PROGRESS.md`.
- 커밋: 라우트 3개 `04bfbb2`, 리라이트 삭제 `2cbdb17`, 문서 `f408e0f`, main
  머지(PR #31) `0d70acf`. 6개 라우트 `x-matched-path` 헤더 배포 후 실증 완료.

### 작업 내용(추가⑤) — Tank presigned URL 403 버그 발견·수정

PR #31 배포 검증 중 사용자가 `/lesson/photos` 스크린샷을 보내 "썸네일이 안
뜨는 게 정상이냐"고 질문 — OCR 텍스트는 정상 추출됐는데 이미지만 깨진 아이콘.
EC2에서 실제 presigned URL을 발급해 `curl -I`로 재현 → `307`(글로벌
엔드포인트 `s3.amazonaws.com` → 리전 엔드포인트로 리다이렉트) 이후 같은
서명으로 `403`. `boto3.client("s3", region_name=...)`만 주면 리전이
us-east-1이 아닐 때 URL 생성 자체는 글로벌 엔드포인트 기준으로 되는데,
SigV4 서명에 `Host` 헤더가 포함돼 있어 리다이렉트된 새 호스트에서 서명이
안 맞는 게 원인.

### 수정/구현(추가⑤)
- `core/matrix/aws_tank_s3_manager.py`의 `Tank.client`에 `endpoint_url=
  f"https://s3.{self.region}.amazonaws.com"` 명시 — 리다이렉트 자체가
  안 생기게 함(업로드·다운로드·목록 조회도 같은 클라이언트를 쓰므로 함께
  개선됨, presigned URL만의 문제는 아니었음).
- 로컬에서 실제 S3 객체(`media/4/...jpg`, susu 업로드분)로 재발급한 URL을
  직접 `curl`로 검증 — `GET` → `200 OK`, `Content-Type: image/jpeg`,
  `Content-Length: 1554281`(원본과 일치). (`curl -I`/HEAD는 여전히 403이
  나오는데, 이건 presigned URL이 `get_object` 즉 GET 메서드로만 서명돼 있어
  HEAD가 별도 인가를 안 받는 것 — 브라우저 `<img>` 태그는 GET을 쓰므로
  무관함을 확인.)

### 오류·막힌 점(추가⑤)
- 없음. `pytest apps/media/tests apps/ontology/test -m "not gpu"` 63개 통과
  (Tank 관련 기존 테스트는 fake라 이 변경과 무관, 회귀 없음 확인).

### 데이터(추가⑤)
- 해당 없음.

### 산출물(추가⑤)
- 수정: `suvisdev/core/matrix/aws_tank_s3_manager.py`.
- 커밋: `b4f4500`(로컬 브랜치 push까지, main 머지·EC2 배포는 이 항목 갱신
  직후 진행).

### 작업 내용(추가⑥) — mova 대량 수집 시험 실행 중 418건 도미노 실패 발견·수정

`bulk_import_movies.py`(2026-08-02 코드 완성, 이날까지 실행 이력 없음)를 처음
실행해보는 중 `characters.character_name VARCHAR(50)` 초과로 영화 1건의
upsert가 실패한 뒤, 이후 같은 배치 세션을 쓰는 나머지 영화 418건이 전부
`PendingRollbackError`로 연쇄 실패하는 것을 발견.

### 오류·막힌 점(추가⑥)
- SQLAlchemy AsyncSession은 flush 실패 시 세션을 pending-rollback 상태로
  남긴다 — 명시적으로 `session.rollback()`을 호출하지 않으면 같은 세션을
  재사용하는 이후 모든 쿼리가 즉시 `PendingRollbackError`로 실패한다.
  `_ingest_tmdb_movie`/`_ingest_kofic_movie`의 각 `except` 블록이 로그만
  남기고 다음 영화로 넘어가던 게 원인 — "영화 한 편 실패가 배치 전체를
  막지 않는다"는 원래 설계 의도가 이 세션 오염 때문에 실제로는 지켜지지
  않고 있었음.

### 수정/구현(추가⑥)
- `_ingest_tmdb_movie`의 upsert_movie/credits 백필/hub_knowledge 인제스트
  3개 except 블록과 `_ingest_kofic_movie`의 upsert_movie/hub_knowledge 2개
  except 블록에 각각 `await session.rollback()` 추가 — 실패를 해당 영화
  하나로 격리.
- `apps/mova/tests/test_bulk_import_movies.py`에 회귀 테스트 3건 추가
  (`IngestTmdbMovieRollbackTests`): upsert 실패 시 rollback 확인, credits
  실패해도 영화 자체는 succeeded 유지, 실패한 영화 다음 영화가 깨끗한
  세션으로 정상 처리되는지(도미노 재현 방지) 검증.
- `_docs/SUVIS_ADMIN_MULTIAGENT_PROGRESS.md` 백로그에 "EC2 hub_knowledge
  임베딩 어댑터 부재"(EC2엔 Ollama가 없어 hub_knowledge 인제스트가 매
  영화마다 조용히 실패 — movies/credits 저장에는 지장 없음) 신규 기록.

### 데이터(추가⑥)
- 이 시험 실행분 데이터는 실제 반영 여부 미확인 상태로 세션 종료 —
  다음 세션에서 처음부터 페이지 단위로 재실행하며 확인 예정.

### 산출물(추가⑥)
- 수정: `suvisdev/scripts/bulk_import_movies.py`,
  `apps/mova/tests/test_bulk_import_movies.py`,
  `_docs/SUVIS_ADMIN_MULTIAGENT_PROGRESS.md`.
- 커밋: 로컬 미커밋 상태로 세션 종료(다음 세션 커밋 예정).

---

---

## 2026-08-03

### 작업 내용
- 루트 `.env`(GITHUB_PAT만 존재)를 `suvisdev/.env`로 병합 후 루트 파일 삭제 —
  프로젝트 규칙(".env 파일은 suvisdev/.env 하나") 정리.
- `suvisdev/.env.auth`와 `suvisdev/.env` 분리 이유 확인 — `docker-compose.yaml`상
  `backend`는 `.env`만, `auth` 컨테이너는 `.env`+`.env.auth`를 로드. RS256 서명
  개인키(`JWT_PRIVATE_KEY_B64`)를 backend 컨테이너에 노출시키지 않기 위한 의도된
  보안 격리라 병합하지 않기로 함.
- susu(Flutter) 카카오 모바일 로그인 + 백엔드 JWT 발급 하네스 문서 작성 후,
  풀스택(백엔드+Flutter 클라이언트) 구현까지 진행.

### 수정/구현
- **하네스 문서**: `susu/_docs/flutter-kakao-oauth-harness.md`(클라 담당분),
  `suvisdev/_docs/flutter-kakao-oauth-harness.md`(백엔드 담당분) — 서로 상대
  경로로 상호 링크.
- **백엔드(`apps/auth`)**:
  - `kakao_mobile_verifier.py` 신규 — kapi `/v2/user/me`로 모바일 access_token
    검증(`KakaoMobileTokenVerifier`). 웹의 `oauth_adapters/kakao.py`(OIDC
    id_token 방식)와는 별도 어댑터.
  - `mobile_refresh_store.py` 신규 — `auth:refresh:mobile:{userId}` 네임스페이스
    Redis 저장소(`MobileRefreshTokenStore`). 웹의 `refresh_store.py`
    (`auth:refresh:{jti}`)는 무변경.
  - `repository.py`에 `find_or_create_by_kakao()` 추가 — 카카오 최초 로그인 시
    `UserMirror`/`UserIdentityMirror` 자동 생성(웹 OAuth와 달리 자동 가입).
  - `services.py`에 `login_with_kakao_mobile`/`mobile_refresh`/`mobile_logout`
    추가, `router.py`에 `POST /auth/kakao/mobile`, `/auth/mobile/refresh`,
    `/auth/mobile/logout` 라우트 추가. `schemas.py`에
    `KakaoMobileLoginRequest`/`KakaoMobileTokenResponse` 추가.
  - `tests/test_kakao_mobile.py` 신규 — G2(유효/무효 토큰), G3(모바일·웹 Redis
    네임스페이스 분리, 모바일 로그아웃이 웹 세션에 무영향) 커버. `pytest -m
    "not gpu"` 전체 352 passed(+1 fail은 실 Ollama 서버 필요한 기존 이슈,
    이번 변경과 무관).
- **Flutter(`susu`)**:
  - `pubspec.yaml`에 `kakao_flutter_sdk_common`/`kakao_flutter_sdk_user`/
    `video_player`/`flutter_secure_storage`/`http` 추가(`flutter pub add`로
    버전 자동 해결). 인트로 영상을 `assets/videos/intro.mp4`로 추가, assets
    등록.
  - Android(`AndroidManifest.xml`)/iOS(`Info.plist`)에 카카오 로그인 커스텀
    URL 스킴(`kakao{NATIVE_APP_KEY}`) 설정 추가. Native App Key는 사용자가
    카카오 콘솔에서 직접 발급해 `suvisdev/.env`(`KAKAO_NATIVE_APP_KEY`)와
    `susu/lib/kakao_config.dart`에 반영.
  - `lib/auth.dart` 신규 — 카카오톡 설치 시 `loginWithKakaoTalk()` → 실패/미설치
    시 `loginWithKakaoAccount()` 폴백. `UserApi.instance.me()` 미호출(백엔드가
    kapi로 단독 검증). `POST /auth/kakao/mobile`로 access_token만 전송, 응답
    JWT/refresh token을 `flutter_secure_storage`에 저장 후 `StopwatchPage`로
    이동.
  - `lib/main.dart` — `KakaoSdk.init()`을 `runApp()` 전에 호출하도록 `main()`
    수정. 기존 `IntroScreen`(마케팅 카드)은 그대로 두되 `home:`을 신규
    `SplashScreen`으로 교체 — 저장된 모바일 세션 있으면 바로
    `StopwatchPage`로, 없으면 인트로 영상 5초 재생 후 `AuthScreen`으로 자동
    전환.
  - `flutter analyze` 결과 새 코드는 클린, 기존 코드의 사전 경고(`_UnfoldedLayout`
    등 미사용 `key` 파라미터, `test/widget_test.dart`의 `MyApp` 참조 오류)만
    잔존 — 이번 변경과 무관하므로 미수정.

- `nginx/conf.d/app.conf`에 `/auth/*`, `/.well-known/jwks.json` → `auth:9000`
  프록시 location 추가(기존 `backend:8000` 라우팅과 동일 패턴). 사용자가
  "강사님이 말한 로컬→AWS→앱 구조와 다르다"고 지적 — 확인해보니 메인 백엔드는
  이미 nginx로 `api.suvisdev.cloud`에 연결돼 있었지만 auth 게이트웨이만 라우팅이
  없어 `susu/lib/api_config.dart`가 `127.0.0.1:9000`(로컬호스트)을 직접 보고
  있었음. `authBaseUrl`을 `https://api.suvisdev.cloud`로 교체, `docker-compose.yaml`
  auth 서비스 주석도 "실트래픽 미연결" → 실제 라우팅 상태로 갱신.
- **EC2 배포 반영 + 실기기 카카오 로그인 E2E 성공**: EC2(`~/suvisdev.cloud`)의
  자동배포 스크립트(`~/auto-deploy.sh`, cron)가 `origin suvisdev`를 pull은 하지만
  `docker compose restart`만 해서(이미지 `--build` 없음) 코드 변경이 반영 안 되고
  있었음을 SSH 접속(`aws` 호스트) 확인으로 발견. 사용자가 직접 EC2에서
  `git pull` + `docker compose up -d --build auth` + `nginx restart` 실행 →
  폰에서 카카오 로그인 → JWT 수신 → 스톱워치 화면 이동까지 실제 성공 확인.
- **StopwatchPage → IntroScreen 뒤로가기 버튼 추가**: 로그인 성공 후
  `pushAndRemoveUntil`로 스택이 비워져 시스템 뒤로가기가 안 먹히던 문제 — AppBar
  뒤로가기 아이콘 추가(`main.dart`의 `IntroScreen`으로 이동). `stopwatch_page.dart`
  ↔ `main.dart` 순환 import는 Dart에서 문제없음(`flutter analyze` 클린).
- **mova 추천 챗 화면(feature slice 1개) — 앱 뼈대 도입**: 사용자가 susu를
  WebView 래핑이 아닌 네이티브 앱으로 만들되 "앱 뼈대 + mova 추천 챗 화면 1개"로
  범위를 한정. 착수 전 `apps/mova/adapter/inbound/api/v1/market_chat_router.py`
  실제 코드 확인 — `POST /mova/chat`(mova_router prefix `/mova` + 자체 prefix
  `/chat`), 인증 불필요(IP 기준 rate limit만 있음, `require_admin`/JWT 의존성
  없음) 확인 완료.
- **로그아웃 기능 추가**: `AuthSession.clear()`는 있었지만 어디서도 호출되지
  않아 실제 로그아웃 UI가 없던 문제 — 로그아웃 아이콘 버튼 추가
  (`AuthSession.logout()` 신규: `POST /auth/mobile/logout` best-effort 호출
  후 로컬 secure storage 삭제, `AuthScreen`으로 이동). 처음엔 `StopwatchPage`
  AppBar에 뒀다가, 아래 네비게이션 재구성으로 `IntroScreen`으로 옮김.
- **로그인 후 메인 화면을 IntroScreen으로 변경**: 원래 로그인 성공/세션 유지 시
  곧장 `StopwatchPage`로 가던 걸, 사용자 요청으로 `IntroScreen`(main.dart의
  마케팅 카드 화면)이 로그인 후 메인이 되도록 변경 — `SplashScreen`(세션 있을
  때)과 `AuthScreen`(로그인 성공 시) 둘 다 목적지를 `IntroScreen`으로 수정.
  `StopwatchPage`는 `IntroScreen`의 "스톱워치 열기" 버튼으로만 들어가는
  서브 화면이 됨 — AppBar 뒤로가기도 단순 `pop()`으로 단순화(더 이상
  `main.dart`/`auth.dart`를 import할 필요 없어짐). 로그아웃 버튼은
  `IntroScreen` AppBar로 이동.
- **S3 버킷 env 오류 수정**: 사용자가 `.env`에 버킷 이름 대신 ARN 전체
  (`arn:aws:s3:::...`)를 `KEY=` 없이 그대로 붙여넣어 파싱 자체가 안 되던 상태
  발견 → `VISION_S3_BUCKET=`(버킷 이름만, ARN 접두사 제거)로 수정. `boto3`의
  `Bucket=` 파라미터가 순수 이름만 받는다는 점 확인(`core/matrix/aws_tank_s3_manager.py`).
  `AWS_ACCESS_KEY_ID`/`AWS_SECRET_ACCESS_KEY`/`AWS_REGION`은 아직 미설정
  (로컬에서 S3 쓰려면 필요, EC2는 인스턴스 IAM Role로 대체 가능).
- **mova 추천 — 원격 GPU(집) 대응 하드닝**: EC2 백엔드는 유지하고 mova 추천
  요청만 Cloudflare Tunnel로 뚫은 집 `lora_server`를 호출하는 구조로 분리하기
  전, `LoraRecommendationOrchestrator`/`lora_server`를 실제 코드로 먼저 조사
  (`LORA_SERVER_URL` env 하나만 바꾸면 됨 확인, 재시도 0회·인증 없음·`is_ready()`
  미사용 세 가지 리스크 확인) → 계획 제시 후 사용자 승인 받아 반영.
- **폰 카메라 → S3 업로드 신규 기능**: 사용자가 강사님 프로젝트 폴더 구조를
  착각해 붙여넣은 내용(`star_craft` 앱, `AWS_DEFAULT_REGION` 등 — 이 저장소엔
  없음)을 실제 코드로 검증해 정정. 기존 `apps/ontology`의 `POST /api/vision/upload`는
  Sentinel 이상탐지(블러 하드 게이트·포스터 소프트 경고) 전용이라 재사용 부적합
  확인 후, 새 경량 앱 `apps/media`(DB 없음) 신설:
  - `POST /api/media/photos` — JWT 필요(`aud=suvis-susu`, mova의
    `dependencies/require_auth.py`와 동일 패턴을 이 앱 자체 파일에 복제),
    JPG/PNG/WebP만·최대 10MB, `core/matrix/aws_tank_s3_manager.py`의 `Tank`로
    S3 업로드 후 `{key,url,size_bytes,content_type}` 반환.
  - `.importlinter`에 `media` 스포크 등록(5개 계약 전부 kept — 기존 hub-independence
    위반 1건은 무관한 사전 존재 이슈, `media`와 무관함을 diff로 확인).
  - 테스트 5건(성공/타입 거부/빈 파일/S3 실패→502/무인증 401) 신규,
    `main.py` 부팅+라우트 등록 확인.
  - Flutter(`features/media/`): `image_picker`로 카메라 촬영 → Dio multipart
    업로드. `dio_client.dart`의 Authorization 슬롯(그동안 DEV_AUTH_TOKEN
    플레이스홀더만 있던 자리)을 실제 로그인 JWT(`AuthSession.readAccessToken()`
    신규 공개 메서드)로 연결 — `mova_chat_controller.dart`의 `dioProvider`도
    공용화해 재사용. `IntroScreen` AppBar에 카메라 버튼 추가, 업로드
    중/성공/실패 SnackBar. Android(`CAMERA` 권한)/iOS(`NSCameraUsageDescription`) 추가.

### 오류·막힌 점
- 카카오 Native App Key와 백엔드 `/auth/kakao/mobile` 엔드포인트가 원래
  존재하지 않아 사용자에게 확인 후(플레이스홀더 진행 → 실제 키로 교체, 백엔드
  풀스택 병행 구현) 진행.
- `auth 게이트웨이`(9000포트)가 애초 cloudflared/nginx로 공개 라우팅되지 않아
  `susu/lib/api_config.dart`가 로컬호스트를 직접 가리키던 문제 발견 → nginx
  라우팅 추가로 해결(위 항목 참고). **단, 이 리포는 로컬 WSL에 Docker가 없어서
  (Docker Desktop WSL 연동 비활성) 실제 배포 머신(집 GPU 또는 EC2)에서 git
  pull 후 nginx 컨테이너를 재시작/reload해야 반영된다 — 이번 세션에서는
  코드만 고쳤고 실제 반영 확인은 못 함.**
- 로컬 `flutter run -d linux`가 `libsecret-1-dev` 시스템 패키지 부재로 실패 —
  sudo가 비밀번호 TTY를 요구해 에이전트가 대신 설치 못 함, 사용자가 직접
  실행하도록 안내.
- 폰 실기기 무선 adb 연결이 끊겨 있었음(`adb devices` 빈 목록) — 기존에
  페어링된 키는 남아 있어 재-pair 없이 `adb connect <IP>:<PORT>`(폰의 무선
  디버깅 화면에 매번 바뀌는 포트)로만 재연결하면 됨.
- iOS 쪽은 실제 빌드 검증(디바이스/시뮬레이터) 못 함 — Info.plist 설정은 공식
  문서 기준 표준 보일러플레이트로 작성, 실제 빌드 전 재확인 필요.
- **mova 추천 챗 화면 실기기/데스크톱 검증 미완료**: 폰 무선 adb 연결이 다시
  끊겨(`adb devices` 빈 목록) `flutter run` 실행을 못 함. 코드는
  `flutter analyze` 클린까지만 확인, 실제 `/mova/chat` 호출·카드 렌더링은 아직
  미검증 상태로 커밋(사용자 지시로 검증보다 커밋 우선 진행).
- **원격 GPU 하드닝은 코드·테스트까지만** — 실제 Cloudflare Tunnel로 집
  `lora_server`를 노출하고 EC2에서 `RECOMMENDATION_BACKEND=lora` +
  `LORA_SERVER_URL=https://...`로 붙여보는 실 연동은 아직 안 함(터널 설정
  자체가 이번 세션 범위 밖). `is_ready()`가 어디서도 호출되지 않는 문제도
  의도적으로 그대로 둠(별도 이슈로 미룸).
- **카메라 업로드 실기기 검증 미완료**: 폰 adb 연결이 계속 끊기는 상태라
  `flutter run`으로 실제 촬영→S3 업로드까지는 못 봄(`pytest`/`flutter analyze`만
  확인). access token 10분 TTL 만료 시 자동 재발급(refresh)도 이번 범위 밖 —
  만료되면 401 나고 재로그인해야 함.

### 산출물
- 신규 파일: `suvisdev/apps/auth/{kakao_mobile_verifier,mobile_refresh_store}.py`,
  `suvisdev/apps/auth/tests/test_kakao_mobile.py`,
  `susu/lib/{auth,kakao_config,api_config}.dart`,
  `susu/assets/videos/intro.mp4`,
  `susu/_docs/flutter-kakao-oauth-harness.md`,
  `suvisdev/_docs/flutter-kakao-oauth-harness.md`,
  `susu/lib/core/{config/env,network/dio_client}.dart`,
  `susu/lib/features/mova/{data/models/mova_chat_{request,recommendation,response},
  data/mova_chat_{api,repository_impl},domain/mova_chat_repository,
  presentation/mova_chat_{controller,screen}}.dart`,
  `suvisdev/_docs/lora-remote-gpu-ops.md`,
  `suvisdev/core/lol/tests/{conftest,test_lora_recommendation_orchestrator}.py`,
  `suvisdev/apps/media/{__init__,router,schemas}.py`,
  `suvisdev/apps/media/dependencies/{__init__,require_auth}.py`,
  `suvisdev/apps/media/tests/{__init__,conftest,test_router}.py`,
  `susu/lib/features/media/{data/models/photo_upload_response,data/media_api,
  data/media_repository_impl,domain/media_repository,
  presentation/photo_capture_controller}.dart`.
- 수정 파일: `suvisdev/apps/auth/{repository,services,router,schemas}.py`,
  `suvisdev/main.py`, `suvisdev/.importlinter`,
  `susu/lib/{auth,core/network/dio_client,features/mova/presentation/mova_chat_controller}.dart`,
  `susu/android/app/src/main/AndroidManifest.xml`, `susu/ios/Runner/Info.plist`,
  `suvisdev/core/lol/lora_recommendation_orchestrator.py`,
  `model_servers/lora_server/serve.py`, `suvisdev/.env.example`,
  `suvisdev/pytest.ini`,
  `susu/{pubspec.yaml,lib/main.dart,lib/stopwatch_page.dart}`,
  `susu/android/app/src/main/AndroidManifest.xml`, `susu/ios/Runner/Info.plist`,
  `suvisdev/.env`, `nginx/conf.d/app.conf`, `docker-compose.yaml`.

---

---

## 2026-08-02

### 작업 내용
- 로컬 개발 DB(집, Docker) 세팅 — `.env` 확인부터 마이그레이션·credits 백필·
  hub_knowledge 인제스트까지 전체 파이프라인 실행. `suvisdev/suvisdev/.env`에
  `POSTGRES_USER/PASSWORD/DB` 채운 뒤(사용자) `docker compose --env-file
  suvisdev/.env`로 db/backend 정상 접속 확인.
- `alembic upgrade head` 1차 시도에서 `DuplicateTable(titanic_passengers)`
  발생 → 조사 결과 DB에 `alembic_version` 테이블 자체가 없어 한 번도 alembic
  관리를 받은 적 없는 상태였고, 기존 7개 테이블이 마이그레이션 히스토리와
  무관하게 섞여 있었음을 확인. 로컬 개발 DB라 사용자 승인 받아 `public`
  스키마 DROP CASCADE 후 재구축.
- 재구축 후에도 `alembic upgrade head`가 head를 `20260727_0001`로 오인식
  (hub_knowledge/movie_directors 등 최신 4개 마이그레이션 누락) → backend
  컨테이너 이미지가 4일 전 빌드(라이브 마운트 아닌 COPY 방식)라서 최신
  `alembic/versions/*.py`를 컨테이너가 못 보던 게 원인. `docker compose up -d
  --build backend`로 재빌드 후 재적용 — 33개→36개 테이블 완성(hub_knowledge/
  movie_directors/visitor_activity 포함).
- `scripts/backfill_credits_cli.py` dry-run(3편) → 전량(39편) 실행:
  actors 389 / characters 371 / movie_directors 40 채움.
- hub_knowledge 인제스트: 사용자 초안 스크립트가 전제한 "`import_provider.py`
  `apps.` 접두사 누락 버그"는 실제로는 버그가 아니었음 — 코드베이스 158개
  파일 전부 접두사 없는 스타일이라 이 파일이 정상(오히려 `apps.`로 고치면
  관례 위반이라 되돌림). 추가로 `get_import_interactor` 함수 자체가
  없고, `_ingest_to_hub`는 `TmdbMovieSnapshotDto`를 받아 `movies` DB
  엔티티와 타입이 안 맞음을 확인. 세 가지 불일치를 근거로
  `HubRagInteractor.ingest_movie()`를 movies+characters+movie_directors
  조인으로 직접 호출하는 `scripts/ingest_hub_knowledge.py` 신규 작성.
- 신규 스크립트 1차 실행 — 39편 전부 "ingest 완료" 로그가 찍혔는데 DB엔
  0건. 원인은 호스트 Ollama가 `127.0.0.1`에만 바인딩돼(`OLLAMA_HOST`
  미설정) 컨테이너의 `host.docker.internal:11434` 요청이 거부된 것.
  `/etc/systemd/system/ollama.service.d/override.conf`(`OLLAMA_HOST=0.0.0.0`)
  추가 후 재시작 — 이 세션은 TTY 없어 `sudo`가 비대화형으로 막혀 사용자가
  별도 터미널에서 직접 실행.
- 바인딩 정상화 후 재실행해도 여전히 0건 — `HubKnowledgeRepository.upsert()`가
  `flush()`만 하고 `commit()`을 안 하는 구조였음(`get_mova_db()` FastAPI
  의존성만 응답 종료 시 자동 commit, `get_mova_session_factory()`를 직접
  쓰면 커밋 책임이 호출자에게 있음 — `characters`/`movie_directors`
  레포지토리는 자체 commit해서 이전 백필은 문제없었던 것). 스크립트에
  `session.commit()` 추가 후 재실행 → `hub_knowledge` 39건 정상 적재.
- mova 대량 영화 수집(TMDB+KOFIC 합산 수만 편, 하루 배치 점진 적재) 파이프라인
  조사 → 구현. 조사 결과 TMDB는 `/discover/movie`(region/장르 필터)가 없어
  popular/top_rated만으로는 한국/해외를 분리 수집할 수 없었고, KOFIC은
  박스오피스 랭킹 API만 있고 영화 목록 API(`searchMovieList.json`)가 미구현
  상태였으며, `ImportInteractor`엔 배치 재시작용 커서/체크포인트가 전혀
  없었음(단 `upsert_movie`는 slug 기준 idempotent라 재시작 안전성 자체는
  이미 확보돼 있었음). 조사 중 기존 `scripts/backfill_hub_movies_rag.py`(정적
  JSONL 기반)가 이번에 만들 파이프라인과 목적이 겹친다는 점도 확인(정리는
  이번 범위 밖, 백로그로 남김).
- 설계 확정 뒤 3가지 신규 구현: ① `TmdbAdapter.fetch_discover`(raw)+
  `TmdbCatalogAdapter.fetch_discover`(TmdbMovieSnapshotDto 매핑) — Port
  (`TmdbCatalogPort`)는 다른 구현체·페이크에 영향 안 주려고 의도적으로
  안 건드림(구체 클래스에만 추가). ② `KoficAdapter.fetch_movie_list` —
  `searchMovieList.json` 래퍼(page/itemPerPage/repNationCd). ③
  `scripts/bulk_import_movies.py` — `--source tmdb_popular|tmdb_discover|kofic`,
  `--country KR|US|ALL`, `--pages N`, `--start-page N`(재시작용). 영화당
  upsert_movie → credits 백필(`CreditsBackfillInteractor._backfill_one`
  재사용, TMDB만) → hub_knowledge 인제스트 순서로 처리하고 각 단계 실패는
  해당 영화만 스킵. KOFIC 소스는 tmdb_person_id가 없어 credits 백필 대상
  밖(movies+hub_knowledge까지만).
- 구현 중간에 사용자가 별도 조사(EC2 backend가 KOFIC 스케줄러 완료 후
  자동 종료되는 버그)를 먼저 요청해 잠시 전환 — `kofic_import_scheduler.py`·
  `main.py` 등록부·`apps/mova`+`core` 전체에서 `sys.exit`/`os._exit`/
  `loop.stop()` 등 강제 종료 호출 0건 확인(코드 레벨 원인 못 찾음, EC2
  OOM/systemd 재시작 등 배포 환경 쪽 가설만 제시). 조사 후 대량 수집
  구현으로 복귀.
- mova 채팅이 EC2(GPU 없음)에서 503 나는 문제 조사·수정. `market_chat_provider.
  get_recommendation_port()`가 환경 분기 없이 무조건 `LoraRecommendationAdapter`
  를 반환해 EC2엔 없는 lora_server를 호출하던 게 원인. `GeminiRecommendationAdapter`
  와 `LoraRecommendationAdapter`의 인터페이스(생성자 무인자, `extract_intent`/
  `generate_recommendation` 시그니처)가 동일함을 먼저 확인한 뒤 `RECOMMENDATION_
  BACKEND` env 분기 추가.

### 수정/구현
- `suvisdev/scripts/ingest_hub_knowledge.py` 신규 — `movies` 전체를
  `characters`(출연진 상위 5)·`movie_directors`와 조인해
  `HubKnowledgeUpsertCommand` 구성, `HubRagInteractor.ingest_movie()` 직접
  호출. sys.path 부트스트랩은 `backfill_credits_cli.py`와 동일 패턴. 루프
  끝에 `session.commit()` 명시.
- `import_provider.py`는 수정 시도 후 원상 복구(버그 아님으로 판명, git diff
  없음).
- 호스트 systemd: `/etc/systemd/system/ollama.service.d/override.conf` 신설
  (`OLLAMA_HOST=0.0.0.0`) — 저장소 밖 시스템 설정, git 미추적. 이 호스트에만
  적용(EC2는 Ollama 미사용이라 무관).
- `apps/mova/adapter/outbound/http/tmdb_adapter.py`: `fetch_discover` 추가
  (page/with_origin_country/with_genres/sort_by, `/discover/movie`).
- `apps/mova/adapter/outbound/http/tmdb_catalog_adapter.py`: `fetch_discover`
  추가(raw dict → `TmdbMovieSnapshotDto` 매핑, fetch_popular과 동일 패턴).
- `apps/mova/adapter/outbound/http/kofic_adapter.py`: `fetch_movie_list` 추가
  (`searchMovieList.json`, repNationCd K/F).
- `suvisdev/scripts/bulk_import_movies.py` 신규 — 대량 수집 배치 CLI.
- `apps/mova/tests/test_bulk_import_movies.py` 신규 — `fetch_discover` mock
  테스트 2건 + `bulk_import_movies` argparse 테스트 4건. `pytest -m "not gpu"`
  apps/mova/tests 73개 전부 통과(회귀 없음).
- `apps/mova/dependencies/market_chat_provider.py`: `get_recommendation_port()`에
  `RECOMMENDATION_BACKEND`(기본값 `"lora"`) 분기 추가 — `"gemini"`면
  `GeminiRecommendationAdapter()`, 그 외엔 기존 `LoraRecommendationAdapter()`.
  포트 인터페이스·다른 코드는 미변경.

### 오류·막힌 점
- `DuplicateTable(titanic_passengers)`: DB가 alembic 미관리 상태였던 게
  원인 → 스키마 재구축으로 해결.
- 재구축 후에도 마이그레이션 4개 누락: backend 이미지가 오래돼서(빌드
  방식, 라이브 마운트 아님) → `--build`로 재빌드해 해결.
- hub_knowledge 0건(1차): 사용자 초안 스크립트의 import 경로/존재하지 않는
  함수/DTO 타입 3중 불일치 → 시그니처 확인 후 새 스크립트 작성으로 해결.
- hub_knowledge 0건(2차, 새 스크립트로도): Ollama가 `127.0.0.1` 바인딩이라
  컨테이너에서 연결 불가 → `OLLAMA_HOST=0.0.0.0` systemd override로 해결.
- hub_knowledge 0건(3차, 바인딩 고친 후에도): 세션 `commit()` 누락
  (`HubKnowledgeRepository.upsert()`는 `flush()`만 함) → 스크립트에 commit
  추가로 해결.

### 데이터
- 로컬 Docker DB(`suvisdev/suvisdev/.env` 기준) 기준: `actors` 389 /
  `characters` 371 / `movie_directors` 40 / `movies` 39 / `hub_knowledge` 39.
- 대량 수집 배치는 이 세션에서 코드만 완성 — 실제 `bulk_import_movies.py`
  실행(수만 편 적재)은 아직 안 함(백로그).

### 산출물
- 신규 파일: `suvisdev/scripts/ingest_hub_knowledge.py` (커밋 대상).
- 로컬 Docker DB가 alembic head(`20260731_0001`)까지 완전 재구축 + credits/
  hub_knowledge 데이터 적재 완료.
- 신규 파일: `suvisdev/scripts/bulk_import_movies.py`,
  `apps/mova/tests/test_bulk_import_movies.py` (커밋 대상). 수정:
  `tmdb_adapter.py`/`tmdb_catalog_adapter.py`/`kofic_adapter.py`.
- 수정: `apps/mova/dependencies/market_chat_provider.py` (커밋 대상,
  `fix(mova): add RECOMMENDATION_BACKEND env branch (gemini for EC2, lora
  default)`). **EC2 `.env`에 `RECOMMENDATION_BACKEND=gemini` 추가 필요**
  (`GEMINI_API_KEY`는 이미 설정돼 있음, 이름 일치 확인함).

---

---

## 2026-07-30

### 작업 내용
- `apps/execsuite/_docs/langgraph-strategy.md`(빈 파일)에 사용자가 제시한
  "LangChain+pgVector → LangGraph+Neo4j" 4단계 확장 전략(Neo4j 도입 → Hybrid
  Retrieval → LangGraph 전환 → 에이전틱 피드백 루프)을 harness 문서 형식으로
  작성. 코드 구현은 하지 않음.
- execsuite 전역에 남아 있던 `rangchain`/`ranggraph` 오타를 `langchain`/
  `langgraph`로 정정(사용자 요청).
- 루트 `docker-compose.yaml`에 GraphRAG용 Neo4j 서비스 추가(사용자 요청, 상세
  스펙 지정: heap/pagecache 캡, 127.0.0.1 전용 바인딩, `.env` 비밀번호 참조,
  named volume, 기존 pgvector/PostgreSQL·다른 서비스·`requirements.txt` 불변).

### 수정/구현
- 코드 파일 9개 + 빈 파일 1개(`ranggraph_interactor.py`)를 `git mv`로 리네임하고
  내부 식별자(`Rangchain*` 클래스명, `rangchain_*` 함수명)를 `Langchain*`/
  `langchain_*`로 일괄 치환: `langchain_chat_schema.py`,
  `langchain_chat_router.py`, `langchain_chat_engine_repository.py`,
  `langchain_chat_dto.py`, `langchain_chat_use_case.py`,
  `langchain_chat_engine_port.py`, `langchain_chat_errors.py`,
  `langchain_interactor.py`, `langgraph_interactor.py`,
  `langchain_chat_provider.py`. `adapter/inbound/api/__init__.py`의 import·
  라우터 등록도 갱신.
- 위 리네임을 반영해 `langgraph-harness.md`·`neo4j-strategy.md`·
  `langchain-elastic-strategy.md`·`langchain-ncl-strategy.md`·
  `langchain-monigstar-strategy.md`가 언급하던 옛 파일명(`rangchain_*.py`,
  `ranggraph_interactor.py`, `ranggraph-harness.md`)도 함께 정정. 제안
  파일명 `rangchain_reasoning_graph.py`는 LangGraph StateGraph 구현체라는
  맥락에 맞춰 `langgraph_reasoning_graph.py`로 수정.
- 리네임된 모듈들의 stale `__pycache__/*.pyc`(옛 모듈 경로) 삭제.
- `docker-compose.yaml`에 `neo4j` 서비스 신설: `image: neo4j:5.26-community`,
  `NEO4J_server_memory_heap_{initial,max}__size=1G`/`NEO4J_server_memory_pagecache_size=512m`로
  캡, `ports`는 `127.0.0.1:7474:7474`/`127.0.0.1:7687:7687`만(0.0.0.0 미노출),
  `NEO4J_AUTH: neo4j/${NEO4J_PASSWORD}`, `neo4j_data` named volume,
  `restart: unless-stopped`. 다른 서비스 블록은 미변경.
- `suvisdev/.env`의 `NEO4J_PASSWORD`가 이미 있었으나 값이 약한 기본값 패턴
  (`suvisdev123`)이었음 — 아직 코드 어디서도 참조하지 않아 안전하게 강한
  임의값(hex 48자)으로 교체.

### 오류·막힌 점
- 코드 리네임 관련: 없음. `ast.parse`로 리네임된 10개 파일 구문 검증, 저장소
  전체 `rangchain|ranggraph` grep으로 잔여 참조 없음 확인.
- `docker-compose.yaml` 편집 중 파일 끝에 `1` 한 글자가 단독으로 붙어 있어
  YAML이 깨져 있던 것 발견(이번 세션 이전부터 존재하던 상태, 원인 불명) —
  제거.
- `suvisdev/.env` 76번째 줄에 `TUNNEL_TOKEN suvisdev/.env | cat`이라는 실행되다
  만 셸 명령어 조각이 값 대신 들어가 있어 `.env` 파싱 자체가 실패하던 것 발견
  (역시 이전부터 존재, 바로 다음 줄에 정상 `TUNNEL_TOKEN=...` 있음) — 그
  줄만 제거.
- 이 WSL 세션에서 Docker Desktop 데몬(`npipe:////./pipe/dockerDesktopLinuxEngine`)에
  연결이 안 돼 `docker compose up -d neo4j`/`logs`/`docker ps` 실행 검증은
  못 함. `docker compose config`로 문법·서비스 등록만 확인. 사용자가 Docker가
  붙는 환경에서 직접 기동·검증하기로 함.

### 산출물
- `apps/execsuite/_docs/langgraph-strategy.md` 신규 작성.
- 코드 리네임 10건 + 관련 문서 5건 수정 — 커밋 `bff6d48` → `main` PR #16
  머지(`93ce0c3`).
- `docker-compose.yaml` neo4j 서비스 추가, `suvisdev/.env`(gitignore 대상,
  미추적) `NEO4J_PASSWORD` 교체 + 손상 라인 제거.

### 작업 내용 (이어서 — nginx/certbot 커밋)
- EC2 호스트에서 코드만 고치고 커밋 안 된 상태(`docker-compose.yaml` 수정 +
  `nginx/` 미추적)를 정리해 커밋으로 남김(사용자 요청).

### 수정/구현
- `docker-compose.yaml`(기존 EC2 로컬 수정, 내용은 불변): `nginx`/`certbot`
  서비스 추가, `backend`의 `deploy.resources`(GPU 예약) 블록 주석 처리(EC2엔
  GPU 없음), `cloudflared` command에 `--protocol http2` 추가. neo4j는 이전
  커밋(a112cb5)에서 이미 반영되어 있던 것 유지.
- `nginx/conf.d/app.conf` 신규 추적 시작 — `docker-compose.yaml`의
  `./nginx/conf.d:/etc/nginx/conf.d` 마운트가 실제로 참조하는 리버스 프록시
  설정(`api.suvisdev.cloud` → `backend:8000`).

### 오류·막힌 점
- 루트에 `docker-compose.yaml.ec2-backup`(HEAD보다 오래된 중간 스냅샷)과
  `e.yaml docker-compose.yaml.ec2-backup`(내용이 `git diff` 출력 텍스트인
  실수 파일)가 있어 사용자에게 처리 방법 확인 후 둘 다 삭제(git 미추적
  상태였으므로 히스토리엔 영향 없음).
- 루트의 `nginx.conf`(docker-compose가 참조하지 않는 초안, `proxy_pass`
  대상이 실제 서비스명과 다름)는 사용자 지시로 손대지 않고 미추적 상태 유지.
- 원래 지침(`suvisdev` 작업 → `main` 병합)과 달리 이번엔 EC2가 이미 `main`
  브랜치였고, 사용자가 이번 건은 예외적으로 `main`에 직접 커밋하기로 확인.

### 산출물
- `docker-compose.yaml`, `nginx/conf.d/app.conf` 커밋 `41d56a6`(`main`
  직접 커밋).

### 작업 내용 (이어서 — alembic 마이그레이션 적용 + backend 재배포, 로그인 500 복구)
- `git pull`로 마이그레이션 2개(`20260729_0001_add_vision_upload_soft_flags`,
  `20260729_0002_create_hub_knowledge`)가 들어왔는데 backend 컨테이너는 옛
  이미지로 떠 있어 `user_identities`/`hub_knowledge` 관련 로그인 500 발생 →
  복구(사용자 요청, 순서 지정: DB 백업 → 마이그레이션 → backend 재배포 →
  로그인 검증).

### 수정/구현
- (코드 변경 없음 — 순수 배포/운영 작업)
- DB 백업: `docker compose exec db pg_dump` → `/tmp/suvisdev_backup_20260730_0232.sql`
  (94KB, 0바이트 아님 확인).
- `docker image prune -f`(dangling만, 0B 회수 — 태그 이미지와 레이어 공유) +
  `docker builder prune -f`(빌드 캐시 9GB 회수, 둘 다 사용자 승인) →
  `/` 여유공간 5.0G→14G.
- `docker compose up -d --build backend`로 재빌드(새 마이그레이션 파일
  포함) 후 `alembic upgrade 20260729_0001`(vision_uploads 3컬럼:
  `poster_confidence`/`sharpness_score`/`is_poster_warning`) 적용,
  `alembic stamp 20260729_0002`로 버전만 기록(아래 오류 참고).

### 오류·막힌 점
- **컨테이너 이미지 stale**: `docker compose exec backend alembic heads`가
  재빌드 전엔 옛 head(`20260727_0001`)만 인식 — `docker-compose.yaml`이
  `suvisdev/` 전체를 bind mount하지 않아(코드는 build-time COPY) 새
  마이그레이션 파일이 이미지 밖에 있었음. 지시된 순서(마이그레이션 먼저 →
  재빌드 나중)로는 4번이 no-op이 됐을 것 — 사용자 확인 후 순서를
  재빌드 우선으로 변경.
- **호스트에 alembic 실행 환경 없음**: `pip` 모듈조차 시스템 python3에
  없고 프로젝트 venv도 전무 — 호스트 직접 실행(1안) 대신 컨테이너 재빌드
  경유(2안)로 전환.
- **디스크 공간 부족**: 1차 `docker compose up -d --build backend`가
  `pip install` 중 `OSError: [Errno 28] No space left on device`로 실패
  (`/` 84% 사용, 5.0G 남음, dangling 이미지 18.2GB reclaimable). `docker
  image prune -f`는 태그 이미지와 레이어를 공유해 0B 회수 — 실제로는
  `docker builder prune -f`(빌드 캐시 9GB)가 필요했음(둘 다 사용자 승인
  받고 실행).
- **hub_knowledge DuplicateTable**: `alembic upgrade head`가
  `20260729_0002`(hub_knowledge 생성)에서 `psycopg.errors.DuplicateTable`로
  실패. 트랜잭션 전체가 롤백돼 DB 손상은 없었음(`alembic_version`
  `20260727_0001` 그대로, vision_uploads 컬럼도 안 들어감). 원인은 마이그레이션
  파일 자체 docstring에 있었음 — `HubKnowledgeOrm`이 2026-07-14(cc2c334)에
  추가된 뒤 `ensure_titanic_tables()`의 `create_all()`로만 생성돼 왔고, 이
  DB엔 이미 그 경로로 테이블이 존재. 컬럼·인덱스·유니크제약까지 마이그레이션
  정의와 완전히 일치함을 확인한 뒤, `20260729_0001`만 `upgrade`로 적용하고
  `20260729_0002`는 `stamp`로 버전만 기록(SQL 미실행)하는 우회로 해결(사용자
  승인).
- **백로그**: `create_all()`(`ensure_titanic_tables`)과 alembic이 테이블
  생성을 이중 관리하고 있어 새 테이블이 추가될 때마다 이번과 같은 stamp
  충돌이 반복될 수 있다. 근본 해결은 `create_all()` 경로를 제거하고 alembic을
  테이블 생성의 단일 소스로 삼는 것 — 오늘은 `20260729_0002` stamp로
  우회했을 뿐 근본 원인은 그대로 남아 있음.

### 산출물
- 커밋 없음(순수 배포). DB `alembic_version`: `20260727_0001` →
  `20260729_0002`. backend 이미지 재빌드·재기동. 백업 파일:
  `/tmp/suvisdev_backup_20260730_0232.sql`.

### 작업 내용 (이어서 — 어드민 화면 미노출 수정 + 닉네임 표시/변경 기능)
- 사용자가 `ssuvisdev@gmail.com`으로 로그인해도 어드민 화면이 안 보인다고
  보고 → 원인 조사 후 수정.
- 메인페이지 로그인 표시가 이메일(정확히는 OAuth로 자동 생성된
  `{이메일 로컬파트}_{provider}` 형태의 `username`)로 보여서, OAuth 로그인도
  닉네임을 설정할 수 있고 헤더에 닉네임이 뜨도록 개선(사용자 요청).

### 수정/구현
- **어드민 미노출 원인**: `_resolve_role()`(RBAC)이 `ADMIN_EMAILS` env를
  기준으로 role을 산출하는데, `suvisdev/.env`에 이 항목 자체가 누락돼 있어
  누가 로그인해도 role이 항상 `user`였음. `.env`에
  `ADMIN_EMAILS=ssuvisdev@gmail.com` 추가 후 `docker compose up -d
  --force-recreate backend`로 재기동(이미지 재빌드 불필요, env만 반영).
- **닉네임 표시/변경**: 로그인 응답 체인
  (`LoginResponseDto → SessionPayloadDto → JWT 세션 핸드오프 → 프론트 응답`)
  전체에 `nickname` 필드를 추가해 로그인 시 프론트 세션(localStorage)에
  닉네임이 실리도록 함. 변경 파일: `auth_command_dto.py`,
  `login_pg_repository.py`, `oauth_identity_pg_repository.py`,
  `oauth_dto.py`, `session_store_port.py`,
  `redis_session_store_adapter.py`(handoff 문자열에 nickname 필드 추가),
  `oauth_login_interactor.py`, `oauth_router.py`, `login_router.py`.
  - 신규 `PATCH /viewer/profile/{user_id}`(닉네임 변경) — 본인 확인 가드
    `shared/security/require_user.py`(신규, `require_admin.py`와 동일한
    HS256 검증이되 role 체크 없음) + 요청자 user_id와 경로 user_id 일치
    검증(`.claude/rules/security/auth.md` §5 IDOR 규칙 준수). 포트/유스케이스/
    리포지토리(`profile_repository.py`, `profile_use_case.py`,
    `profile_interactor.py`, `profile_pg_repository.py`,
    `user_orm.py::update_user_nickname`) 계층 전부 관통.
  - 프론트: 헤더(`auth-login-button.tsx`)가 `username` 대신 `nickname`
    표시(`?? username` 폴백). 마이페이지에 닉네임 인라인 편집 UI 추가
    (`profile-api.ts::updateNickname`, `app/api/viewer/profile/route.ts`에
    `PATCH` 프록시 추가, 저장 성공 시 로컬 세션도 즉시 갱신해 재로그인 없이
    헤더 반영). `SuvisSession`/`OAuthSessionResult` 타입에 `nickname` 추가.

### 오류·막힌 점
- 없음. `apps/viewer`에 기존 테스트가 없어(pytest testpaths 미포함) 자동
  회귀 테스트는 못 돌렸고, 대신 backend 컨테이너 안에서 실제 계정
  (`user_id=1`, `ssuvisdev@gmail.com`, 기존 닉네임 "진수택")으로 수동
  검증: `RedisSessionStoreAdapter.issue_session→redeem_handoff_code`
  체인에 nickname/role 정상 전달, `PATCH /viewer/profile/1`을
  토큰 없이(401)·남의 id로(403)·본인 id로 동일 닉네임값(200, 멱등) 호출해
  가드·소유권 검증 확인, `GET`으로 값 보존 재확인(실데이터 훼손 없음),
  `POST /viewer/login/login`(admin 시드 계정) 응답에도 nickname 포함 확인.
  프론트는 이 EC2에 `pnpm`/`node_modules`가 없어 `pnpm type-check` 실행
  불가 — 타입은 수동 검토만 함.

### 산출물
- 코드 변경 파일: 백엔드 16개 + 신규 1개(`shared/security/require_user.py`),
  프론트 7개. `suvisdev/.env`에 `ADMIN_EMAILS` 추가(gitignore 대상, 커밋
  안 됨). backend 재빌드·재기동 완료.

### 작업 내용 (이어서 — Neo4j GraphRAG 스키마(제약+벡터 인덱스) 생성)
- 2026-07-30 앞부분에서 provisioning만 하고 실기동 검증이 미완이던 neo4j
  컨테이너에, pg `movies` 스키마 기준 도메인 제약·인덱스를 실제로 생성
  (사용자 요청, 데이터는 아직 안 넣음 — TMDB/KOFIC import가 나중에 채울 예정).

### 수정/구현
- `docker compose exec neo4j cypher-shell`로 실행: 유니크 제약 4개
  (`movie_slug`→Movie.slug, `genre_name`→Genre.name, `person_slug`→Person.slug,
  `collection_id`→Collection.ext_id, 각각 자동 RANGE 인덱스 동반), 검색용
  `movie_title`(Movie.title, RANGE), 벡터 인덱스 `movie_embedding`
  (Movie.embedding, 768차원, cosine — pg embedding 컬럼과 동일 스펙).

### 오류·막힌 점
- `suvisdev/.env` 소스 시 29번째 줄에 예전(76번째 줄, 2026-07-29 수정분)과
  같은 종류의 손상(단독 `1` 문자, `GEMINI_API_KEY` 바로 다음 줄)이 있어
  `source` 경고가 났음 — `NEO4J_PASSWORD`는 정상 로드돼 이번 작업엔 지장
  없었고, 이번 작업 범위 밖이라 손대지 않음(백로그).

### 산출물
- `SHOW CONSTRAINTS`/`SHOW INDEXES`로 4개 제약 + 6개 인덱스(벡터 포함)
  전부 `state=ONLINE` 확인, `MATCH (n) RETURN count(n)` = 0 확인(데이터
  없음, 그릇만 존재).

### 작업 내용 (이어서 — ADMIN_EMAILS 추가 + mova TMDB credits 백필 조사·설계·구현)
- 로컬 `suvisdev/.env`에 `ADMIN_EMAILS` 항목 자체가 없어(어드민 role 판정이
  전부 "user"로만 나오는 상태) `ADMIN_EMAILS=ssuvisdev@gmail.com` 추가(사용자
  요청). `.env`는 gitignore 대상이라 로컬 전용 — EC2 `.env`는 별도로 채워야
  함을 안내.
- mova의 TMDB/KOFIC import 경로 코드 조사(사용자 요청, 코드 수정 없이 조사만):
  actors/characters 테이블이 스키마·ORM·읽기 API는 있지만 **쓰기 경로가
  0건**이라 pg `actors` 0행인 것을 확인. TMDB credits(cast/crew) 조회도
  `fetch_movie_detail()`(단일 상세)에만 있고 시드가 쓰는 `fetch_popular`
  등에는 없어 cast가 늘 빈 값. `movies.embedding` 컬럼도 스키마 주석은
  Gemini를 가리키지만 실제로는 아무 코드도 안 채움 — 임베딩은 별도로
  `_ingest_to_hub()`가 ontology `hub_knowledge` 테이블에만 씀. 결과를 표로
  보고(구현됨/정의만 되고 안 도는 것/없는 것 3단 구분).
- 위 조사를 바탕으로 "TMDB credits 배선" 2단계 작업 Phase A(조사·설계, 코드
  변경 금지) 진행: actors/characters 스키마 전체, Port·DTO 현재 인터페이스,
  `.importlinter` 레이어 제약, TMDB credits 응답 필드, 설계안 검토, 변경
  파일 목록, TDD 테스트 목록을 보고. 사용자가 세 가지 결정 확정: ① 마이그레이션
  4건 진행(`actors.tmdb_person_id`, `characters.billing_order`,
  `movie_directors` 조인 테이블, `uq_actors_name_role` DROP — 사용자가 이
  네 번째 항목을 직접 지적함, 안 빼면 동명이인 upsert가 기존 제약에 막혀
  실패), ② 감독 관계는 movie_directors 조인 테이블(공동 감독 지원, characters와
  대칭), ③ 실행은 수동 스크립트 전용(어드민 엔드포인트·스케줄러 배선 금지).
- Phase B로 TDD 구현 진행(사용자 승인, "커밋은 하되 push는 확인 후" 조건).

### 수정/구현
- `alembic/versions/20260730_0001_add_tmdb_credits_columns.py` 신규
  (`down_revision=20260729_0002`, 현재 head): `actors.tmdb_person_id`
  INTEGER UNIQUE NULL 추가 + 인덱스, `characters.billing_order` INTEGER
  NULL 추가, `movie_directors(movie_id, actor_id)` 테이블 신설(FK CASCADE,
  UNIQUE), `uq_actors_name_role` DROP(+downgrade에서 복원).
- ORM: `studio_actors_orm.py`(`tmdb_person_id` 컬럼, UNIQUE 제약을
  name+role_type에서 tmdb_person_id로 교체), `studio_characters_orm.py`
  (`billing_order` 컬럼), 신규 `studio_movie_directors_orm.py`
  (`MovaMovieDirector`, characters와 대칭 구조) — `adapter/outbound/orm/__init__.py`에
  등록해 `core.matrix.grid_oracle_database_manager`의 `import
  mova.adapter.outbound.orm`으로 메타데이터에 잡히게 함.
- DTO: `studio_import_dto.py`에 `TmdbCastMemberDto`/`TmdbDirectorDto`/
  `TmdbCreditsDto`/`CreditsBackfillResultDto`(succeeded/failed/skipped +
  실패 slug 목록, `_ingest_to_hub`처럼 조용히 삼키지 않음), `studio_actors_dto.py`에
  `ActorUpsertCommand`, `studio_characters_dto.py`에 `CharacterUpsertCommand`,
  신규 `studio_movie_directors_dto.py`에 `MovieDirectorUpsertCommand`.
- 매퍼: `tmdb_mapper.py`에 `map_credits()` 신규(person id/character/order/
  crew 보존, 기존 `map_cast_names`(hub_rag용, 이름만)는 불변). `tmdb_adapter.py`의
  `poster_url()` 내부 로직을 모듈 함수 `build_image_url()`로 추출해
  profile_path에도 재사용(동작 동일, 순수 리팩터).
- Port 확장: `ActorsRepositoryPort.upsert_actor`, `CharactersRepositoryPort.upsert_character`,
  신규 `MovieDirectorsRepositoryPort.upsert_director`, `MoviesRepositoryPort.list_all_slugs`
  (배치 순회 전용, 기존 필터·페이지네이션용 `list_movies`와 분리),
  `TmdbCatalogPort.fetch_credits`(기존 `fetch_by_id`는 불변 — seed/import
  경로 안 건드림).
- PgRepository 구현: `ActorsPgRepository.upsert_actor`(tmdb_person_id
  기준 select-then-insert/update, 기존 `upsert_movie` 패턴과 동일),
  `CharactersPgRepository.upsert_character`, 신규
  `MovieDirectorsPgRepository`(movie_id+actor_id 기준, 필드가 없어 이미
  있으면 그대로 반환하는 순수 멱등 insert), `MoviesPgRepository.list_all_slugs`,
  `TmdbCatalogAdapter.fetch_credits`(`fetch_movie_detail` 재사용 + `map_credits`).
- 유스케이스: 신규 `credits_backfill_use_case.py`(입력 포트) +
  `credits_backfill_interactor.py` — `list_all_slugs()` 순회, `slug`가
  `tmdb-{id}` 형식이 아니면 skipped 집계 후 계속(이 파싱 전제를 코드 주석에
  명시), 영화 1편의 credits 조회·upsert가 실패해도 예외를 잡아 failed 집계
  후 다음 영화로 진행(전체 중단 안 함).
- DI: 신규 `dependencies/credits_backfill_provider.py` — FastAPI 요청
  컨텍스트 없이 `get_mova_session_factory()`로 직접 세션을 여는
  `seed_catalog_if_sparse`와 동일 패턴(어드민 엔드포인트 없음).
- 실행 진입점: 신규 `scripts/backfill_credits_cli.py` — 기존
  `scripts/harvester_cli.py`와 동일하게 `sys.path` 수동 부트스트랩 후 직접
  실행(`docker compose exec backend python scripts/backfill_credits_cli.py`).
  사용자가 예시로 든 `python -m ...`은 이 저장소에 PYTHONPATH 설정이 없어
  그대로는 안 돼 기존 컨벤션에 맞춰 조정했음을 보고에 명시.
- 테스트: 신규 `apps/mova/tests/test_credits_backfill.py` 14건 —
  `map_credits`(credits 없음/cast만/crew job 필터/공동 감독 2명/cast person
  id 중복 제거/cast_limit/profile_path→URL), `_parse_tmdb_id`(정상/비-TMDB
  slug/파싱 실패), `CreditsBackfillInteractor`(AsyncMock 포트 — 비-TMDB
  slug skip, cast+감독 upsert 오케스트레이션, 한 편 실패해도 나머지 진행,
  전부 실패 시 집계).

### 오류·막힌 점
- repository upsert의 실제 멱등성·동명이인 분리(같은 tmdb_person_id 재upsert
  시 행 1개 유지, 다른 tmdb_person_id+같은 이름은 별도 행)는 Postgres 없이는
  검증 불가 — 로컬 Docker 데몬 미연결이라 마이그레이션 적용·backfill 실행·
  이 검증은 EC2에서 사용자가 직접 진행하기로 함(사전 합의).
- `apps/mova/tests/` 전체 47개 + 신규 14개 = 61개 전부 통과, `import-linter`
  결과 "Spokes must not import each other directly"·"Mova domain must not
  import app or adapter" 둘 다 KEPT(이번 변경으로 깨진 계약 없음). 남은
  broken contract 1건(Hub-independence, ontology→core.matrix→spoke 전이
  경로)은 이번 세션 파일과 무관한 기존 이슈.

### 산출물
- 마이그레이션 1건 + ORM 3개 파일 + DTO 4개 파일 + Port 5개(4개 확장,
  1개 신규) + PgRepository 4개 파일 + 유스케이스 2개 파일(신규) + DI
  프로바이더 1개(신규) + CLI 스크립트 1개(신규) + 테스트 1개 파일(14건) —
  총 16개 수정 + 10개 신규, 로컬 커밋만 하고 push는 보류(사용자 확인 후).
  마이그레이션 실제 적용(`alembic upgrade head`)과 backfill 실행은 EC2에서
  사용자가 별도 진행.

---

---

## 2026-07-29
### 작업 내용

- `origin/main`의 lora-server 베이스 모델 폴백 커밋(4703232)을 `suvisdev`
  브랜치로 cherry-pick.
- `_docs/SUVIS_ADMIN_MULTIAGENT_PROGRESS.md` 백로그 중 "06 Sentinel 소프트
  플래그 저장 지속화 + 어드민 오버라이드 엔드포인트" 착수(사용자 선택).
  사전 조사 결과 저장 계층이 S3(자격증명 미연결로 사실상 미동작)/DB
  (`VisionRepository`, 실제 구현이나 DI 미배선) 둘로 쪼개져 있던 것을 확인,
  DB로 일원화하기로 결정(S3는 `.env`에 AWS 키가 전혀 없어 당장 못 씀).
- 같은 백로그의 "CLIP 모델 다운로드 hang" 착수 — 재현·원인 규명 후 최소 수정.
- `.claude/rules/` 경로별 코딩 규칙 4종 신규 작성 + 루트 `CLAUDE.md` 보강
  (하네스 설정·명령어·환경변수·브랜치·테스트 섹션이 아예 없던 것을 추가).
- `.claude/projects/memory/` 팀 공유용 주제별 메모 신설.
- 메인 페이지 우측 히어로 자리를 정지 이미지에서 영상으로 교체 요청.
- 전역 `Suvisdev AI` 채팅 버블을 LESSON `/langchain/chat`과 같은 백엔드
  설정으로 전환 요청.
- 완전히 빈 DB에서 `alembic upgrade head`가 성공하는지 실제 검증(사용자
  요청) — 이 날 앞선 세션이 "로컬 Postgres 미기동"으로 미뤄뒀던 검증을
  도커 임시 컨테이너로 이어서 수행하고, 검증 중 발견된 누락 마이그레이션 보완.
### 수정/구현

- **DB 스키마**: `alembic/versions/20260729_0001_add_vision_upload_soft_flags.py`
  신규 — `vision_uploads`에 `poster_confidence`/`sharpness_score`/
  `is_poster_warning` 컬럼 추가(`down_revision=20260727_0001`, 단일 head 체인
  유지). `VisionUploadOrm`에 동일 컬럼 추가.
- **DTO/포트**: `vision_dto.py`에 `VisionImageCommand`·`VisionUploadResponse`
  플래그 필드 + `upload_id`, 신규 `VisionPosterFlagOverrideDto` 추가.
  `VisionPort`/`VisionUseCase`에 `update_poster_flag`/`override_poster_flag`
  추상 메서드 신설.
- **리포지토리**: `VisionRepository.save_image`가 플래그를 실제 persist,
  신규 `update_poster_flag`(select→갱신→commit, id 없으면 `updated=False`)
  구현. `VisionS3Repository`는 인터페이스 계약만 맞추도록
  `update_poster_flag`에서 `NotImplementedError`(메타데이터 row가 없어 오버라이드
  불가) — 나머지 S3 코드는 손 안 댐.
- **DI 전환**: `vision_provider.py`의 `get_vision_repository`를
  `VisionS3Repository` → `VisionRepository`(DB)로 교체.
- **어드민 엔드포인트**: `PATCH /vision/{upload_id}/poster-flag` 신설
  (`vision_router.py` + 신규 `vision_schema.py`), `require_admin` 가드 적용
  (mova `market_picks_router.py`의 PATCH 패턴을 그대로 따름).
- **테스트**: `test_vision_upload_sentinel_gate.py` — 새 추상 메서드로 깨질
  뻔한 `_FakeVisionRepository`에 `update_poster_flag` 구현 추가, GPU 불필요한
  `override_poster_flag` 위임 테스트 1개 신설.
- **CLIP hang 수정**: `apps/ontology/test/conftest.py` 신규 — `HF_HUB_OFFLINE`·
  `TRANSFORMERS_OFFLINE`을 세션 시작 시 설정해 GPU 테스트가 네트워크를 타지 않고
  로컬 캐시만 쓰게 강제. Sentinel 판별 로직·임계값은 건드리지 않음.
- **`.claude/rules/`**: `typescript.md`(strict·any 금지·type 별칭·enum 금지·
  단언 경계 — `suvis/` 실측: type 167 : interface 4, any 0, enum 0, React.FC 0),
  `api-standards.md`(제네릭 fetch 래퍼·Bearer 3계층·`safeApiErrorMessage`·
  라우트 핸들러 상태코드), `testing.md`(마커·conftest 격리·포트 fake),
  `security/pci.md`(결제 코드가 생길 때 발동하는 게이트로 작성),
  `security/auth.md`(`require_admin` 단일 가드·role은 서버 산출 JWT claim만 신뢰·
  토큰 3계층 전달·무인증 지점은 근거 주석·IDOR·엔드포인트 체크리스트 5항목.
  이 저장소에서 무인증 취약점이 실제로 두 번 나온 영역이라 규칙으로 굳힘).
- **루트 `CLAUDE.md`**: 기존 내용 수정 없이 섹션 추가 — 명령어(3스택별)·테스트·
  환경 변수·브랜치 전략·주의사항·하네스 설정(`.claude/` 구조, 메모리 두 곳의
  차이, 훅 동작).
- **`.claude/projects/-home-a-projects-suvis/memory/`**: `MEMORY.md`(인덱스)·
  `debugging.md`(lint-imports baseline red, CLIP hang, DB 미기동, 기존 실패
  테스트)·`patterns.md`(백엔드 계층·어드민 엔드포인트·마이그레이션·테스트 패턴).
  처음엔 `projects/memory/`로 만들었다가, 하네스 관례인 `<프로젝트 경로>` 인코딩
  (`-home-a-projects-suvis`, 절대경로의 `/`→`-`)을 넣어 `git mv`로 이동(이력 보존).
  단, **홈(`~/.claude/...`)이 아니라 저장소 안이라 자동 로드되지 않는다** — 두
  경로가 `~/` 유무만 달라 혼동 위험이 커서 양쪽 문서에 구분을 명시했다.
- **`memory/auto-memory.md` 신규**: 자동 메모리 동작 방식(`MEMORY.md` 첫 200줄만
  세션 시작 시 로드, 초과분·주제 파일은 필요할 때만, 200줄 제한은 `MEMORY.md`
  전용, `CLAUDE.md`는 길이 무관 전체 로드) + 활성화/비활성화 방법
  (`CLAUDE_CODE_DISABLE_AUTO_MEMORY`, `autoMemoryEnabled`, `/memory` 토글).
  기존 문서와 겹치는 "두 위치 차이"는 링크로만 처리.
- **`.mcp.json` 정리 + 내부 MCP 서버 2종 등록·검증**: 예시로 있던 `postgres`·
  `notion`을 지우고 `github` 유지 + `gmail` 추가. gmail은 공식 서버가 없어
  (`@modelcontextprotocol/server-gmail` 부재를 npm으로 확인) 사용자 선택으로
  `@gongrzhe/server-gmail-autoauth-mcp` 채택. 저장소 내부 FastMCP 서버 중
  `suvis-vision-sentinel`·`suvis-vision-genre`를 상대경로 + `PYTHONPATH=
  suvisdev:suvisdev/apps`로 등록(팀 공유 고려해 절대경로 회피).
  `.claude.json`은 0바이트 로컬 상태 파일이라 등록 위치로 쓰지 않고 `.gitignore`에 추가.
- **`${VAR:-default}` 문법 지원 여부 실측 확정**: `claude mcp list` A/B 대조로
  판정 — `${SUVIS_PYTHON:-python}`일 때는 변수 미설정에도 경고가 없고,
  `${SUVIS_PYTHON}`으로 바꾸면 "Missing environment variables: SUVIS_PYTHON"
  경고가 뜬다(기본값 없는 `${GITHUB_TOKEN}`과 동일 거동). 즉 **`:-` 문법은
  지원된다.** 그럼에도 **기본값을 제거**했는데, 이 머신엔 `python`이 없고
  (`/usr/bin/python3`뿐, 그마저 `mcp` 미설치) 기본값이 있으면 검증을 통과한 뒤
  기동 단계에서 조용히 실패하기 때문이다. 기본값을 빼면 Claude Code가 명확한
  누락 경고를 준다.
- **`/code-review` 실행 결과 검증 후 사고 2건 되돌림** — 서브에이전트 리뷰가
  세션 밖에서 생긴 작업트리 변경(마지막 커밋 이후, 내가 만든 게 아님)을
  잡아냄: (1) `suvis/.env.production`(공개 API URL 한 줄, 비밀 아님) 삭제가
  스테이징돼 있었는데 이 값을 공급하는 다른 경로가 전혀 없어 그대로 배포하면
  프로덕션 로그인·OAuth·관리자·비전 요청이 방문자 로컬호스트로 조용히
  나갈 뻔함 — 사용자 확인 후 스테이징 해제+원복. (2) `.gitignore`에
  `.mcp.json`을 추가했는데 이미 git이 추적 중인 파일이라 효과가 없고
  바로 위 주석과도 모순 — 그 줄과 중복된 `.claude.json` 줄 제거.
  `.mcp.json`의 `github` 서버 삭제는 사용자 확인 후 그대로 유지.
- **`.claude/agents`·`scripts`·`skills/deploy` 검토 — 채우지 않고 삭제 결정**:
  `/code-review` 실행 중 로컬에 새로 생긴 4개 파일이 이 저장소 것이 아니라
  Claude Code 공식 문서 예시 템플릿임을 확인(설명 주석 스타일, 존재하지 않는
  스킬 참조, 빈 본문). 어디에도 연결 안 돼 비활성 상태였음. 처음엔 실제로
  채워 넣는 방향으로 시작했으나(`protect-files.sh`를 이 저장소 `.env*` 현황에
  맞게 재작성 중 `jq` 미설치 버그까지 발견), 사용자가 방향 전환 — "프로덕션
  배포" 스킬과 auto-invoke 가능한 에이전트를 지금 활성화하는 게 오히려 위험
  하다는 판단으로 `skills/deploy/SKILL.md`·`agents/code-reviewer.md`(기존
  `/code-review`와 중복)·`agents/data-analyzer.md`(존재하지 않는 스킬 참조로
  호출 시 깨짐) 3개 삭제. `scripts/protect-files.sh`는 원본 템플릿 상태로
  되돌리고 등록하지 않은 채 보류(추후 별도 작업으로 제대로 엮기로 함).
- **공개 개발로그 `/devlog` 신설**: 내부 작업 일지를 도메인 메인 사이트에
  공개용으로 옮김. **자동 변환하지 않고** WORK_LOG 전체(1252줄·15개 작업)를
  읽어 "공개 가능 / 추상화 / 완전 제외" 3분류한 뒤, 공개 안전 항목만 골라
  12개로 다시 썼다. 각 항목은 "제목 + 설계 의도 한 줄"이며 파일 경로·클래스명·
  수치·인프라 세부는 넣지 않았다. `lib/devlog.ts`(`apps-catalog.ts` 패턴의
  타입 있는 데이터 파일, `highlighted` 필드로 강조 제어) + `app/devlog/page.tsx`
  (서버 컴포넌트) + `components/header.tsx`(Devlog 링크). 메인 페이지
  레이아웃은 건드리지 않았다.
- **루트 `CLAUDE.md`에 커밋 메시지 규칙 추가**: Conventional Commits·제목 50자
  이내·한국어. 실측 대조 결과 최근 14건 중 11건이 50자를 넘지만(중앙값 60자대),
  사용자 결정으로 **소급 없이 앞으로 지킬 목표**로 둔다.
- **메인 페이지 우측 히어로를 정지 이미지 → 영상으로 교체**: 사용자가 준
  mp4(H.264, 1280×720, 8초, ~2MB)를 `suvis/public/hero-holographic-mask.mp4`로
  파일명 정리해 추가(원본 경로에 특수문자 포함, URL 문제 방지). `hero-image-panel.tsx`의
  `next/image` `<Image>`를 `<video autoPlay loop muted playsInline>`로 교체,
  기존 정지 이미지는 `poster`(로딩 중 표시)로 재활용. 실제 dev 서버 + 헤드리스
  브라우저로 데스크톱(1440px)·모바일(390px) 두 폭 모두에서 `paused: false`·
  `currentTime` 증가까지 확인해 재생 중임을 실측 검증(정적 스크린샷만으로는
  autoplay 성공 여부를 알 수 없어서).
- **전역 `Suvisdev AI` 채팅 버블을 LESSON `/langchain/chat`과 같은 백엔드로
  전환**: 기존엔 `/api/chat`(Next 로컬 라우트, Gemini SDK 직접 호출 +
  모델 선택 드롭다운)을 썼는데, `/api/v1/langchain/chat`(semantic_router가
  의도 판단 → LangChain 체인이 답변, 레슨 페이지와 완전히 동일한 백엔드)으로
  교체. 요청 형식도 `{message, model}` → `{messages: [...]}`(대화 이력 전체,
  레슨 페이지와 동일)로 변경. 모델 선택 드롭다운은 제거 — 백엔드 스키마에
  `model` 필드가 있지만 라우터가 실제로 안 씀(`use_case.chat()`에 미전달)을
  코드로 확인, 남겨두면 선택이 무시되는데도 되는 것처럼 보여 오해를 만듦.
  백엔드 직접 `curl` 확인 + 헤드리스 브라우저로 버블 열기→입력→전송→응답
  전 과정 재현, 네트워크 로그로 실제 호출 엔드포인트·페이로드까지 확인.
- **버그 발견·수정(범위 밖, 검증 중 발견)**: 전송 흐름을 실제로 클릭 테스트하다
  `pageerror: Cannot read properties of null (reading 'reset')` 발생 —
  `handleSubmit`이 `await sendMessage(...)` **이후**에 `e.currentTarget.reset()`을
  호출하는데, React `SyntheticEvent.currentTarget`은 동기 디스패치가 끝나면
  null이 되는 구조적 함정. `git diff`로 이 코드가 이번 변경 이전부터 있던
  것임을 확인(이번에 처음 실제 인터랙션 테스트를 돌리며 드러남). `await` 전에
  폼 참조를 변수로 미리 잡아두는 방식으로 수정, 재검증 결과 에러 사라짐.
- **메인 페이지 헤더-콘텐츠 간격 조정**: 헤더 알약(pill)과 카드 모서리가
  거의 맞닿아 답답해 보인다는 사용자 지적으로 `app/page.tsx`의 `pt-0`을
  `pt-3 md:pt-4`(12~16px)로 변경. 뷰포트 높이 계산식(`min-h-[calc(...)]`,
  outer/inner 둘 다)도 늘린 padding만큼 같이 줄여 불필요한 스크롤이 새로
  생기지 않게 맞춤. 짧은 화면(700px)·모바일에서 스크롤이 생기긴 하는데,
  원본 코드로 되돌려 대조한 결과 **이 스크롤은 원래도 있던 것**임을 확인
  (콘텐츠 자체가 이미 뷰포트보다 김) — 이번 변경은 정확히 padding만큼만
  늘렸을 뿐 새로 만든 문제가 아님.
- **다크 모드에서 로그인 카드 입력창이 검게 변하는 버그 수정**: 로그인 모달
  (`auth-dialog.tsx`)은 다크 모드에서도 항상 흰 배경으로 고정되도록 만들어져
  있는데, `Input`·`Tabs` shadcn 베이스 컴포넌트가 `dark:bg-input/30` 등을 갖고
  있어(색상 변수 `--input: oklch(0.22 0.01 260)`, 거의 검정) `.dark` 스코프에서
  `bg-white`보다 CSS 명시도가 높아 이겨버리는 게 원인 — `bg-white`(무조건 적용)와
  `dark:bg-input/30`(다크 전용)은 Tailwind `twMerge`가 서로 다른 modifier로 보고
  충돌 처리를 안 해서 둘 다 남는데, `.dark .dark\:bg-input\/30` compound selector가
  더 구체적이라 이긴다. `app/login/auth-forms.tsx`의 `inputClass`(입력창·셀렉트)·
  `tabTriggerClass`(로그인/회원가입 탭)에 `dark:...!`(Tailwind v4 important 문법)를
  추가해 라이트 스타일을 명시적으로 강제 — `components/ui/input.tsx` 같은 공용
  베이스는 사이트 전역 다크 모드가 정상 동작해야 해서 건드리지 않음. 실제로
  다크 모드를 켜고 모달을 열어 계산된 스타일(`background-color: rgb(255,255,255)`)
  까지 확인해 검증. mova 쪽은 `mova-login-button.tsx` 주석으로 이미 예전에
  자체 다크 테마(`--mova-*` CSS 변수, shadcn Input 미사용)로 교체돼 이 버그의
  영향을 받지 않음을 확인 — 별도 수정 없음.
- **위 버그 수정 배포 확인 중 mova 다크모드 구조 재발견 + 방향 전환**: 배포
  사이트에서 여전히 회색으로 보인다는 사용자 피드백에 git 상태(`main`이
  최신 커밋을 포함하는지, 머지 누락 없는지)를 재확인했으나 이상 없었음 —
  실제 원인은 Vercel 캐시/배포 지연으로 추정된 상태였으나, 사용자가 문제를
  이 시점에서 근본적으로 우회하기로 결정: **"메인 사이트는 다크모드 자체를
  없애고 mova만 유지"**. 조사 중 `mova-theme-setter.tsx`를 확인해 기존에
  가졌던 이해("mova는 독립된 always-dark 테마")가 틀렸음을 확인 — 실제로는
  `MovaThemeSetter`가 `/mova` 진입 시 전역 next-themes 상태를 `setTheme("dark")`로
  강제하고 나갈 때 이전 값으로 복원하는 구조였고, mova 자체 헤더에도 별도
  `ThemeToggle`이 있어 mova 안에서 라이트("Warm Cinema")로 전환 가능함
  (`mova.css`의 `html:not(.dark) .mova-app`). 즉 메인 사이트와 mova가 같은
  전역 토글 상태를 공유하고 있었던 것.
- **다크 모드를 mova 전용으로 한정**: `components/header.tsx`에서
  `<ThemeToggle />` 제거(메인 사이트에서 다크 진입 경로 원천 차단).
  `components/site-chrome.tsx`에 `useEffect`로 `pathname`이 `/mova`가
  아니면 매번 `setTheme("light")`를 강제하는 로직 추가 — 토글 UI를 없애는
  것만으로는 next-themes가 localStorage에 저장해 둔 예전 `dark` 값이 계속
  복원되는 문제(이번 세션 내내 다크로 테스트해 온 사용자가 실제로 이 상태였음)
  까지는 못 막아서 필요했음. `admin`도 같은 조건으로 라이트 고정(별도
  다크 스타일이 없어 원래도 영향 없었지만 범위를 명확히 함).
  **검증**: 헤드리스 브라우저로 (1) `localStorage.theme="dark"`를 미리 심어
  기존 다크 사용자 상태를 재현한 뒤 홈 진입 → `html.dark` 없음·헤더에 토글
  흔적 없음·로그인 입력창 `rgb(255,255,255)` 확인, (2) `/mova` 진입 → `html.dark`
  있음(시네마 테마 그대로) 확인, (3) mova→홈 복귀 → 다시 라이트로 강제되는
  것까지 3단계 전부 스크린샷과 함께 확인.
- **DB 스키마**: `alembic/versions/20260729_0002_create_hub_knowledge.py`
  신규 — `HubKnowledgeOrm`(2026-07-14, cc2c334에서 추가)이 마이그레이션 체인에
  한 번도 CREATE된 적 없이 `ensure_titanic_tables()`의 `create_all()`로만
  존재해 온 것을 확인하고 보완(`down_revision=20260729_0001`, pgvector
  `CREATE EXTENSION IF NOT EXISTS vector` 포함). 이 리비전 이후 alembic
  체인만으로 앱이 실제로 쓰는 모든 테이블(contents/gildle/mova/titanic/
  dispatch/ontology/execsuite/viewer 전 앱)이 생성됨을 확인.
- **`main.py`의 `create_tables()`(→`ensure_titanic_tables()`) 재확인**: 이미
  이전 세션(a42e667)에서 mova/viewer 테이블은 "Alembic이 전담, create_all
  우회 생성 금지"로 정리돼 있었음. 남은 건 `grid_neo_theone_base.Base`
  소유 테이블(titanic/dispatch_adress/vision_uploads/hub_knowledge) —
  주석상 "삭제 후 업로드 복구용" 의도적 fallback이고 `create_all`은
  `checkfirst=True`라 이미 있는 테이블은 건드리지 않아 충돌은 아님. 다만
  `ensure_titanic_tables()`가 `dispatch.receive_orm`(dispatch_inbox)·
  `execsuite.pdf_loader_orm`은 import하지 않아 그 두 테이블은 create_all
  대상이 아님 — 지금은 두 테이블 다 알렘빅 마이그레이션이 있어 문제 없지만,
  "복구용" 의도라면 어떤 테이블까지가 대상인지 import 목록과 주석이
  불일치함. 코드 변경은 하지 않고 다음 정리로 제안만 남김: (1) 복구
  대상을 정말 titanic 전용으로 좁히려면 hub_knowledge/vision_uploads/
  dispatch_adress import를 이 함수에서 빼거나, (2) 지금처럼 유지한다면
  주석을 "NeoTheOneBase 전체 복구용"으로 정정해 목록과 의도를 맞출 것.
### 오류·막힌 점

- **로컬 Postgres 미기동(세션 초반)** — DB 프로세스가 안 떠 있어
  `alembic upgrade head`로 신규 마이그레이션을 실제 DB에 적용해보는 검증은
  당장 못 함(문법·체인 유효성만 `alembic history`로 확인). → 아래 "완전히
  빈 DB 검증 성공"에서 도커 임시 컨테이너로 이어서 검증.
- **리비전 ID 충돌** — `hub_knowledge` 마이그레이션을 처음엔
  `20260729_0001`로 만들었는데, 같은 시점에 `git pull`로 받아온
  `20260729_0001_add_vision_upload_soft_flags.py`와 리비전 ID·
  `down_revision`이 완전히 겹침(두 세션이 같은 날짜로 각자 새 리비전을
  만든 것). `20260729_0002`로 재번호 + `down_revision`을
  `20260729_0001`로 체인해 단일 head 유지.
- **검증 중 실수로 실제 로컬 dev DB에 접속**(중요, 재발 방지용 기록) —
  임시 도커 컨테이너(포트 55432)를 만들어 `DATABASE_URL`만 그 컨테이너로
  export했는데, `alembic/env.py`의 `_database_url()`이
  `MOVA_DATABASE_URL`을 `DATABASE_URL`보다 먼저 확인하고, `suvisdev/.env`가
  이미 `MOVA_DATABASE_URL=localhost:5432`(docker-compose `suvisdev-db-1`,
  실제 로컬 개발 DB)를 정의하고 있어 그쪽으로 연결됨. 그 DB는 실제
  백엔드가 상시 기동 중이라(`suvisdev-backend-1`) `create_all()`로 이미
  `titanic_passengers`/`dispatch_adress`/`vision_uploads`/`hub_knowledge`가
  떠 있는 상태였고, 알렘빅은 한 번도 안 돈 상태(alembic_version 없음) —
  결과적으로 사용자가 신고한 버그의 실물 사례를 우연히 재현(`20260604_0000`이
  이미 있는 `titanic_passengers`를 CREATE하려다 `DuplicateTable`). 각
  마이그레이션은 트랜잭션으로 묶여 있어 실패 시 롤백 확인(`\dt`로 실 DB에
  변경 없음 확인) — 실제 데이터 손상 없음. 원인 규명 후 `DATABASE_URL`·
  `MOVA_DATABASE_URL` 둘 다 임시 컨테이너로 export하도록 고쳐서 재검증.
- **완전히 빈 DB 검증 성공** — 위 실수를 바로잡은 뒤 순수 도커
  `pgvector/pgvector:pg16` 컨테이너(빈 DB, `create_all` 전혀 안 거침)에
  `alembic upgrade head`를 처음부터 끝까지 실행, 에러 없이 34개 테이블
  전부(`hub_knowledge` 포함) 생성 확인. `alembic/env.py`는 무거운
  ML/ORM import(torch·transformers 등, 이 머신엔 미설치) 없이 순수 SQL
  DDL만 검증하려고 임시로 target_metadata를 비웠다가 검증 후 원본으로
  완전히 복원(`git diff` 무변경 확인).
- import-linter가 `vision_repository.py`(hub-independence 위반, ontology→
  core.matrix.grid_oracle_database_manager→titanic/mova/viewer/dispatch)를
  잡아내는데, `git stash` 비교로 이번 변경 이전부터 있던 기존 위반임을
  확인(파일 자체는 이전에도 있었고 DI만 안 됐을 뿐이라 정적 분석엔 그때도
  걸렸음) — 이번 작업이 새로 만든 문제 아님.

- **CLIP hang은 이번 세션에서 재현되지 않았다** — 네트워크가 정상이라
  `from_pretrained()`가 17초에 성공. 대신 캐시에서 결정적 증거를 찾았다:
  `~/.cache/huggingface/hub/models--openai--clip-vit-base-patch32/blobs/*.incomplete`
  (490MB, 07-28 16:09 생성 후 정체). hang 단계는 collection이 아니라 **테스트 실행
  중 `from_pretrained()`의 네트워크 왕복**으로 특정(어댑터가 함수 본문 안에서
  import되고 모델 로드도 `detect()` 시점이라 collection은 영향 없음). 근본 원인은
  코드가 아니라 "캐시가 있어도 매번 HF Hub etag 확인 → 멈추면 무한 대기" 구조.
  `HF_HUB_OFFLINE` 적용 후 캐시 누락 시 hang 대신 4.5초 만에 `OSError`로 즉시
  실패하는 것까지 실측 확인.
- **공개 개발로그에서 인증 관련 항목을 통째로 뺐다** — 초안에서는 취약점 수정
  이력을 "권한 검증 설계 개선"으로 추상화해 넣으려 했으나, 추상화해도 "인증
  관련 작업을 했다"는 신호 자체가 과거 취약점의 존재를 암시하고 공격 힌트가
  된다는 판단으로 사용자와 함께 제외 결정. 미해결 IDOR은 언급조차 하지 않았다.
  최종 노출 스캔에서 데이터 파일 주석에 내부 문서 경로가 하나 남아 있던 것을
  발견해 제거(화면에 렌더링되진 않지만 기준 적용). 재스캔 클린.
- **genre MCP 도구는 500 — 설정이 아니라 학습 산출물 부재** —
  `suvis-vision-sentinel`의 `detect_anomaly`는 백엔드까지 왕복해 정상 응답
  (`is_poster=true`, `poster_confidence=0.699`, `sharpness=2587.96`). 반면
  `suvis-vision-genre`의 `list_supported_classes`는 백엔드 500이고 원인은
  `apps/ontology/runs/genre_classify/classes.json` 부재였다. `runs/`는
  `.gitignore` 대상(`suvisdev/.gitignore:70`)이고 디렉터리 자체가 없다 —
  echo 어댑터 테스트가 실패하는 것과 같은 기존 조건이며 MCP 설정 문제가 아니다.
  등록·연결·`tools/list`는 두 서버 모두 정상.
- **세션 내에서는 connected 상태를 확인할 수 없다** — `.mcp.json`은 세션 시작 시
  로드되고, `claude mcp list`상 두 서버는 `⏸ Pending approval` 상태다. 프로젝트
  스코프 서버는 사용자 승인이 필요하므로 최종 connected 확인은 사용자 몫이다.
  대신 Claude Code와 동일한 방식(stdio JSON-RPC)으로 직접 띄워 `initialize`~
  `tools/call`까지 왕복시켜 검증했다.
- **루트 `CLAUDE.md`가 권장 길이를 넘겼다** — 자동 메모리 문서를 쓰며 확인:
  `CLAUDE.md`는 길이와 무관하게 전체 로드되지만 200줄 이내가 지시 준수에 유리한데,
  이번 세션의 추가분으로 216줄이 됐다. 더 늘릴 내용은 `.claude/rules/`나 `_docs/`로
  빼는 게 낫다는 메모를 `auto-memory.md`에 남겼다(정리 자체는 미착수).
- **붙여넣은 규칙 템플릿이 다른 프로젝트 것이었다** — 루트 `CLAUDE.md`에 추가하라고
  받은 내용이 "Node.js REST API / npm test / Jest+Supertest / `AppError`(`src/errors/`)
  / `src/legacy/` / payments PCI / `.env.local` / develop 브랜치"였는데, 실제로는
  백엔드가 Python·FastAPI, 프론트는 pnpm(테스트 0건), `src/`·`AppError`·`payments`·
  `develop` 전부 부재, env는 `suvisdev/.env` 하나. 대조표로 보고하고 카테고리만
  살려 실측 값으로 채웠다. 미리 만들어져 있던 빈 규칙 파일 `testing.md`·
  `security/pci.md`도 같은 출처 — `testing.md`는 백엔드 pytest 기준으로 다시 쓰고,
  `pci.md`는 결제 코드가 없다는 배너를 달아 "생기면 발동하는 게이트"로 작성.
### 산출물

- 코드: 위 "수정/구현" 파일 전체.
- 문서: 이 항목 + `_docs/SUVIS_ADMIN_MULTIAGENT_PROGRESS.md`(완료분 이동),
  루트 `CLAUDE.md`, `.claude/rules/` 4종, `.claude/projects/memory/` 3종.
- `alembic/versions/20260729_0002_create_hub_knowledge.py` 신규 —
  빈 DB에서 `alembic upgrade head` 성공까지 확인 후 커밋.

---

## 2026-07-28

### 작업 내용
- suvis 프론트 LESSON 사이트에 LangChain 채팅 탭 신설 요청 — 처음엔 UI 틀만
  (SOCCER 섹션 아래 LANGCHAIN 섹션 추가, `/langchain/chat`), 이후 실제 파이프라인
  연결까지 확장 요청.
- silicon_valley 백엔드에 semantic_router(ontology) → LangChain 챗봇 엔진 파이프라인을
  클린 아키텍처(라우터→유스케이스→포트→리포지토리)로 구현.
- pnpm 로컬 개발환경 트러블슈팅(susu에 pnpm 잘못 로컬 설치, suvis `pnpm install`
  sharp 빌드 스크립트 차단) 지원.
- LangChain 활용 사례 문서 2건 추가(NCL, Elastic) + 기존 Morningstar 문서 접점
  섹션을 같은 형식으로 보강.

### 수정/구현
- **프론트(`suvis/`)**: `app/langchain/chat/page.tsx` 신규(soccer 채팅과 동일
  레이아웃, 인디고 테마, 실제 `/api/v1/langchain/chat` fetch). 사이드바에 LANGCHAIN
  섹션(채팅 링크)을 11개 페이지에 동일 추가(이 저장소가 사이드바 nav를 페이지마다
  복사하는 기존 관례를 따름). `pnpm-workspace.yaml`의 `allowBuilds.sharp`를
  자리표시자 텍스트에서 `true`로 수정. `susu/`에 잘못 로컬 설치됐던
  `node_modules`/`package.json`/`package-lock.json`/`pnpm-lock.yaml` 정리(삭제).
- **백엔드(`suvisdev/apps/silicon_valley/`)**: 신규 —
  `app/ports/output/rangchain_chat_engine_port.py`(`RangchainChatEnginePort`),
  `adapter/outbound/repositories/rangchain_chat_engine_repository.py`
  (`ChatPromptTemplate`+`MessagesPlaceholder`+`ChatOllama` LCEL 체인, destination별
  시스템 프롬프트 분기, `OLLAMA_BASE_URL` 반영), `app/dtos/rangchain_chat_dto.py`,
  `app/ports/input/rangchain_chat_use_case.py`, `app/ports/output/rangchain_chat_errors.py`,
  `adapter/inbound/api/schemas/rangchain_chat_schema.py`,
  `adapter/inbound/api/v1/rangchain_chat_router.py`(`POST /api/v1/langchain/chat`),
  `dependencies/rangchain_chat_provider.py`(ontology의 `get_semantic_router_use_case`를
  그대로 DI 재사용 — mova가 ontology를 참조하는 기존 cross-app 관례를 따름).
  `app/use_case/rangchain_interactor.py` — `semantic_router.route()` 호출 후 결과
  (destination/entities/answer)를 LangChain 엔진에 전달하도록 작성. `silicon_valley_router`에
  라우터 등록.
- **문서**: `apps/silicon_valley/_docs/ranchain-ncl-strategy.md`,
  `rangchain-elastic-strategy.md` 신규, `rangchain-monigstar-strategy.md` 접점
  섹션 보강 — 전부 "이 저장소엔 해당 데이터 소스 없음, 문서화만" 결론(실제
  데이터·구현은 보류).

### 오류·막힌 점
- **500 plain-text 파싱 오류**(`"Unexpected token 'I', "Internal S"... is not
  valid JSON"`): 원인은 `SemanticRouterInteractor.route()`(ontology)의
  general(잡담) 분기가 `HubRagError`를 잡지 않고 그대로 던지는데,
  `rangchain_chat_router.py`는 `RangchainChatError`만 캐치해서 미처리 예외가
  FastAPI 기본 500(plain text)으로 나간 것. `rangchain_interactor.py`에서
  `semantic_router.route()` 호출을 `HubRagError` 캐치 → `RangchainChatError`
  변환으로 고침. `GEMINI_API_KEY`는 `.env`에 설정돼 있어 정확한 실패 원인
  (quota/네트워크 등)은 재현 시 에러 메시지로 추가 확인 필요 — 이번 세션에서는
  백엔드 서버가 환경에 안 떠 있어 재기동 후 실제 검증은 못 함(코드 리뷰로만
  원인 특정).
- `[ERR_PNPM_IGNORED_BUILDS] sharp` — `pnpm-workspace.yaml`의 `allowBuilds.sharp`
  값이 `true` 대신 자리표시자 텍스트였던 게 원인.
- `[ERR_PNPM_RECURSIVE_EXEC_FIRST_FAIL] Command "dev" not found` — `susu`
  (Flutter, `package.json` 없음)에서 `pnpm dev`를 실행해 발생. `suvis`(Next.js)가
  맞는 위치.

### 데이터
- 해당 없음.

### 산출물
- 프론트: `suvis/app/langchain/chat/page.tsx`(신규) + 사이드바 11개 파일,
  `suvis/pnpm-workspace.yaml`.
- 백엔드: `apps/silicon_valley/` 내 `rangchain_chat_*`/`rangchain_interactor.py`
  8개 파일 신규, `adapter/inbound/api/__init__.py` 라우터 등록.
- 문서: `ranchain-ncl-strategy.md`, `rangchain-elastic-strategy.md`(신규),
  `rangchain-monigstar-strategy.md`(수정).
- 커밋 해시: 이번 커밋 참고.

---

### [2] PROGRESS 백로그 점검 — 진행 가능한 항목 처리

**배경**: 사용자가 `SUVIS_ADMIN_MULTIAGENT_PROGRESS.md`의 "다음/남은 작업"을
확인 후 지금 바로 진행 가능한 부분을 진행해달라고 요청. 비전 02·05(제품 결정
대기), 06 저장 지속화·S3(AWS 미연결), 시크릿(a)(단독 실행 금지 명시)는 외부
의존/결정 때문에 스킵하고, 실제 진행 가능한 두 항목만 처리.

**수정/구현**:
1. **`apps/mova/tests/test_import_interactor.py` 실패 2건 수정** — 원인은
   `ImportInteractor.__init__`에 `box_office`/`hub_rag` 파라미터가 추가됐는데
   테스트는 예전 3-인자 시그니처로 호출하던 것. 두 테스트 모두 이 두 의존성을
   실제로 쓰지 않는 경로라(`box_office` 미참조, `hub_rag.ingest_movie`는
   예외를 삼키는 try/except 안) `AsyncMock()` 2개만 추가해 해결. 8개 전부
   통과 확인(`/home/a/.venv/bin/python -m pytest apps/mova/tests/...`).
   `test_llm_error_handling.py`는 이미 통과 상태였음(PROGRESS 기록이 stale).
2. **dispatch `watcher/judge/spam/adress` 인증 공백 감사** — watcher·judge는
   `/myself` 스캐폴딩 스텁뿐이라 위험 없음. spam은 프론트·백엔드 어디서도
   호출하는 곳이 없는 미사용 코드라 위험 낮음. **adress는 실제 취약점**:
   `search`/`upload` 둘 다 인증이 전혀 없었는데, 어드민 UI
   (`admin/dispatch/contacts/page.tsx`)뿐 아니라 LESSON 공개 데모
   (`suvis/app/mail/contacts/page.tsx`, 로그인 개념 없음)도 같은 백엔드
   엔드포인트를 호출 — 2026-07-27 인증 공백 대응 당시 "어드민 UI 미사용"으로
   보고 범위에서 뺐던 판단이 틀렸음이 이번에 드러남. 사용자 확인 후(어드민만
   가드, 레슨 데모는 막기로 결정) 2026-07-27과 동일 패턴으로 수정:
   - BE: `adress_router.py`의 `search`/`upload`에
     `Depends(require_admin)` 추가.
   - FE 프록시: `suvis/app/api/dispatch/adress/{search,upload}/route.ts`가
     들어온 `Authorization` 헤더를 `backendFetch`로 전달하도록 수정(search는
     raw `fetch`에서 `backendFetch`로 교체).
   - FE 클라: `admin/dispatch/contacts/page.tsx` 업로드 호출에
     `suvis-session.ts`의 `authHeader()` 첨부.
   - `suvis/app/mail/contacts/page.tsx`(공개 레슨 데모)는 코드 변경 없음 —
     이제 업로드 시 401을 받게 됨(의도된 동작). 이 페이지 자체를 어떻게 할지는
     별도 결정 필요(PROGRESS 백로그에 남김).

**검증**: `python3 -m ast` 문법 검증 통과, `pnpm exec tsc --noEmit` 통과,
`pytest apps/mova/tests apps/dispatch`(jwt 미설치로 `test_whoami_router.py`
제외) 41 passed / 2 failed — 실패 2건은 `test_send_email_interactor.py`
(orchestrator 프롬프트 포맷 불일치, 이번 작업과 무관하게 기존에 깨져 있던
것을 우연히 발견 — 수정 안 함, PROGRESS 백로그에 신규 등록).

**오류·막힌 점**:
- `/home/a/.venv`에 `requirements.txt`엔 있는 `PyJWT[crypto]`가 실제로
  설치돼 있지 않아 `shared.security.require_admin`을 import하는 모든 모듈
  (email/telegram/discord/receive/harvester/adress 라우터,
  `test_whoami_router.py`)이 이 venv에서 import 실패함 — 내 변경으로 생긴
  문제가 아니라 기존 email_router.py로도 재현 확인. venv에
  `pip install -r requirements.txt` 재실행 필요(이번 세션에선 미설치 상태로
  둠, 별도 사용자 확인 필요해 임의 설치 안 함).

### 산출물 (2)
- `apps/mova/tests/test_import_interactor.py`(수정),
  `apps/dispatch/adapter/inbound/api/v1/adress_router.py`(수정),
  `suvis/app/api/dispatch/adress/search/route.ts`,
  `suvis/app/api/dispatch/adress/upload/route.ts`,
  `suvis/app/admin/dispatch/contacts/page.tsx`(수정).
- `SUVIS_ADMIN_MULTIAGENT_PROGRESS.md` 갱신(완료 항목 반영 + 신규 백로그 3건:
  mail/contacts 공개 데모 처리, test_send_email_interactor 실패, PyJWT 미설치).

---

### [3] 프론트 프로덕션 API URL 설정 + LangChain 모델을 Gemini로 교체

**배경**: 강사가 `suvisdev/.cursorrules`에 `NEXT_PUBLIC_BASE_URL=https://api.suvisdev.cloud`를
넣으라고 지시했다는데, 이유를 물어와 확인해보니 지시 자체가 틀렸음. `.cursorrules`는
Cursor 에디터용 AI 코딩 규칙 문서일 뿐 어떤 코드도 환경변수로 읽지 않고,
`NEXT_PUBLIC_BASE_URL`이라는 이름도 이 저장소 어디에도 없음(실제 코드가 읽는
이름은 `NEXT_PUBLIC_API_URL`, `suvis/lib/backend-client.ts` 등 7곳). 게다가
`NEXT_PUBLIC_*`는 프론트(`suvis/`) 관례라 백엔드(`suvisdev/`) 쪽에 있을 이유도
없음. 올바른 위치·이름으로 바로잡아 설정.

이어서 랭체인 모델을 Gemini로 바꿀 수 있는지 요청받아 진행.

**수정/구현**:
1. `suvis/.env.production`(신규) — `NEXT_PUBLIC_API_URL=https://api.suvisdev.cloud`.
   `.gitignore`엔 `.env.local`만 있어 커밋 가능(NEXT_PUBLIC 값은 어차피 브라우저에
   노출되는 값이라 커밋해도 안전).
2. `rangchain_chat_engine_repository.py` — `ChatOllama(exaone3.5:2.4b)` →
   `ChatGoogleGenerativeAI`(langchain-google-genai)로 교체. 모델 ID는 새로 만들지
   않고 `core.matrix.vauly_keymaker_secret_manager.GEMINI_MODEL_MAP["flash15"]`
   (`gemini-3.1-flash-lite`)를 재사용, API 키도 `get_keymaker().gemini_api_key`
   재사용 — ontology `GeminiLlmAdapter` 등 다른 Gemini 사용처와 키·모델 관리
   일원화. LCEL 체인 구조(`ChatPromptTemplate`+`MessagesPlaceholder`+
   `StrOutputParser`)·destination별 프롬프트 분기·에러 래핑은 그대로 유지, LLM
   provider만 교체.
3. `requirements.txt` — `langchain-google-genai==4.3.2` 추가, `langchain-core`
   (1.4.8→1.5.1)·`langsmith`(0.9.3→0.10.10)는 설치 과정에서 자동으로 딸려 올라간
   실제 버전에 맞춰 갱신. `/home/a/.venv`에 실제 설치 완료.

**검증**: `RangchainChatEngineRepository().generate(...)`를 직접 호출해 실제
Gemini 응답("안녕하세요! 저는 SUVIS의 한국어 어시스턴트입니다...") 받는 것까지
확인.

**오류·막힌 점**: `langchain-ollama`도 `/home/a/.venv`에 실제로는 설치돼 있지
않았음(PyJWT와 같은 종류의 기존 venv-requirements.txt 드리프트) — 이번 작업으로
ChatOllama를 걷어내서 문제되진 않았지만, venv 전체가 `requirements.txt`와
계속 어긋나 있다는 신호라 언젠가 `pip install -r requirements.txt` 재실행 필요.

### 산출물 (3)
- `suvis/.env.production`(신규), `suvisdev/apps/silicon_valley/adapter/outbound/repositories/rangchain_chat_engine_repository.py`(수정),
  `suvisdev/requirements.txt`(수정).
- `SUVIS_ADMIN_MULTIAGENT_PROGRESS.md`의 LangChain 파이프라인 항목에 Gemini
  교체 내용 반영.

---

### [4] CLAUDE.md 응답 언어 지침 + PROGRESS 백로그 추가 처리

**배경**: 사용자가 CLAUDE.md에 "한국어로만 답변, 다른 언어 금지" 지침 추가 요청.
이어서 PROGRESS.md를 다시 확인하고 진행 가능한 나머지 항목(테스트 실패, venv
드리프트) 처리 요청.

**수정/구현**:
1. `CLAUDE.md`에 "## 응답 언어" 섹션 추가 — 항상 한국어로만 답변, 다른 언어
   사용 금지.
2. **`test_send_email_interactor.py` 실패 2건 수정** — `SendEmailInteractor.send()`가
   이메일 품질 개선을 위해 `orchestrator.generate()` 호출에 `system=` 키워드
   인자를 추가한 게 실제 기능인데(수신자 정보 포함 프롬프트 + 이메일 작성
   전문가 시스템 프롬프트), 테스트 2건이 예전 시그니처(위치 인자 하나만)를
   가정하고 있어 깨졌던 것. `test_hub_record_called_before_orchestrator`의
   `mock_orc.generate.side_effect` 람다가 `system=` 키워드를 못 받아 TypeError,
   `test_orchestrator_generates_body`는 호출 인자 자체를 잘못 assert. 둘 다
   실제 호출 형태에 맞게 테스트 수정. 14개 전부 통과.
3. **PyJWT/langchain-ollama 미설치 해소** — `pip install -r requirements.txt`
   전체 실행을 시도했으나 두 단계로 실패:
   - 1차: `/tmp`가 WSL2 tmpfs(3.9G)라 torch(843MB) 등 받다가
     `[Errno 28] No space left on device` — `TMPDIR`을 디스크 쪽
     (`/home/a/.cache/pip-tmp`, `/`는 898G 여유)으로 돌려 재시도.
   - 2차: `catboost==1.2.8`이 Python 3.14에서 빌드 실패
     (`AttributeError: 'Distribution' object has no attribute 'dry_run'` —
     distutils가 Python 3.12+에서 빠지면서 구식 setup.py가 깨짐). titanic 앱이
     실제로 쓰는 패키지라 requirements.txt에서 못 뺌 — 전체 동기화는 별도
     결정(catboost 버전 업/Python 버전 조정) 필요해 백로그로 남김.
   - 실제 목적(PyJWT 미설치)은 전체 동기화 대신 `PyJWT[crypto]==2.10.1`,
     `langchain-ollama==1.1.0`만 개별 설치로 해결. `require_admin`을 쓰는
     `email_router`·`rangchain_chat_router` import 확인, `apps/mova/tests`+
     `apps/dispatch` 47개 전부 통과(이전엔 jwt 없어 수집 실패하던
     `test_whoami_router.py`도 포함).

### 산출물 (4)
- `CLAUDE.md`(수정), `suvisdev/apps/dispatch/test/test_send_email_interactor.py`(수정).
- `SUVIS_ADMIN_MULTIAGENT_PROGRESS.md` 갱신 — 완료 항목 반영(테스트 수정,
  PyJWT/langchain-ollama 설치), catboost 빌드 실패를 신규 백로그로 등록.

---

### [5] catboost/Python 3.14 빌드 문제 해소 + 캐시 정리

**배경**: [4]에서 남긴 백로그(`catboost` 빌드 실패로 `pip install -r
requirements.txt` 전체 불가)를 이어서 처리. 이후 사용자가 `suvisdev/`의
`.import_linter_cache`/`.mypy_cache`/`.pytest_cache`/`.ruff_cache`가 필요한지
질문.

**수정/구현**:
1. `catboost==1.2.8`→`1.2.10` 버전 업 — PyPI에 Python 3.14용 사전빌드 wheel
   (`catboost-1.2.10-cp314-cp314-manylinux2014_x86_64.whl`)이 존재함을
   `pip download`로 먼저 확인 후 진행. titanic 앱의 실제 사용(`CatBoostClassifier(
   iterations=200, verbose=False, random_state=42)`)은 단순 API라 호환 문제
   없음.
2. `pip install -r requirements.txt` 재실행 — 이번엔 빌드 에러 없이 끝까지
   성공(torch-2.12.1+cu126 등 전체 설치). `catboost`/`jwt` import 확인.
3. `apps/mova/tests`+`apps/dispatch`+`apps/titanic` 전체 재실행 —
   mova/dispatch는 계속 통과. **`apps/titanic/tests` 4개가 새로 눈에 띔**
   (패키지 설치와 무관, 지금 코드에 없는 이름 import: `JackTrainerMapper`,
   `titanic.adapter.outbound.llm`, `PassengerEntity`,
   `passenger_jack_trainer_vo` 모듈) — 원인 조사·수정 안 함, 백로그 등록.
4. `.import_linter_cache`/`.mypy_cache`(18M)/`.pytest_cache`/`.ruff_cache`
   삭제 — 전부 재생성 가능한 도구 캐시. `.mypy_cache`/`.pytest_cache`/
   `.ruff_cache`는 `.gitignore`에 이미 명시, `.import_linter_cache`는 자체
   `.gitignore`(`*`)로 커밋 제외돼 있어 git 추적에는 영향 없음.

**오류·막힌 점**: `pip install` 1차 시도 시 `/tmp`가 WSL2 tmpfs(3.9G)라
torch(843MB) 받다가 공간 부족 — `TMPDIR`을 디스크 쪽(`/home/a/.cache/pip-tmp`)
으로 돌려 재시도. 이후 catboost 문제로 2차 실패, 버전 업으로 최종 해결.

### 산출물 (5)
- `suvisdev/requirements.txt`(catboost 버전만 수정).
- `SUVIS_ADMIN_MULTIAGENT_PROGRESS.md` 갱신 — catboost 백로그 완료 처리,
  titanic 테스트 4건 신규 백로그 등록.

---

### [6] silicon_valley → execsuite 앱 이름 변경 + labs/ 04·08 독립 실습 데모

**배경**: 사용자가 `apps/silicon_valley`를 `admin`으로 바꿔달라고 요청 —
이미 `suvis/app/admin/*`(어드민 대시보드)·`viewer`(RBAC)가 "admin"이라는
이름을 다른 의미로 쓰고 있어 충돌 우려를 짚고 대안을 물으니 `execsuite`로
확정. 이어서 "04·08은 mova/gildle에 안 쓰더라도 만들어둘 수 있냐"는 질문에,
`00_COMMON_conventions.md` §8의 "기법 먼저·용도 나중" 실패 사례를 짚고
독립 실습 영역으로 분리할 것을 확인받아 진행.

**수정/구현**:
1. **이름 변경**: `git mv apps/silicon_valley apps/execsuite`(102개 파일
   rename). 앱 내부 46개 `.py` 파일 + 외부 3곳(`main.py`, `alembic/env.py`,
   `.importlinter`)의 `silicon_valley`/`silicon-valley` 참조를 전부
   `execsuite`로 치환. `apps/ontology/_docs/star-craft-pipeline.md`의 앱
   목록, `SUVIS_ADMIN_MULTIAGENT_PROGRESS.md`의 완료 항목 라벨도 "구
   silicon_valley" 표기로 갱신(WORK_LOG 과거 기록은 당시 이름 그대로 유지).
   검증: `execsuite_router` 단독 import, `main.py` 전체 import 모두 성공,
   라우트(`/pdf/summarize`, `/langchain/chat` 등) 정상 확인.
2. **`suvisdev/labs/` 신설** — `apps/`의 어떤 앱과도 엮이지 않는 완전 고립
   영역(`main.py` 미등록, `.importlinter` 미포함). README에 명시한 원칙:
   Port(`ports.py`)는 참조 구현일 뿐 실제 편입 시 그 앱 컨벤션에 맞춰
   재배치, DTO는 도메인 중립이라 그대로 재사용 가능. GPU 없는 환경
   (m7i-flex.large)이라 학습 없이 사전학습 모델 추론만.
   - `pose_estimation/`(04·Atlas): YOLOv8n-pose(ultralytics, 3.3M 파라미터).
     `yolov8n-pose.pt`는 최초 실행 시 자동 다운로드(`*.pt`는 `.gitignore`에
     이미 있어 커밋 걱정 없음). 샘플은 ultralytics 기본 내장 `zidane.jpg`
     복사. 실행 검증 완료 — 샘플에서 사람 2명, 각 17개 COCO keypoint 정상
     출력.
   - `video_classification/`(08·Chronos): torchvision.models.video 중 실제
     파라미터 수 비교(s3d 8.3M < mc3_18 11.7M < r3d_18 33.4M)로 가장 가벼운
     `s3d`(Kinetics-400, 400개 레이블) 선택. 가중치는 torch hub가
     `~/.cache/torch/hub/checkpoints/`에 자동 캐시. 이 저장소엔 실제 동영상
     샘플이 없어 `samples/source.jpg`(ultralytics 기본 내장 `bus.jpg`)를
     확대하며 프레임을 늘린 합성 클립을 매 실행 즉석 생성(디스크 미저장)해
     분류 — 진짜 동작이 없으니 결과 자체보다 파이프라인이 CPU에서 학습 없이
     끝까지 도는지 확인용임을 demo 출력·README에 명시.

**검증**: 두 데모(`python -m labs.pose_estimation.demo`,
`python -m labs.video_classification.demo`) 실제 실행해 결과 확인.
`labs/` 전체 `ast.parse` 문법 검증 통과.

**오류·막힌 점**: 없음(이름 변경·labs 구현 모두 실행 검증까지 완료).
다만 이름 변경 후 회귀 확인용으로 돌린 `mova+dispatch+ontology` 전체
테스트는 ontology 쪽 비전 모델 로딩이 무거워 커밋 시점까지 계속 실행 중이었음
— `execsuite_router`/`main.py` 자체는 별도로 직접 import 검증을 마쳐 이름
변경 자체의 정합성은 확인됨.

### 산출물 (6)
- `apps/execsuite/`(구 `apps/silicon_valley/`, rename), `main.py`,
  `alembic/env.py`, `.importlinter`(수정).
- `suvisdev/labs/`(신규): `README.md`, `pose_estimation/`(`dto.py`,
  `ports.py`, `adapters/yolov8_pose_adapter.py`, `demo.py`,
  `samples/sample.jpg`), `video_classification/`(`dto.py`, `ports.py`,
  `adapters/s3d_adapter.py`, `demo.py`, `samples/source.jpg`).
- `apps/ontology/_docs/star-craft-pipeline.md`,
  `SUVIS_ADMIN_MULTIAGENT_PROGRESS.md`(execsuite 라벨 갱신).

---

### [7] labs/ 03(시맨틱 분할) 추가 + mova 부팅 작업 ENABLE_MOVA_STARTUP 플래그

**배경**: [6]에 이어 "03도 04·08처럼 labs에 만들 수 있냐"는 질문에, 03은
04·08과 제외 사유가 다름을 짚었다 — 04·08은 순수 "용도 없음"이지만 03은
"용도(서울 보도 검출)는 있었는데 검증 데이터(OSM sidewalk 태그)가 없어서"
막힌 케이스. 사용자 확인 후 04·08과 동일 패턴으로 labs에 추가.

이어서 별개 요청: 이 프로젝트가 집(GPU/EXAONE)·AWS EC2(GPU 없음, Gemini)
두 환경에 배포되는데, mova의 부팅 자동 작업(TMDB 시드·랭킹/KOFIC 스케줄러 —
전부 Ollama 의존)이 EC2에서 연결 실패 WARNING을 계속 뿜는 문제를 코드
제거·브랜치 분리 없이 환경변수 플래그로 해결.

**수정/구현**:
1. **`suvisdev/labs/semantic_segmentation/`**(03·Loom) — 04·08과 동일 구조
   (`dto.py`/`ports.py`/`adapters/`/`demo.py`/`samples/`). 모델은
   torchvision.models.segmentation 4종 실측 비교(lraspp_mobilenet_v3_large
   3.2M < deeplabv3_mobilenet_v3_large 11.0M < fcn_resnet50 35.3M <
   deeplabv3_resnet50 42.0M) 후 가장 가벼운 `lraspp_mobilenet_v3_large`
   선택. Pascal VOC 21클래스 사전학습(도로/보도 클래스 없음 — 그래서 이
   데모가 막힌 용도인 "서울 보도 검출"과 구조적으로 무관함을 README에 명시).
   전처리가 짧은 변을 520px로 리사이즈해 마스크 크기가 원본과 달라짐을
   실측으로 확인 → DTO의 width/height는 원본이 아니라 실제 마스크 크기로
   정확히 반영. 가중치(~12.5MB)는 torch hub가 `~/.cache/torch/hub/checkpoints/`
   에 자동 캐시(리포에 안 남음, gitignore 불필요 확인). `samples/sample.jpg`
   (ultralytics 기본 내장 `bus.jpg`)로 실행 검증 완료(bus 31.0%, person
   12.2%, 배경 56.8% 정상 검출).
2. **`main.py`에 `ENABLE_MOVA_STARTUP` 플래그 추가** — `lifespan()` 안
   TMDB 카탈로그 시드·chat_trend 랭킹 스케줄러·KOFIC 박스오피스 스케줄러
   3개 try 블록을 `if _ENABLE_MOVA_STARTUP:`로 감싸고 `else:`에 "비활성화됨"
   info 로그 추가. 기본값 `true`(안 넣으면 기존 집 환경 동작 그대로).
   "HubRagInteractor 임베딩 ingest"는 별도 호출이 아니라 TMDB 시드
   (`ImportInteractor._persist_snapshots` → `_ingest_to_hub`) 안에 이미
   포함돼 있어 TMDB 시드 하나만 감싸면 같이 꺼짐 — 별도 지점 불필요.
   `seed_viewer_if_empty()`, Ollama 워밍업, 다른 앱(dispatch/execsuite/
   vision 등)의 부팅 작업은 건드리지 않음.

**부수 발견(건드리지 않음, 백로그 등록)**: `main.py`의 `seed_assistants_if_empty`
import(`mova.adapter.outbound.pg.assistants_pg_repository`)가 실제로
존재하지 않는 모듈 — 실제 파일명은 `platform_assistants_pg_repository.py`고
`seed_assistants_if_empty` 함수 자체가 코드베이스 어디에도 없음. 매 부팅마다
`ModuleNotFoundError`가 나서 기존 try/except로 조용히 삼켜지고 있던 기존 버그.

**검증**: 실제 DB/Ollama 없이 `verify_connection`/`create_tables`/
mova 시드·스케줄러 함수를 전부 mock으로 대체해 `lifespan()`의 분기만
격리 검증.
- `ENABLE_MOVA_STARTUP=false` → "비활성화됨" info 로그만, 3개 함수
  (`seed_catalog_if_sparse`/`run_chat_trend_scheduler`/
  `run_kofic_import_scheduler`) 전부 `called=False` 확인.
- 미설정(기본값) → 3개 함수 전부 `called=True`, 기존 로그(랭킹/KOFIC
  스케줄러 시작) 정상 출력 확인.

**오류·막힌 점**: [6]에서 백그라운드로 남겨둔 `mova+dispatch+ontology`
전체 회귀 테스트가 `openai/clip-vit-base-patch32`(Sentinel 이상탐지가
쓰는 CLIP 모델) Hugging Face Hub 다운로드에서 1시간 넘게 멈춰 있는 걸
발견해 프로세스 종료 — execsuite 이름 변경 자체는 별도 직접 import
검증으로 이미 확인이 끝난 상태라 이 hang은 이번 작업과 무관.

### 산출물 (7)
- `suvisdev/labs/semantic_segmentation/`(신규): `dto.py`, `ports.py`,
  `adapters/lraspp_adapter.py`, `demo.py`, `samples/sample.jpg`.
- `suvisdev/labs/README.md`(03 절 추가, §03 특수 사정 명시).
- `suvisdev/main.py`(`ENABLE_MOVA_STARTUP` 플래그 추가).

---

### [8] PROGRESS 백로그 마저 처리 — titanic 도메인 테스트 재작성 + seed_assistants 죽은 코드 제거

**배경**: [7]에서 남긴 백로그 중 진행 가능한 2건(titanic 테스트 4개 수집
실패, `seed_assistants_if_empty` import 버그) 처리.

**수정/구현**:
1. **titanic 테스트 4개** — 조사해보니 단순 이름 변경 드리프트가 아니라
   도메인이 재설계된 상태였음(관련 VO·엔티티·깨진 테스트 4개가 전부 같은
   커밋 `251ae61`(2026-07-08, "하위 파일 구조 통째로 업로드 성공")에서
   한꺼번에 들어옴 — 시간이 지나며 리팩터링된 게 아니라 애초부터 서로 안
   맞는 버전이 같이 업로드된 것). mova(`platform_users_vo.py` 등)·gildle
   (`route_edge.py` 등) 둘 다 "필드 하나당 VO 하나"가 아니라 "개념당 VO
   하나"로 묶는 방식을 쓰고 있어, 지금 titanic의 `PassengerIdentity`/
   `Survived` 방식이 이 프로젝트의 실제 컨벤션과 일치함을 확인(titanic은
   `.cursorrules`상 "기준선"). 사용자 확인 후:
   - `test_korean_ai_adapter.py` 삭제 — `titanic.adapter.outbound.llm.
     korean_ai_adapter`는 한 번도 만들어진 적 없고, 실제 구현은
     `tests/korean_ai.py`(프로토타입 스크립트)에 있으며 이미 통과 중인
     `test_korean_ai.py`가 커버 중인 중복 고아 테스트였음.
   - 나머지 3개(vo/entity/mapper) 삭제 후, 현재 도메인
     (`PassengerIdentity`/`Survived`/`Title`/`Gender`/`PassengerJackTrainer`/
     `PassengerJackTrainerMapper`) 기준으로 41개 테스트 새로 작성 — frozen
     불변성, 팩토리 검증(from_raw/from_name 성공·실패), DDD 동등성 규칙
     (passenger_id만으로 동등성 판단), DIP 어댑터 스왑(`SimpleNamespace`로
     실제 SQLAlchemy ORM 대신 같은 모양의 가짜를 넣어도 매퍼 결과가 같음을
     검증) 포함 — titanic이 기준선이라 mova/gildle이 참고할 모범 형태로
     작성.
   - **작성 중 실제 버그 발견**: `PassengerJackTrainer.summary()`와
     `PassengerJackTrainerMapper.to_orm_fields()` 둘 다 존재하지 않는
     `entity.identity.age`를 참조해 `AttributeError`(`PassengerIdentity`는
     title+gender만 갖고 age는 의도적으로 안 가짐 — docstring에 명시).
     `identity.age` 참조가 이 두 곳뿐임을 grep으로 확인 후 두 메서드 모두
     age 참조 제거로 수정.
   - 검증: `apps/titanic/tests` 44개 전부 통과(1개 ollama 마커 skip).
2. **`seed_assistants_if_empty` 죽은 코드 제거** — `AssistantsPgRepository`
   (실제 파일 `platform_assistants_pg_repository.py`)엔 `list_active`/
   `get_by_slug`만 있고 count/insert 메서드 자체가 없으며, 기본 시드
   데이터도 어디에도 없음 — 즉 이 시드 기능은 리네임된 게 아니라 애초에
   구현된 적이 없는 죽은 코드로 확인됨. 사용자 확인 후 `main.py`의 해당
   try/except 블록 통째로 제거. `ENABLE_MOVA_STARTUP=false`/미설정 두
   시나리오 mock 하네스로 재검증 — `assistants` WARNING이 완전히 사라지고
   플래그 동작은 그대로 정상임을 확인.

**검증**: `apps/mova/tests`+`apps/dispatch`+`apps/titanic/tests` 전체
91 passed, 1 skipped. `main.py` import 정상.

### 산출물 (8)
- `apps/titanic/domain/entities/passenger_jack_trainer_entity.py`,
  `apps/titanic/adapter/outbound/mappers/passenger_jack_trainer_mapper.py`
  (버그 수정).
- `apps/titanic/tests/domain/value_objects/test_passenger_jack_trainer_vo.py`,
  `apps/titanic/tests/domain/etitites/test_passenger_jack_trainer_entity.py`,
  `apps/titanic/tests/adapter/outbound/mappers/test_passenger_jack_trainer_mapper.py`
  (새로 작성), `test_korean_ai_adapter.py`(삭제).
- `suvisdev/main.py`(`seed_assistants_if_empty` 블록 제거).

---

### [9] LangGraph 하네스 문서 작성

**배경**: 사용자가 LangChain 선형 체인의 한계(분기·루프·상태관리 불가)와
LangGraph 도입 근거, Neo4j 기반 GraphRAG(지식그래프 구축·Text-to-Cypher·
하이브리드 검색) 자료를 제공하며, 시멘틱 라우터가 reasoning이 필요한
질문을 받았을 때 LangGraph를 활용하는 하네스 문서 작성을 요청. 이번엔
문서만 요청받아 코드는 건드리지 않음.

**작성**: `apps/execsuite/_docs/ranggraph-harness.md` — LangGraph 도입
근거, GraphRAG/Neo4j 활용법, 장단점, "이 프로젝트와의 접점" 절 작성.
접점 절은 실제 코드 기준으로 현재 상태를 짚음: `semantic_router_interactor`
(ontology)는 아직 `crud`/`rag`/`general` 3갈래뿐 "reasoning" 신호 없음,
`rangchain_chat_engine_repository.py`는 단일 선형 LCEL 체인, `langgraph`/
`neo4j-graphrag`는 `requirements.txt`에 설치만 돼 있고 코드베이스 어디서도
미사용, Neo4j 서버 자체가 `.env`에 `NEO4J_URI`/`NEO4J_USER` 없이 미배포
상태(`neo4j-hanress.md` 기존 확인 내용과 일치). 그 위에 제안 흐름(semantic_router
"reasoning 필요" 신호 추가 → LangGraph StateGraph의 retrieve→generate→
verify→재시도/종료 루프 → Neo4j 배포 후 GraphRAG로 retrieve 노드 보강)을
다이어그램과 단계적 도입 순서로 남김 — 실제 구현은 보류.

### 산출물 (9)
- `apps/execsuite/_docs/ranggraph-harness.md`(신규 작성).

---

### [10] Neo4j Docker 설치 전략 문서 작성

**배경**: [9] ranggraph-harness.md가 제안한 GraphRAG retrieve 노드를 실제로
쓰려면 Neo4j 서버가 먼저 떠 있어야 함 — 그 서버를 이 프로젝트 기존
방식(docker-compose)대로 띄우는 전략 문서 작성 요청. 문서만 요청받아
`docker-compose.yaml`/`.env` 실제 수정은 하지 않음.

**작성**: `apps/execsuite/_docs/neo4j-strategy.md` — 현재 상태(neo4j 서비스
없음, `.env`엔 비밀번호만, `star-craft-pipeline.md`에 예전 계획 스니펫
존재) 재확인 후, `docker-compose.yaml`에 추가할 `neo4j` 서비스 정의안
(`neo4j:5.26-community`, `NEO4J_AUTH`/`NEO4J_PLUGINS=apoc`, 포트
7474/7687, `neo4j_data`/`neo4j_logs` 네임드 볼륨, healthcheck — 기존
db/redis 서비스와 같은 패턴), `.env` 추가안(`NEO4J_URI`/`NEO4J_USER`,
`neo4j-hanress.md`가 이미 예정해둔 값), backend 컨테이너가 실제로 연결할
때 `DATABASE_URL`/`REDIS_URL`과 같은 "호스트용 vs 컨테이너용 URI 분리"
패턴 적용 방법, 기동·검증 절차(기존 `neo4j-hanress.md`의 확인 코드 재사용)
를 정리. 남은 결정 사항(버전 태그 재확인, EC2 리소스, APOC 필요 여부)도
명시.

### 산출물 (10)
- `apps/execsuite/_docs/neo4j-strategy.md`(신규 작성).

---

### [11] EXAONE-3.5-2.4B-Instruct-AWQ 기반 lora-server 초기 세팅 (RTX 4060 8GB, 추론 전용)

**배경**: 초기화된 노트북에 lora-server(mova RAG 답변 생성용)를 새로 세팅.
원래 계획은 EXAONE AWQ였는데, `EXAONE_LOCAL_AI_SETUP.md` 8-1엔 8GB GPU에서
EXAONE-AWQ **학습**이 OOM나서 현재 운영은 Qwen2.5-1.5B(plain)로 돼 있다는
점을 먼저 확인시킴. 사용자는 "추론 전용"이 목적이라 학습 OOM은 무관하다며
EXAONE-3.5-**2.4B**-Instruct-AWQ(원래 계획이던 7.8B가 아니라 2.4B)로 진행
결정. 학습된 LoRA 어댑터(`~/lora_adapters/LATEST`)는 이 노트북에도 백업에도
없어서, 재학습·복사 없이 `serve.py`에 "어댑터 없으면 베이스만" 폴백을 최소
수정으로 추가하기로 함.

**환경 구성**: `cmake`/`nvidia-cuda-toolkit` sudo 설치(사용자 직접 실행) →
`uv` 설치 → `~/.venv-exaone`(python 3.12) 생성 → `torch==2.13.0+cu126`,
`transformers==5.13.1`, `gptqmodel==7.1.0`(소스 빌드), `peft`, `torchvision`
(gptqmodel 내부 import에 필요 — 기존 문서엔 없던 의존성), `optimum>=1.24.0`
(peft가 gptqmodel 백엔드를 인식하는 데 필요) 설치. `LGAI-EXAONE/EXAONE-3.5-2.4B-Instruct-AWQ`
다운로드(2.1GB, repo root).

**실측 확인**:
- VRAM: 베이스 단독 로드 2455MiB, generate 후 2477MiB, 미학습 더미 LoRA까지
  얹어도 2533MiB — 8GB 카드에서 여유 충분(~5.6GB 남음).
- `BACKEND.EXLLAMA_V2` 커널 정상 동작(7.8B에서 겪었다는 Marlin 행 현상 없음,
  JIT 컴파일 2~16초).
- `get_peft_model()`이 7.8B 문서의 wte 패치(`_input_embed_layer="wte"`) 없이도
  정상 동작 — 이 2.4B 체크포인트·현재 transformers/peft/optimum 조합에선
  해당 패치가 불필요함을 확인.

**오류·막힌 점**:
- 다운로드된 `modeling_exaone.py`의 `create_causal_mask()` 호출이
  `transformers==5.13.1`과 호환 안 됨(`input_embeds`→`inputs_embeds` 이름
  변경, `cache_position` 인자 제거로 `TypeError`). 로컬 체크포인트 파일의
  해당 호출부만 최소 수정 — 7.8B 문서의 "wte 패치"와 같은 성격(체크포인트
  remote code가 설치된 transformers 버전보다 오래됨).

**수정/구현**: `model_servers/lora_server/serve.py` — `_read_latest()`가
`LATEST` 파일이 없으면 `None`(어댑터 없음) + `LORA_FALLBACK_BASE_MODEL`/
`LORA_FALLBACK_BACKEND`(기본값 EXAONE-3.5-2.4B-Instruct-AWQ/awq_gptqmodel)를
반환하도록 수정, `_load()`는 `adapter_dir`가 없으면 `PeftModel` 래핑을
생략하도록 수정. 실제 `uvicorn model_servers.lora_server.serve:app --port 8200`으로
기동해 `/health`(`adapter_dir: null` 확인)·`/generate` 실호출까지 검증함.

### 산출물 (11)
- `model_servers/lora_server/serve.py`(수정, 어댑터 없을 때 베이스 전용 폴백).
- `EXAONE-3.5-2.4B-Instruct-AWQ/modeling_exaone.py`(패치, 다운로드된 체크포인트 파일 — 리포 추적 대상 아님).
- `~/.venv-exaone`(신규 venv, 리포 밖).

---

---

## 2026-07-27

### [5] pdf_summary → pdf_loader 네이밍 환원 + LangChain 문서 2건

**배경**: 사용자가 [4]에서 만든 `pdf_summary_*` 네이밍을 원래 자신이 만들었던
파일명 `pdf_loader_interactor.py` 기준으로 되돌려달라고 요청.

**수정**: 13개 파일 `git mv`로 `pdf_summary_*` → `pdf_loader_*` 리네임,
클래스명도 동반 변경(`PdfSummaryUseCase`→`PdfLoaderUseCase`,
`PdfSummaryInteractor`→`PdfLoaderInteractor`, `PdfSummaryPort`→`PdfLoaderPort`,
`PdfSummaryRepository`→`PdfLoaderRepository`, `PdfSummaryOrm`→`PdfLoaderDocumentOrm`).
DB 테이블명 `pdf_summaries`→`pdf_loader_documents`(아직 실 DB 미적용 마이그레이션이라
새 리비전 없이 기존 파일 내용만 수정). 사용되지 않던 `PdfSummaryCommand` 죽은
코드 제거. `alembic/env.py` import, `adapter/inbound/api/__init__.py` 라우터
등록도 함께 갱신. import + 라우터 등록(`/pdf/summarize`) 재검증 완료.

**추가**: `apps/silicon_valley/_docs/rangchain-monigstar-strategy.md` —
LangChain 활용 사례(Morningstar 금융 인사이트 엔진) 문서화. 사용자가 실제
코드 구현은 원치 않아(이 저장소에 금융/시장 데이터 소스가 없음) 문서만 작성.

### 산출물 (5)
- 리네임된 13개 파일(경로는 위 커밋 diff 참고), `alembic/env.py`,
  `apps/silicon_valley/adapter/inbound/api/__init__.py`,
  `apps/silicon_valley/_docs/rangchain-monigstar-strategy.md`(신규).

---

### 작업 내용
- **03(Loom, 시맨틱 분할) 관문0 실측 조사** — "OSM 서울 walk가 보도를
  별도 way/태그로 갖는가(있으면 CV 불필요, 폐기)"를 Overpass API로 실측.
  용도 재정의 "보도 유무/폭" 기준으로 판정.
- 조사 중 사용자 지시로 **스코프 재조정**('폭' 폐기 → '유무'만, OSM
  `footway=sidewalk` 부분 데이터로 갈 수 있는지 재검토)까지 진행.

### 데이터 (Overpass API 실측, overpass-api.de)
- 서울 3개 지역 `sidewalk=*` 도로 속성 밀도:
  - 강남(37.495,127.025,37.515,127.050): 도로 903 / sidewalk 태그 11 (**1.2%**)
  - 성북 주거(37.585,127.010,37.605,127.035): 도로 1127 / sidewalk 태그 5 (**0.4%**),
    `footway=sidewalk` way 131, footway 전체 545, `width` 태그 5
  - 종로: footway 전체 922 (레이트리밋으로 일부 셀만)
- **커버리지 실측**(성북 소구역 37.590,127.010,37.605,127.030):
  도로 643 way/**96.85km** vs `footway=sidewalk` 25 way/**3.47km**
  → **보도길이/도로길이 = 0.04** (완전 양방향=2.0, 편측 완전=1.0 기준).
  도로 길이의 ~96%에 매핑된 보도 없음.

### 결론
- **관문0: "폐기(CV 불필요)" 불성립** — `sidewalk=*` 도로 속성은 사실상
  전무(0.4~1.2%), `width` 태그도 전무(재정의 용도 '폭'은 OSM에서 못 얻음).
- **스코프 재조정('유무'만)도 불가** — 두 각도 수렴: (1) 개념: OSM open-world라
  "매핑 없음 ≠ 보도 없음", "보도 없음→페널티" 규칙의 *부재* 신뢰 불가.
  (2) 실측: 커버리지 4% → 페널티가 도로 ~96%에 발화 = 노이즈.
- **최종: 03(Loom)을 04·08과 동급의 정식 '폐기/제외'로 확정(사용자 승인).**
  보도 신호 자체가 서울 OSM에 존재하지 않음이 실측 확인됨. 관문1(스트리트뷰+CV)은
  소비처 walk 그래프가 데모(4간선)이고 CV는 전 간선 이미지 필요 → 관문1
  이미지 비용 문제로 회귀.

### 오류·막힌 점
- Overpass 공개 서버(overpass-api.de) 과부하로 다수 쿼리 timeout/406/empty.
  미러(kumi.systems, private.coffee)도 무응답. curl+User-Agent로 서버 여유
  시점에만 성공 → 강남·종로 일부 셀 미수집(결론엔 영향 없음).

### 산출물
- 본 로그, `SUVIS_ADMIN_MULTIAGENT_PROGRESS.md`(03 제외 확정 반영 —
  완료 목록 이동 + 진행 중 비움 + 감사표 갱신),
  `apps/ontology/_docs/03_semantic_segmentation_agent.md`(⛔ 제외 배너 + §5.4
  최종 확정) 갱신.

---

### [2] 어드민 dispatch/harvester 백엔드 인증 공백 차단

**배경**: PROGRESS 백로그 "어드민 백엔드 인증 공백" — `/api/v1/dispatch/*`·
`/api/ontology/harvester/*` 라우터에 `require_admin`이 없어 프론트 `AdminAuthGate`
우회 직접 호출 시 무인증 통과. `_ApiAuthMiddleware`는 `/docs`류만 막고 API
경로는 미들웨어 레벨 상시 공개임을 확인(인증은 라우터별 Depends로만).

**조사에서 드러난 것(구현 전 확인)**:
- 인증 스킴 2종 — auth 게이트웨이(RS256/roles/aud, `shared/security/token_verifier.py`)
  vs viewer 세션(HS256/role, `require_admin`). 어드민 UI가 실제로 보내는 건
  후자라 dispatch/harvester도 `require_admin`을 써야 일관.
- 어드민 UI의 dispatch/harvester 호출은 Next 프록시(`backendFetch`, Basic
  서비스 자격증명)를 거쳐 **사용자 세션 Bearer가 백엔드까지 안 감** → 백엔드
  가드만 추가하면 정상 호출도 401. 3계층 동시 수정 필요.
- import-linter: `require_admin`을 `core`가 아니라 "cross-app 토큰 검증 전용"
  리프 패키지 `shared`로 이동하는 게 계약(shared-independence)·구조에 맞음.
  실측 검증 결과 shared/spoke/auth 계약 모두 KEPT, 내 변경으로 인한 신규 위반
  0건(hub-independence BROKEN은 `core→viewer.orm` 기존 커플링, baseline 동일).

**수정·구현 (3계층)**:
1. 가드 이동: `viewer/dependencies/require_admin.py` → `shared/security/require_admin.py`
   (viewer 두 어드민 라우터 import 재지정, 원본 삭제).
2. 백엔드 가드 추가(어드민 UI 구동분만): dispatch `email/telegram/discord` POST(발송),
   `receive` GET·DELETE(수신함), ontology harvester `scrape/crawl/sites`. **`receive`
   POST(외부 인입)는 제외**.
3. 프론트 프록시 7개(`suvis/app/api/{dispatch,harvester}/*`)가 들어온 `Authorization`을
   `backendFetch`로 전달.
4. 프론트 클라 4개(mail/telegram/receive 페이지 + harvester-command-form)가 세션
   Bearer 첨부. `suvis/lib/suvis-session.ts`에 `authHeader()` 헬퍼 추가.

**검증**:
- import-linter(uv 일시 설치, PYTHONPATH=apps:.): 5 kept / 1 broken(기존) — baseline 동일.
- 백엔드 변경 파일 `py_compile` OK, 잔여 `viewer.dependencies.require_admin` 참조 0.
- 프론트 `npm run type-check` exit 0.
- 가드 런타임 실측: no-auth→401, 무효서명→401, 비관리자 role→403, 관리자→AdminPrincipal.

**남긴 것(후속 백로그)**: dispatch `watcher/judge/spam/adress` 라우터는 어드민 UI
미사용이라 이번 범위 밖. 각 엔드포인트가 외부 인입인지 개별 확인 후 보호 판단할 것
(검증 없이 가드 씌우지 말 것).

### 산출물 (2)
- BE: `shared/security/require_admin.py`(신규·이동), dispatch
  `email/telegram/discord/receive_router.py`, ontology `harvester_router.py`,
  viewer `admin_agents_router.py`·`admin_users_router.py`(import 재지정).
- FE: `suvis/app/api/{dispatch/email,dispatch/telegram,dispatch/discord,dispatch/receive,harvester/scrape,harvester/crawl,harvester/sites}/route.ts`,
  `suvis/app/admin/dispatch/{mail,telegram,receive}/page.tsx`,
  `suvis/app/admin/harvester/_components/harvester-command-form.tsx`,
  `suvis/lib/suvis-session.ts`.

---

### [3] alembic 마이그레이션 체인 누락 테이블 수정 + neo4j-graphrag 설치

**배경**: 사용자 보고 — 완전히 빈 DB에서 `alembic upgrade head`를 실행하면
`20260701_0001`에서 `relation "dispatch_adress" does not exist`로 실패.
지금까지는 backend startup의 `create_all()`이 테이블을 만들어줘서 드러나지
않았음. Google 로그인 500(새 DB에 `users`/`user_identities` 없음)도 같은
원인 의심.

**원인 조사**: `alembic/env.py`의 `target_metadata`(6개 Base) 대비 마이그레이션
체인의 `create_table` 호출을 전수 비교. `dispatch_adress`뿐 아니라 `users`,
`groups`, `admins`, mova 앱의 `movies`/`actors`/`characters`/`assistants`/
`collections`/`tags`/`chat`/`rankings`/`reviews`/`picks`/`watchlist`,
`titanic_passengers`, `vision_uploads`까지 전부 마이그레이션 체인에 CREATE가
없이 `create_all()`로만 존재해온 테이블이었음(alembic을 프로젝트 중간에
도입하면서 베이스라인 마이그레이션을 만든 적이 없었던 게 근본 원인).

**수정·구현**: 체인 맨 앞(20260604_0001보다 앞)에 베이스라인 마이그레이션
`20260604_0000_create_baseline_v1_tables.py` 신설, `20260604_0001`의
`down_revision`을 여기로 변경. 각 테이블은 뒤따르는 `41f584bfcb4e`(mova v2
스키마) 등이 적용되기 **직전 상태**로 생성하도록 설계(예: `movies.release_year`는
VARCHAR(8), `genres` 컬럼 존재, `characters.character_name` 없음,
`users.age_group` 있음) — 이후 리비전이 그 위에 그대로 ALTER 적용돼야 최종
스키마가 현재 ORM과 일치하기 때문. FK 의존 순서(groups→users→collections→
movies→actors→characters→assistants→tags→chat→rankings→reviews→picks→
watchlist) 고려해 테이블 순서 배치.

**검증**: 로컬엔 Docker/Postgres가 없어 EC2의 실제 `pgvector/pgvector:pg16`
이미지로 별도 테스트용 컨테이너(`suvisdev_migration_test_db`, 포트 15432,
기존 운영 DB 컨테이너와 별개)를 띄우고 SSH 터널로 연결. 백엔드 최소 venv
(`.venv_migration_test`, gitignore됨, sqlalchemy/alembic/psycopg/pgvector/
fastapi만 설치)로 완전히 빈 DB에 `alembic upgrade head` 실행 → 전체 10개
리비전 끝까지 성공, `alembic current`가 단일 head(`f3a7c9e21b6d`)로 확인.
`movies`/`users`/`characters`/`reviews` 최종 스키마를 `\d`로 대조해 현재
ORM과 일치 확인. 시행착오: `movies.release_year` VARCHAR→INTEGER 타입 변경
시 서버 디폴트(`''`)가 자동 캐스팅되지 않아 실패 → 베이스라인에서 해당
컬럼 디폴트를 제거해 해결.

**설계 의도(기존 배포 DB 영향 없음)**: 새 베이스라인은 체인의 새 루트로
삽입되므로, 이미 `alembic_version`이 어떤 리비전에든 스탬프돼 있는 기존
DB(운영 DB 포함)에는 적용되지 않음 — `None`에서 시작하는 완전히 빈 DB에만
적용된다.

**추가**: `requirements.txt`에 `neo4j-graphrag==1.18.0` 추가, 실제 백엔드
venv(`~/.venv`)에 설치·import 확인. `apps/silicon_valley/_docs/neo4j-hanress.md`에
그래프 데이터 모델 개념 + 연결 확인 절차(Python 드라이버/cypher-shell/브라우저)
문서화 — 실제 Neo4j 인스턴스는 아직 미배포(`.env`에 `NEO4J_PASSWORD`만 있고
`NEO4J_URI`/`NEO4J_USER` 없음, docker-compose에도 서비스 없음 확인).

### 산출물 (3)
- `suvisdev/alembic/versions/20260604_0000_create_baseline_v1_tables.py`(신규),
  `suvisdev/alembic/versions/20260604_0001_create_titanic_person_booking.py`(down_revision 변경),
  `suvisdev/requirements.txt`(neo4j-graphrag 추가),
  `suvisdev/apps/silicon_valley/_docs/neo4j-hanress.md`(신규).

---

---

### [4] PDF 업로드→추출→요약 파이프라인 (silicon_valley, **완료**)

**배경**: 사용자가 `neo4j-graphrag`의 `PdfLoader` 예시를 참조해 PDF 업로드→텍스트
추출→요약 파이프라인을 inbound router~outbound repository까지 완성형으로
요청. 헥사고날 컨벤션은 ontology `vision` 슬라이스(`vision_router.py` 등)를
그대로 참고.

**설계**: `pdf_summary_*` 네이밍. 포트 3개 — 추출(`PdfExtractorPort`, neo4j-graphrag
`PdfLoader` 어댑터), 요약(`PdfSummarizerPort`, 기존 `T1MidFakerOrchestrator`/exaone
Ollama 재사용), 저장(`PdfSummaryPort`, `NeoTheOneBase` + `get_mova_session_factory()`
— vision_uploads와 동일 패턴). `ensure_titanic_tables()` 같은 create_all() 폴백은
**의도적으로 안 씀**(오늘 [3]에서 고친 문제 재발 방지) — 대신 정식 alembic
마이그레이션(`20260727_0001_create_pdf_summaries`, head `f3a7c9e21b6d` 뒤에 추가)로
테이블 생성, `alembic/env.py`에 ORM import 등록 완료.

**완료된 파일**:
- `alembic/env.py`(pdf_summary_orm import 추가)
- `alembic/versions/20260727_0001_create_pdf_summaries.py`(신규 — 아직 미검증)
- `apps/silicon_valley/adapter/outbound/orm/pdf_summary_orm.py`
- `apps/silicon_valley/app/dtos/pdf_summary_dto.py`
- `apps/silicon_valley/app/ports/input/pdf_summary_use_case.py`
- `apps/silicon_valley/app/ports/output/pdf_summary_extractor_port.py`

**추가 완료된 파일**: `pdf_summary_summarizer_port.py`, `pdf_summary_repository_port.py`,
`app/use_case/pdf_summary_interactor.py`(자리표시자 `pdf_loader_interactor.py`는
삭제), `adapter/outbound/extractor/pdf_summary_pdfloader_extractor.py`(temp file로
`PdfLoader.run(filepath=Path)`에 전달), `adapter/outbound/llm/pdf_summary_ollama_summarizer.py`
(T1MidFakerOrchestrator 재사용, 입력 12000자 상한), `adapter/outbound/repositories/pdf_summary_repository.py`,
`adapter/inbound/api/v1/pdf_summary_router.py`(`POST /pdf/summarize`), `dependencies/pdf_summary_provider.py`,
`adapter/inbound/api/__init__.py`에 등록(최종 경로 `/api/v1/pdf/summarize`).

**검증**: `~/.venv`(neo4j-graphrag 포함)에서 라우터 import + `/pdf/summarize`
등록 확인, 마이그레이션 파일 `py_compile` OK, ORM 테이블 컬럼 확인. **미검증**:
실제 빈 DB에 `alembic upgrade head`(간단한 단일 create_table이라 위험 낮음,
필요시 EC2 임시 컨테이너로 재검증 가능), Ollama 서버 연동 실사용 테스트.

### 산출물 (4)
- 위 파일 전체. 커밋 전.

---

---

## 2026-07-24

### 작업 내용
- 06(Sentinel, 이상 탐지) **H4(추론 어댑터) + H5(HTTP API + MCP tool) 구현**
  — H3까지의 방향 전환(CLIP 제로샷 + Laplacian variance)을 실제 코드로
  반영하고 MCP tool까지 노출.
- **[1순위 백로그 해결] vision app→adapter DIP 위반 + 순환 import 근본 수정**
  — H6에서 드러난 순환(테스트만 우회 중)을 제거.
- **[2순위 (c)+(d)] S3 경로 Tank 단일화 + boto3 기본 자격증명 체인 전환.**
- **03(Loom, 분할) 이미지 수집 경로 조사 — 종료조건 합의(읽기 전용 분석).**
- 커밋 워크플로우 훅 설정 — 커밋 요청 시 두 추적 문서를 먼저 갱신하도록
  리마인더(공유용 `.claude/settings.json`, 커밋됨).

### 수정/구현

**1) 06 Sentinel H4**
- 미결정 사항(포트 1개 vs 2개) 확인 후 **포트 1개 통합**으로 확정하고 진행.
- `app/dtos/anomaly_detection_dto.py`: `AnomalyResult`를 PatchCore 가정
  (`anomaly_score`/`is_anomaly`/`heatmap_b64`)에서 `is_poster`/
  `poster_confidence`/`is_blurry`/`sharpness_score`로 재설계.
- `adapter/outbound/resource_adapters/sentinel_anomaly/sentinel_anomaly_adapter.py`
  (신규): CLIP 제로샷(`openai/clip-vit-base-patch32`, 임계값 0.5)과
  Laplacian variance(256x256 정규화, 임계값 345.77)를 한 어댑터에서 순서대로
  호출. CLIP은 `echo_sentiment_adapter.py`와 동일하게 호출당 로드→추론→언로드.
- `dependencies/anomaly_detection_provider.py`(신규), port/interactor
  docstring을 PatchCore→CLIP/Laplacian으로 갱신.
- `test/test_sentinel_anomaly_adapter.py`(신규, `@pytest.mark.gpu`) —
  `test/good`·`test/blur` 샘플로 포트→VO 반환 검증.

**2) 06 Sentinel H5**
- `adapter/inbound/api/v1/anomaly_detection_router.py`(신규):
  `image_classifier_router.py` 패턴, `POST /sentinel/detect`(전체 경로
  `/api/vision/sentinel/detect`), `UploadFile` 입력.
- `adapter/inbound/mcp/anomaly_detection_mcp_server.py`(신규):
  `image_classifier_mcp_server.py` 패턴, `detect_anomaly(image_b64) -> dict`
  tool이 HTTP로 라우터 호출.
- `adapter/inbound/api/__init__.py`: `vision_router`에
  `anomaly_detection_router` 등록.
- `scripts/test_mcp_sentinel_client.py`(신규): stdio MCP 클라이언트로 tool
  목록 + 호출 검증.
- 검증: 백엔드 리빌드+재기동 후 `app.routes`에 경로 등록 확인,
  MCP tool 호출 2회 성공(good→`is_poster:true`, blur→`is_blurry:true`),
  VRAM 2863→3014MB(호출당 +30~120MB로 CLIP 가중치 누적 아님 → 로드-언로드
  정상), lora-server 정상. GATE_H5_PASS.

**3) 06 Sentinel H6 — `/vision/upload` 업로드 게이트 통합**
- 용도 확정(소거법): harvester=텍스트만 수집, TMDB=poster_url 참조(항상 포스터),
  lora-server=텍스트 생성기, Prisma(05)=미구현 → 이미지 입력이 불확실한 유일한
  경로가 `POST /vision/upload`라 여기에 게이트로 붙임(근거 추적은 이 세션 대화).
- `app/dtos/vision_dto.py`: `VisionUploadResponse`에 `poster_confidence`/
  `sharpness_score`/`is_poster_warning` 추가(기본값 있어 repo 무변경).
- `app/use_cases/vision_interactor.py`: `AnomalyDetectionPort` 주입,
  `upload_image`가 `to_thread`로 detect → 블러 하드 게이트(임계값 345.77 미달
  `ValueError`→400) + 포스터 소프트 플래그(`poster_confidence`<0.5 경고, 차단 안
  함). 임계값을 interactor가 raw 값으로 소유(어댑터 부울은 /sentinel·MCP용).
- `dependencies/vision_provider.py`: `get_anomaly_detection_port` 재사용 주입.
- 검증: `test/test_vision_upload_sentinel_gate.py`(gpu, fake VisionPort+실제
  Sentinel) 3경로 PASSED — good(통과+저장), blur(하드 반려+미저장),
  cast_0001(소프트 플래그+저장). 앱 import 무결성(`main` 7 vision routes) 확인,
  VRAM 3034→3034 안정.
- 동기 지연(~20s CLIP 로드)·VRAM 경합은 감수(어드민 간헐 경로, to_thread, CLIP
  경량) — 근거 `06 §6.9`.

**4) AWS S3 매니저(Tank) 신설** — 향후 AWS 이전(이미지/객체를 S3 URL로
전달, ontology 00_COMMON §6) 대비. mova/gildle 도메인과 무관한 인프라 작업.
- `core/matrix/aws_tank_s3_manager.py`(신규): `Tank` 클래스. IAM 액세스 키를
  하드코딩하지 않고 Keymaker에서 받아 boto3 S3 클라이언트 생성. 키 없으면
  `ready=False` + 클라이언트 접근 시 graceful `RuntimeError`. 메서드:
  `list_buckets`/`upload_bytes`/`download_bytes`/`generate_presigned_url`.
  모듈 싱글턴 `tank`/`get_tank()`(Keymaker 패턴).
- `core/matrix/vauly_keymaker_secret_manager.py`: AWS 자격증명·리전·버킷을
  Keymaker가 단일 관리하도록 `aws_access_key_id`/`aws_secret_access_key`/
  `aws_region`/`vision_s3_bucket` 속성 추가. Tank는 `os.getenv`를 직접 읽지
  않고 이 값을 받아 씀(사용자 요청으로 os.getenv 직접 접근 → Keymaker 경유로
  리팩터).
- `.env.example`: AWS IAM 액세스 키 블록 추가(`AWS_ACCESS_KEY_ID`/
  `AWS_SECRET_ACCESS_KEY`/`AWS_REGION`/`VISION_S3_BUCKET`). 변수명은 기존
  `vision_s3_repository.py`(boto3 기본 자격증명 체인)와 맞춰 재사용.
- 검증: 컨테이너에서 import + graceful degradation(키 없을 때 `ready=False`,
  클라이언트 접근 에러) 확인. 실 버킷 연동은 키 주입 후 별도.

**5) [1순위 백로그] vision app→adapter DIP 위반 + 순환 import 근본 수정**
- 위반: `app/ports/input/vision_use_case.py`·`app/use_cases/vision_interactor.py`가
  어댑터 pydantic 스키마 `VisionIntroduceSchema`를 인자 타입으로 임포트 →
  `vision_use_case→vision_schema→api/__init__→vision_router→vision_use_case` 순환.
- 수정: 포트·interactor를 앱 DTO `VisionIntroduceQuery`(이미 존재, repository 포트도
  이걸 받음)로 바꾸고, schema→query 변환을 어댑터 계층(`vision_router`)으로 올림.
  interactor는 query를 repository로 직행(변환 제거). dead가 된 `vision_schema.py`
  삭제(`schemas/__init__` 빔, 다른 참조 없음 확인).
- H6 테스트에서 넣었던 우회(`import ontology.adapter.inbound.api` 선로드) 제거 —
  이게 통과한다는 게 근본 해결의 증거(테스트 로드 경로 = 프로덕션 경로).
- 검증: 이전에 순환으로 실패하던 `import ontology.dependencies.vision_provider`가
  성공, `from main import app` 부팅(vision routes 7), H6 게이트 3/3 PASSED(우회 없이).
- semantic_router_dto도 어댑터 스키마 참조하나 `TYPE_CHECKING`/지역 임포트라 런타임
  순환 없음 → 이번 범위 밖(DIP 냄새만, 위험 아님).

**6) [2순위 백로그 (c)+(d)] S3 경로 Tank로 단일화 + 기본 자격증명 체인 전환**
- 배경: `VisionS3Repository`가 자체 `boto3.client`(기본 체인), Tank는 명시적 키
  전달 — S3 경로가 둘로 갈리고 자격증명 전략도 반대. 사용자 결정: (c)+(d) 함께,
  기본 체인으로 통일.
- Tank(d): `_access_key`/`_secret_key`/`ready`/키 전달 제거 →
  `boto3.client("s3", region_name=...)`만 사용(기본 체인). region/bucket은 계속
  Keymaker에서. boto3 기본 체인이 로컬은 `.env`가 os.environ에 실은 AWS_* env를,
  EC2는 인스턴스 IAM Role을 집는다 → 단일 경로.
- VisionS3Repository(c): 자체 boto3/os 제거, `get_tank()` 위임. 키 네이밍·
  content_type만 도메인 로직으로 남기고 put은 `tank.upload_bytes`(to_thread).
- Keymaker: `aws_access_key_id`/`secret` 속성은 vestigial(아무도 안 읽음, 기본
  체인이 env 직접 집음)로 남김 + 주석 정정. `.env.example`에 EC2 IAM Role이면
  키 비워도 된다는 노트 추가.
- 검증: `tank.client`가 명시적 키 없이 S3 클라이언트 빌드(전엔 ready=False로
  raise), `VisionS3Repository`가 Tank 싱글턴에 위임(save_image→Tank 버킷 체크
  RuntimeError 도달로 위임 경로 증명), `from main import app` 부팅 OK. 실 업로드는
  AWS 연결(버킷+키) 후 확인.

**7) 03(Loom, 분할) 이미지 수집 경로 조사 — 종료조건 합의(코드 변경 없음, 읽기 전용)**
착수 전 종료조건부터 합의하기로 하고 03 문서(§5)·gildle 라우팅 코드
(`route_weight_calculator.py`)를 읽어 3가지를 정리:
- **용도/소비처**: 재정의 스코프는 "보도 유무/폭"(계절 무관 구조 신호, 결빙은
  §5.1에서 기각). 소비처는 실재 — `RouteWeightCalculator.calculate_edge_weight`가
  `_near_hazard`(20m 근접→6배 페널티) 패턴처럼 "보도 없음/좁음"을 상시 페널티로
  얹으면 됨. **단 구멍 2개**: (a) 소비 그래프가 데모(`sample_walk_graph.json` 4간선),
  OSM 운영 미구현(코드에 osmnx 없음 확인). (b) OSM walk 태그가 보도를 이미 주면
  CV 불필요(중복). → "용도 없음"이 아니라 "CV가 필수 수단이 아닐 수 있음".
- **이미지 최소 조건**: 지상 스트리트뷰(항공 아님 — 가로수 canopy 폐색), 유효크롭
  ≥512px, 지오태그 정밀도 ≤~10~20m(간선 매칭 반경), 주간·비폐색(구조라 계절 무관,
  단 적설 배제), **커버리지=라우팅 그래프 전 간선(킬러 조건)**. 실질 판정 기준은
  해상도가 아니라 커버리지×합법성×비용.
- **폐기 수용**: 04·08 제외 선례와 동급으로 '폐기'를 정식 결론으로 수용하기로 제안
  (쓸 소스 없음 / OSM으로 충분함 둘 다 유효 종료).
- **합의한 관문 순서**: 관문0(OSM 보도 태깅으로 CV 불필요한지, 가장 쌈, 먼저) →
  관문1(스트리트뷰 소스 ToS/과금/커버리지) → GO는 둘 다 통과+최소조건 만족 시만.
- **상태**: 사용자 종료조건 합의 대기 → 합의되면 관문0부터 착수(아직 소스 조사 미착수).

**8) 커밋 워크플로우 훅 설정**
- 규칙 확정: 커밋 **요청 시** WORK_LOG(오늘 작업)·PROGRESS(완료 삭제·남은 작업)를
  **먼저 갱신 후** 문서+코드 함께 커밋(커밋 후 갱신은 순서가 거꾸로라 폐기).
- `.claude/settings.json`(공유용, 커밋됨)에 `UserPromptSubmit` 훅 — 프롬프트에
  `commit|커밋` 있으면 문서 먼저 갱신 리마인더 주입. grep 기반(호스트에 jq 없음).
  개인 permissions는 `.claude/settings.local.json`(전역 gitignore)에 유지.
- 검증: python3로 두 파일 JSON 유효성·훅 매칭/비매칭 재현, 이번 세션에서 실제
  발화 확인(이 프롬프트에 리마인더 주입됨).

### 오류·막힌 점
- **로컬 `.venv`/`.venv-exaone`에 pytest/opencv 없음** — 이 프로젝트의 실제
  런타임 의존성(`transformers==4.47.1`, `opencv-python`, `pytest`)은
  `requirements.txt` 기반으로 `suvisdev-backend-1` 도커 이미지에만 있고,
  compose에는 코드 전체가 아니라 `datasets`·`resources/crawled`만 바인드
  마운트돼 있어 새 파일이 컨테이너에 자동 반영 안 됨 → `docker cp`로
  변경/신규 파일 6개를 컨테이너에 직접 복사해 그 안에서 pytest 실행,
  둘 다 PASSED. VRAM은 호출 전후 2879MB로 동일(로드-언로드 정상 확인),
  lora-server(`:8200/health`) 정상 유지.
- **기존 순환 임포트 노출(H6 테스트)** — `app/ports/input/vision_use_case.py`가
  어댑터 계층 `adapter/inbound/api/schemas/vision_schema.py`를 임포트(app→adapter
  DIP 위반)해서, `vision_interactor`를 `api/__init__` 애그리게이터보다 먼저
  임포트하면 `vision_use_case → vision_schema → api/__init__ → vision_router →
  vision_use_case(partial)` 순환이 터진다. 프로덕션은 `main.py` 임포트 순서
  덕에 회피 중(앱 import 무결성 확인함). H6 테스트는 `api` 애그리게이터를 선
  로드해 우회. **근본 수정(포트가 어댑터 스키마를 안 보게)은 백로그 — 아래.**

### 산출물
- 문서 갱신: `apps/ontology/_docs/06_anomaly_detection_agent.md` §6.7(H4)·
  §6.8(H5)·§6.9(H6) 신규, `_docs/SUVIS_ADMIN_MULTIAGENT_PROGRESS.md` 06을 H0~H6
  완료로 갱신(완료 목록 이동, 감사표·우선순위 반영).
- 백엔드 이미지 리빌드(H5 코드 반영) — `suvisdev-backend-1` 재기동됨.
- 커밋/푸시/머지(모두 main 반영): Sentinel H4·H5 `df5a56b`, S3 매니저(Tank)
  `53bd4de`, Sentinel H6 `2da0762`, 블러 상수 주석+백로그 `e91d9c7`, Keymaker
  계약+시크릿 감사 `9994ed7`, vision DIP 순환 수정 `6098955`, S3 Tank 단일화+
  기본 체인 `dc9afbd`, 03 조사 기록+진행 메모 프루닝 `b8628bb`, 커밋 워크플로우
  훅(.claude/settings.json)+WORK_LOG(이 커밋).

### 백로그 (우선순위 조정 — 2026-07-24)

**[1순위] app→adapter DIP 위반 + 순환 import — ✅ 해결(2026-07-24, 위 수정/구현 5)**
- `vision_use_case`/`vision_interactor`가 어댑터 스키마 `VisionIntroduceSchema`를
  받던 것을 앱 DTO `VisionIntroduceQuery`로 교체, 변환을 `vision_router`로 올림,
  dead `vision_schema.py` 삭제. 테스트 우회 제거 후에도 통과 = 근본 해결.

**[2순위] 시크릿·S3 접근 경로 정리 (묶음)**

시크릿 관리 현황 감사 결과, Keymaker(`vauly_keymaker`)는 단일 관문이 아니라
여러 시크릿 접근 경로 중 하나였다(GEMINI/TMDB/KOFIC/AWS/DATABASE_URL만 관리,
나머지 JWT·OAuth·API_USERNAME 등은 각 app이 `os.getenv`로 직접 읽음).

**방향 결정 — Keymaker 전면 통합은 채택 안 함.** core/matrix가 TMDB_API_KEY·
JWT 키 같은 앱별 시크릿을 알게 되면 core → apps 역방향 의존이 생겨 헥사고날
원칙에 어긋난다. 나중에 정리한다면 core는 `SecretProvider` 인터페이스(메커니즘)
만 갖고, 키 목록은 각 app의 Settings가 소유하는 방향으로 간다.

- (a) TMDB/KOFIC 코드 중복(ontology `api_keys.py` / mova `keymaker.tmdb_api_key`):
  둘 다 같은 env 이름을 읽어 **값 divergence 위험 없음(상태 중복 아니라 코드
  중복)**, 앱별로 하나씩 가진 건 "app이 자기 키를 소유" 목표 방향과 오히려 일치.
  지금 mova에 accessor를 신설하면 pydantic-settings 이관 때 또 뜯게 됨 →
  **app별 Settings(pydantic-settings) 도입 시 mova·ontology 키 접근을 함께 이관.
  현재는 무해. 단독 실행 금지.**
- (b) `load_dotenv` 3곳 감사 완료(2026-07-24): **세 곳 모두 같은 파일**
  (`suvisdev/.env`) 로드 — vauly_keymaker·grid_oracle는 `override=True`,
  alembic/env.py는 `override=False`. 파일이 같아 값 분기는 없으나 override
  플래그가 불일치. **단일화 안 함** — Keymaker의 임포트 시 self-load는 scripts/를
  떠받치는 **기능(계약)**이라 제거 대상 아님(Keymaker docstring에 계약 명시함).
  override 불일치는 인지만 하고 현행 유지.
- (c)+(d) **✅ 해결(2026-07-24, 위 수정/구현 6)**: S3 경로를 Tank로 단일화 +
  Tank를 boto3 기본 자격증명 체인으로 전환. `VisionS3Repository`가 자체
  `boto3.client`를 버리고 Tank에 위임, Tank는 명시적 키 전달을 제거하고
  `region_name`만 지정 → 로컬(.env 키)·EC2(IAM Role)가 단일 경로로 처리됨.

**[유지] 하위 우선순위**
- 블러 임계값(345.77)은 포스터 분포 보정값이라 저디테일 비포스터(backdrop 등)가
  미달해 하드 반려될 수 있음 — 업로드 게이트 용도상 허용(현행 유지).
- Sentinel 소프트 플래그의 **저장 지속화 + 어드민 오버라이드 엔드포인트** — 저장
  계층(S3 배선인데 AWS 미연결, DB 폴백 미배선) 정리 후 처리(현행 유지).

---

---

## 2026-07-23

### 작업 내용
- 06(Sentinel, 이상 탐지) H3 디버깅 이어서 진행 — 이전 세션이 도중에
  끊긴 상태(포스터/노이즈/회색 점수 순서가 정보량 순서와 일치한다는 관찰까지만
  하고 중단)에서 재개.
- PatchCore(anomalib) 기반 접근을 근본 원인까지 추적 → 실패로 판정 →
  CLIP 제로샷 + Laplacian variance로 방향 전환.
- 02~08 나머지 비전 에이전트 전체에 대해 "용도/데이터/하드웨어" 적합성
  사전 감사(06의 실패에서 얻은 교훈 적용).
- VRAM 점유 정책 확정(실측 기반).
- 관련 문서·재개 메모 정리, git 커밋/푸시/머지 2회.

### 수정/구현

**1) additive/subtractive anomaly 원인 규명**
- `scripts/diagnose_sentinel_per_defect.py`(기존) 재실행 → normal/blur/black_bar/watermark
  그룹별 AUROC 분해(blur 0.573, black_bar 0.510, watermark 0.484).
- `scripts/diagnose_sentinel_feature_norm.py`(신규) — memory bank 진입 전
  patch embedding의 L2 norm을 그룹별로 추출해 NN-distance와 대조. blur만
  전역·균일하게 정상 분포 영역을 벗어나 잘 잡히고, black_bar(국소)·watermark
  (저강도)는 거의 안 잡힌다는 걸 확인(`06_anomaly_detection_agent.md` §5.3).

**2) "이상=포스터가 아닌 이미지" 재정의 시도 1차 (실패)**
- `scripts/prepare_sentinel_nonposter_dataset.py`(신규) — TMDB API로
  backdrop(예고편 스틸)·cast profile(인물 사진)·대체 포스터(textless/
  비주력 언어판) 수집.
- 사용자 지적 반영: (a) 종횡비 누출 방지 — Resize(256,256)이 종횡비를
  무시해 16:9 backdrop이 포스터보다 훨씬 심하게 찌그러지는 문제 →
  저장 전 전부 2:3 center crop. (b) 라벨 오류 — textless/비주력 언어판은
  TMDB 공식 포스터라 정상인데 처음에 "hard negative"로 잘못 라벨링 →
  `test/alt_poster_control`(위양성 대조군, 정상)로 재정의.
- `scripts/diagnose_sentinel_nonposter.py`(신규) — good/non_poster_easy/
  alt_poster_control 3그룹 점수 분포 + AUROC.
- 결과: AUROC 0.4429, 부트스트랩 95% CI [0.314, 0.566] → 0.5 포함 →
  "랜덤 이하"가 아니라 **"신호 없음"**(통계적으로 구분 불가). 수동
  pairwise 재계산으로 sklearn 라벨 극성 버그 아님도 확인.
- 결론: patch-level 텍스처 비교는 "포스터냐 아니냐"라는 전역적·구성적
  질문에 구조적으로 안 맞음 → 이 접근 기각.

**3) 방향 전환 — CLIP 제로샷 + Laplacian variance**
- `scripts/diagnose_sentinel_clip_poster_classifier.py`(신규) —
  `openai/clip-vit-base-patch32` 제로샷, 파인튜닝 없이 기존 라벨셋으로
  즉시 검증 → AUROC 0.8844(PatchCore 0.44 대비 압도적 개선).
- `scripts/compute_sentinel_blur_threshold.py`(신규) — 정상 포스터
  232장(256x256 정규화)의 Laplacian variance 하위 5퍼센타일 = 345.77.
  합성 블러 25장 전부(100%) 임계값 아래로 분리.
- PatchCore/anomalib은 Phase A(MVTec bottle AUROC 1.0, 파이프라인 정합성
  검증)만 근거로 남기고 포스터 도메인에서는 기각.
- 전체 근거를 `apps/ontology/_docs/06_anomaly_detection_agent.md` §5~§6.6에
  기록. H4(포트 통합)는 아직 미착수 — 상세 다음 단계는
  `SUVIS_ADMIN_MULTIAGENT_PROGRESS.md` §1 참고.

**4) 02~08 적합성 감사**
- mova(포스터 1장/영화 + 텍스트뿐)·gildle(이미지 자체가 없는 지오/테이블
  도메인) ERD·코드를 직접 확인해 용도/데이터/하드웨어 3항목 판정.
- 04(Atlas, 자세 추정)·08(Chronos, 영상 분류) — mova/gildle 어디에도
  용도가 없어 **제외**. 해당 문서 상단에 배너만 추가(내용 삭제 안 함).
- 03(Loom, 분할) — gildle `HazardZone`(결빙구역)과 엮는 재정의 검토.
  결빙 자체는 Cityscapes/Mapillary에 클래스가 없어(계절성 현상 vs 구조적
  클래스) 기각. 대안(보도/차도 구조 분할)은 라우팅 반영 방법은 명확하나
  이미지 수집 경로(gildle의 Kakao 연동은 지오코딩뿐, 로드뷰 API 아님)가
  미확정이라 **보류**(착수 안 함). `03_semantic_segmentation_agent.md` §5.
- 02(Argus)·05(Prisma) — 용도 위험/불확실이라 보류(제외는 아님).
- 감사 표 전체를 `00_COMMON_conventions.md` §8에 기록.

**5) VRAM 점유 정책 확정**
- `nvidia-smi`, `ollama ps`, `systemctl --user status lora-server`로
  실측. `00_COMMON_conventions.md` §1.1에 정책 명문화(아래 오류 항목 참고).

**6) 재개 메모 정리**
- `SUVIS_ADMIN_MULTIAGENT_PROGRESS.md` 전면 재작성 — 완료된 항목(어드민
  대시보드, 01, 07)은 상세 삭제하고 위치만 남김, 06 H4의 다음 할 일은
  파일 단위로 구체화(DTO 재설계 필요성, 미결정 설계 질문 등).

**7) 작업 일지 체계 신설**
- 이 파일(`_docs/WORK_LOG.md`) 신설 — 날짜별 상세 작업 기록(재개 메모와
  역할 분리: 재개 메모=현재 상태 요약, 작업일지=그날 있었던 일 상세).
- `CLAUDE.md`에 규칙 추가: **세션이 끝나기 전에 이 파일에 기록**. 중간에
  "커밋 시점을 트리거로" 잠깐 바꿨다가 사용자가 다시 세션 종료 기준으로
  정정(최종: 세션 종료 트리거).

### 오류·막힌 점

- **정규화 클리핑 버그 재발**: `diagnose_sentinel_nonposter.py` 1차 작성 시
  `PostProcessor(enable_normalization=False)`를 빠뜨려 min-max 정규화가
  다시 켜진 채로 실행 → score가 0.98~1.000에 몰려 AUROC가 0.4369라는
  의미 없는 값이 나옴(§5.1~5.2에서 이미 확인했던 문제인데 신규 스크립트에
  재도입). `PostProcessor(enable_normalization=False)` 추가 후 재실행해
  0.4393(raw score 기준)으로 정정 — 결론(신호 없음)은 안 바뀜.
- **TMDB `include_image_language` 필터 버그**: 대체 포스터(altlang) 수집 시
  API 요청 자체를 `include_image_language: "null,en,ko"`로 제한해놓고
  "en/ko가 아닌 포스터"를 찾으려 해서 항상 0건. `ja,zh,fr,de,es,it,ru`
  추가해 해결(15/15 확보).
- **정상 포스터 카운트 assert 실패**: `compute_sentinel_blur_threshold.py`
  초안이 `tmdb-*.jpg` 패턴만 찾아 190장(실제는 232장, 일부는 슬러그
  파일명이라 tmdb- 접두사 없음)에서 assert 실패. 패턴을 `*/*/*.jpg`로
  넓혀 해결.
- **컨테이너/호스트 데이터 비동기화**: `apps/ontology/resources/sentinel_poster`가
  컨테이너 안에서는 bind mount가 아니라 이미지 빌드 시점 복사본이라는 걸
  뒤늦게 발견 — 컨테이너 안에서 생성한 `non_poster_easy`/`alt_poster_control`가
  호스트에 자동 반영 안 됨. `docker cp`로 양방향 수동 동기화(스크립트는
  host→container, 데이터 산출물은 container→host)하는 방식으로 우회.
  디렉토리 이름을 `non_poster_hard`→`alt_poster_control`로 바꿀 때도 호스트에
  먼저 `mv`했다가 파일이 없어서 실패 → 컨테이너에서 먼저 rename 후
  `docker cp`로 새로 가져오는 순서로 정정.
- **`nvidia-smi` 계측 불안정**: 같은 세션 안에서 같은 `lora-server` 프로세스에
  대해 290MB(유휴)와 7975~7988MB(피크 직후로 추정)로 크게 다른 값이 나옴 —
  재시작 로그는 없어서 WSL2 GPU 패스스루 계측 문제로 판단. VRAM 정책에
  "free 수치만 믿지 말 것" 명시.

### 데이터

- `apps/ontology/resources/sentinel_poster/` 구성(2026-07-23 기준):
  - `train/good`: 190장(정상 포스터, 기존)
  - `test/good`: 42장(정상 포스터, 기존)
  - `test/blur`·`test/black_bar`·`test/watermark`: 각 25장(합성 손상, Phase B 잔존 — 스코프 제외됐지만 삭제 안 함, blur 임계값 검증용으로 재사용)
  - `test/non_poster_easy`: 40장(신규, backdrop 20 + cast profile 20, TMDB, 2:3 center crop)
  - `test/alt_poster_control`: 30장(신규, textless 15 + 비주력 언어판 15, TMDB, 2:3 center crop)
  - 소스: `apps/ontology/resources/genre_classifier_train`(232장)의 TMDB id 190개 재사용

### 산출물

- 커밋 `bac5565` — 06 additive/subtractive 원인 규명 + 범위 재정의(스크립트 6개 신규, 데이터셋 확장, 문서 §5~§6)
- 커밋 `e420d3f` — 02~08 감사 반영(00_COMMON §1.1/§8, 03/04/08 문서 수정)
- 둘 다 `suvisdev` → `main` fast-forward 머지 + 푸시 완료
- `SUVIS_ADMIN_MULTIAGENT_PROGRESS.md` 전면 갱신(미커밋, 사용자 확인 대기)
