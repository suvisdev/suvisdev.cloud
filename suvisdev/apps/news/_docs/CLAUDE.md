# news 앱 — news.suvisdev.cloud (2026-11-05)

**목적: 새 AI 기술·아키텍처 변화를 바로 알아 공부하는 것**(2026-11-05 사용자 결정).
메인은 **AI 섹션**(연구소 블로그·논문·릴리스·해설·커뮤니티·국내 AI 매체), **경제 섹션은 부록**(경제 언론 RSS + 검색).
국내 뉴스 기사에서 AI가 만든 기사에는 **숨기지 않고 배지**를 단다.
판정 기준의 원천은 하네스 저장소 밖 폴더(`Desktop\뉴스\newsdesk`)의 `news-ai-filter` 스킬 `references/rubric.md` 다.

## 원칙

- **원문 페이지는 가져오지 않는다.** RSS·검색 API 가 직접 준 것(제목·요약·링크·날짜·작성자, 일부 피드의 본문)만 쓴다.
  저장소의 기존 저작권 원칙(`ontology/.../google_news_scraper.py`, `mova/.../editor_reviews_scheduler.py`)과 같다.
- **화면·API 에 본문을 내보내지 않는다.** `ArticleSchema` 에는 제목·요약·원문 링크·섹션·묶음·배지만 있다.
- **AI 배지 판정은 한국어 뉴스 기사 묶음만**(`domain/sections.py` `JUDGED_GROUPS` = 국내 AI 매체·경제 언론·뉴스 검색).
  기사체 신호(기자명, '-다'체, 인용 표기)를 보는 규칙이라 영어 글·1차 출처에는 맞지 않는다 — 11-05 실측:
  국내 AI 매체를 뺀 AI 피드 3,321건에 돌리면 'AI 생성 의심' 13건(OpenAI·AWS·Microsoft Research 공식 블로그 포함), 보류 208건.
  판정하지 않는 묶음은 **본문도 저장하지 않는다**(본문은 판정에만 쓰므로).
- **배지는 신호로만 말한다.** `ai_disclosed`(매체가 AI 작성을 밝힘) → "AI 작성", `ai_suspected`(규칙·2차 판정 추정) → "AI 생성 의심",
  누르면 `reasons_ko`. "가짜·허위" 같은 단정은 쓰지 않는다. 사실 여부는 판정하지 않는다.
- **`domain/ai_filter/` 는 newsdesk 하네스 `scripts/ai_filter/` 와 같은 파일이다.** 표준 라이브러리만 쓴다(`.importlinter` news-domain-purity).
  기준을 바꾸면 rubric → `thresholds.json` → `signals.py` 순서로 고치고 `harness_version` 을 올린다. 버전이 바뀌면 다음 수집 주기에 그 주기 기사부터 다시 판정된다.
- **수집 스케줄러는 노트북에서만** (`ENABLE_NEWS_SCHEDULER=true`, 기본 꺼짐). 꺼져 있어도 `POST /api/v1/news/admin/collect` 로 한 주기를 돌릴 수 있다.
- **방문자 검색은 모아 둔 기사에서만** 찾는다(`/search`). 외부 검색 API 를 부르지 않아 할당량을 쓰지 않는다.
  캐시·IP 한도는 두지 않는다(11-09). 화면이 서버 컴포넌트라 요청이 모두 Vercel IP로 오고, Next가 같은 검색을 60초 캐시한다.

## 섹션·묶음 (`domain/sections.py`, 피드 목록 `adapter/outbound/http/latest_feeds.json`)

| 섹션 | 묶음 | 피드 (11-05 응답 확인) | 판정 |
|---|---|---|---|
| ai | lab 연구소·기업 블로그 | OpenAI, Google DeepMind, Google Research, Hugging Face, NVIDIA 개발자, Microsoft Research, AWS ML | 안 함 |
| ai | paper 논문 | arXiv cs.CL·cs.LG (새 논문만, 개정 공지 `replace` 건너뜀, 피드당 300건) | 안 함 |
| ai | release 오픈소스 릴리스 | GitHub `releases.atom` — vLLM, Ollama, Transformers | 안 함 |
| ai | commentary 해설·뉴스레터 | Simon Willison, Latent Space, Interconnects, Import AI, Lilian Weng, TLDR AI | 안 함 |
| ai | community 커뮤니티 | GeekNews, Hacker News(LLM·50점 이상), r/LocalLLaMA | 안 함 |
| ai | ko_media 국내 AI 매체 | AI타임스, 인공지능신문 | **함** |
| ai | video 영상·팟캐스트 | 유튜브 채널 RSS 12곳(Two Minute Papers, Karpathy, Yannic Kilcher, AI Explained, Dwarkesh, Latent Space, MLST, No Priors, Practical AI, 테디노트, 조코딩, 안될공학), 쇼츠 건너뜀 | 안 함 |
| economy | outlet 경제 언론 | 연합(경제·마켓+), 매경(경제·증권), 한경(경제·증권), 조선비즈, 머니투데이, 서울경제, 뉴시스·동아·경향·JTBC 경제 (13곳) | **함** |
| economy | search 뉴스 검색 | 경제 검색어 탭의 네이버 뉴스 검색 결과(키 있을 때) | **함** |

- 피드는 최신 50건만(`max_items`, 보관본 전체를 주는 피드가 있음 — OpenAI 1,359건·Hugging Face 897건).
- SBS 는 RSS 에 "개인 리더 이용 목적만 허용, 게시 금지" 문구가 있어 넣지 않는다. 안 되는 곳: Anthropic·Meta AI(RSS 404), r/MachineLearning(429).
- 한겨레 경제 RSS 는 글에 날짜가 없어(11-05 화면 확인 때 발견) 뺐다 — 날짜 없는 글은 수집 시각으로 정렬돼 첫 수집분 30건이 경제 첫 화면을 다 차지했다.
- AI타임스·인공지능신문은 날짜에 시간대가 없다("2026-11-05 17:27:15", 한국 시각). 피드 설정 `"naive_tz": "+09:00"` 로 읽는다 —
  없으면 UTC 로 읽혀 9시간 미래가 된다(11-05 운영 첫 수집에서 AI 메인 맨 위를 차지). 새 피드를 넣을 때 날짜 끝에 시간대가 있는지 본다.
- 목록 정렬·다음 쪽 기준은 `sort_at`(날짜가 없으면 수집 시각) — API 가 내보내고 화면은 마지막 글의 `sort_at` 을 `before` 로 넘긴다.
- 피드를 더하려면 `latest_feeds.json` 에 `{"name", "url", "group"}` 한 줄(묶음 코드는 위 표). 판정 범위는 묶음으로 정해진다.

## 흐름

```text
스케줄러(30분) 또는 POST /admin/collect
 → NewsCollectInteractor
     ├ RSS × latest_feeds.json(48곳) — 섹션·묶음 표시, 피드당 최신 N건, arXiv 개정 공지 건너뜀
     ├ 검색어 탭: 자기 섹션의 이번 주기 RSS 글을 domain.relevance 로 고름
     │    └ 경제 탭은 NaverNewsSearchClient(키 없으면 건너뜀) 결과도 더함
     ├ canonical_url 로 중복 제거(먼저 온 RSS 묶음을 남김, 검색·RSS 둘 다면 RSS)
     ├ 판정 범위 밖 묶음은 본문을 비움 → NewsPgRepository.save_articles / link_topic_articles
     └ 판정 범위 묶음 중 현재 하네스 버전 rules 판정이 없는 기사만 classify(mode C, 스레드) → save_verdicts
스케줄러만, 수집 뒤
 → NewsHotInteractor: HF Daily Papers·Hacker News 반응 수치 → 새 글 저장 + hot_* 칸 갱신
 → NewsSummarizeInteractor: 핫한 글 먼저, 그다음 AI 섹션, 경제 순으로 NEWS_SUMMARY_BATCH 건
     └ video 묶음: 자막(youtube-transcript-api, ko→en) → 핵심 인사이트 3~5줄("· ", summary_ko). 자막이 없으면 설명글 요약
수집·요약 뒤 (NEWS_DIGEST_* 세 값이 있을 때, 한국 시각 7시 이후 하루 1통)
 → NewsDigestInteractor: 어제 AI 글(논문은 화제 수치 있는 것만) → 7.8B 분류·학습 가치 → tech 를 가치 순으로 10건 이내 → Gmail SMTP
     └ video 는 분류하지 않고 인사이트가 있는 어제 영상 최신 5건을 '영상·팟캐스트' 칸에(기술 소식이 없어도 영상이 있으면 보냄)
GET /sections · /hot · /topics · /topics/{id}/articles · /latest · /search → 배지 = llm 판정이 있으면 llm, 없으면 rules
```

## ERD (alembic `20261105_0001` ~ `20261105_0004`)

| 테이블 | 열 | 비고 |
|---|---|---|
| `news_topics` | id · query(UQ) · label · **section** · is_public · active · created_at | 운영자 검색어 = 탭 |
| `news_articles` | id · canonical_url(UQ) · link · source_domain · source_name · title · summary · body · author · origin(search/feed) · **section · feed_group** · published_at · sort_at · fetched_at · title_ko · summary_ko · ko_model · ko_at · ko_tries · hot_source · hot_score · hot_label · hot_at | body 는 판정 범위 묶음에서 RSS 가 준 본문만, 내보내지 않음. ix(section, sort_at) |
| `news_topic_articles` | topic_id(FK, PK) · article_id(FK, PK) · relevance · matched_at | |
| `news_verdicts` | id · article_id(FK) · layer(rules/llm) · harness_version · verdict(normal/pending/ai) · badge · reasons_ko(JSONB) · signals(JSONB) · created_at | UQ(article_id, layer) |

## API (`/api/v1/news`)

| 메서드 | 경로 | 인증 |
|---|---|---|
| GET | `/sections` | 없음 — 섹션·묶음·피드 이름 |
| GET | `/hot?limit=3` | 없음 — 오늘의 핫한 소식(논문·커뮤니티 따로) |
| GET | `/topics?section=` | 없음 |
| GET | `/topics/{id}/articles?limit=&before=` | 없음 (비공개·꺼진 탭은 404) |
| GET | `/latest?section=ai&group=&limit=&before=` | 없음 (section 기본 ai, 다른 섹션 묶음은 400) |
| GET | `/search?q=&section=ai&limit=&before=` | 없음 (q 1~50자, 단어 5개까지, 제목·요약에 모두 포함) |
| GET·POST | `/admin/topics` (POST 에 `section`) | require_admin |
| PATCH·DELETE | `/admin/topics/{id}` | require_admin |
| POST | `/admin/collect` | require_admin |

## 환경 변수

`ENABLE_NEWS_SCHEDULER` · `NEWS_COLLECT_INTERVAL_SECONDS`(최소 300) · `NAVER_SEARCH_CLIENT_ID` · `NAVER_SEARCH_CLIENT_SECRET` ·
`NAVER_SEARCH_API_URL`(비우면 개발자센터, `apigw.ntruss.com` 이면 API HUB 헤더). 키가 없어도 RSS 48곳과 검색어 탭(RSS 매칭)은 돈다 — 키는 경제 탭의 뉴스 검색에만 쓴다.

## 실측 (11-05, 로컬 SQLite, 네이버 키 없음)

- 피드 36곳 전부 응답, 첫 주기 1,564건(AI 947 · 경제 617) 37.8초, 두 번째 주기 새 글 2건. (이 실측 뒤 날짜 없는 한겨레 경제 30건 피드를 빼고 11-06 TLDR AI 를 더해 지금도 36곳)
- 판정 717건(국내 AI 매체 100 · 경제 언론 617) 전부 normal, 판정 범위 밖 847건. 본문 저장은 경제 언론 49건(조선비즈)뿐.
- 검색어 탭(RSS 매칭): "mixture of experts" 17건 · "agent" 100건 이상 · "금리"(경제) 8건. `/search` "transformer"(ai) 41건 · "환율"(경제) 10건.

## 화면 (2단계, 11-05)

`suvis/app/news` — 서버 컴포넌트(`lib/news-api.ts` 로 이 API 를 부름). 섹션 전환·검색·묶음 탭·주제 탭·배지(누르면 이유)·"AI 배지 글 숨기기"·더 보기(`sort_at`).
`suvis/next.config.mjs` rewrites 가 `news.suvisdev.cloud` 의 `/` 를 `/news` 로 보낸다. `suvisdev.cloud/news` 도 같은 화면. 허브 타일 `AI 소식`(`lib/apps-catalog.ts`, 아이콘 `public/news-icon.svg`).
**도메인 연결은 사용자 콘솔 작업**: Vercel `suvis` 프로젝트 Domains 에 `news.suvisdev.cloud`, Cloudflare DNS `news` CNAME → `cname.vercel-dns.com`(Vercel 안내값 우선).

## 한국어 제목·요약 (11-05, alembic `20261105_0003`)

- 노트북 올라마 **EXAONE 3.5 7.8B**(`adapter/outbound/llm/ollama_ko_summarizer.py`)가 영어 글 제목을 옮기고 모든 글을 2~3문장으로 요약 → `news_articles.title_ko·summary_ko`.
  한국어 글은 원제 그대로(`domain/ko_summary.py`). 출력 검사에 걸리면 `ko_tries` 를 세고 3번이면 그만. 모델 서버가 안 되면 그 주기는 멈춘다(실패로 세지 않음).
- 스케줄러가 수집 뒤 `NEWS_SUMMARY_BATCH`(기본 80)건까지 — **AI 섹션 먼저**, 최신순. 화면은 한국어 제목(작게 원제)·'AI 요약' 표시. `/search` 는 한국어 제목·요약도 찾는다.
- 주소는 노트북 올라마 직접(`NEWS_SUMMARY_OLLAMA_URL` → `PORTFOLIO_LLM_OLLAMA_URL` → `OLLAMA_BASE_URL`). 중계기를 거치면 노트북이 죽었을 때 집컴 CPU 에 7.8B 를 올린다.
- 11-05 실측(RTX 4060): 글당 2.4~3.8초(첫 글 7.5초), 실제 코드 흐름 27건 실패 0. 2.4B 는 영어 제목을 옮기지 않아 쓰지 않음.
  첫 지시문은 "왜 중요한지"를 시켜 원문에 없는 평가("중요한 발전")가 붙어서 "원문에 없는 평가 금지"로 바꿈. 가끔 이름을 옮긴다(PolicyIK → 정책IK).
- 11-06 이름 망가짐: "원문 그대로 둔다"만으로는 'Claude Opus 5'→"클레어 오퍼스 5", 'Kimi K3.1 Pro'→"김미 프로"가 나왔다(제목 16건 중 3건). 음역 금지와 예시를 넣어 같은 16건에서 0건, 실제 핫한 글 49건에서 1건('OpenAI'→"오픈에이아이"). 없어지지는 않는다.
- **내용 없는 글은 요약하지 않는다**(`domain/feed_text.py`). HN RSS 요약 칸은 "Article URL … Points …", Reddit 링크 글은 "submitted by … [link] [comments]" 뿐이라 모델이 제목만 보고 지어냈다('LLM Voice'→"음성 표현 기술"). 껍데기를 걷어 낸 뒤 40자 미만이면 제목만 옮기고 `summary_ko=""`(끝난 글, 다시 시도 안 함)로 둔다. `is_korean` 제목이면 모델을 부르지 않는다. 지난 글은 alembic `0004` 가 정리했다.

## 용어 정리 (11-06, `domain/glossary.py` + `glossary.json`)

- 글의 제목·요약에 나오는 전문 용어를 **고정 사전**에서 찾아 `terms` 로 내보낸다(글당 최대 4개, 먼저 나온 순). 읽을 때 계산해 DB·GPU 를 쓰지 않고, 사전을 고치면 지난 글에도 바로 반영된다.
- 모델로 만들지 않는다. 11-06 EXAONE 7.8B 시험: 글당 15초(요약만 3초), '역기구학'을 정기구학 뜻으로, 'MiMo V2.6'을 통신 기술 MIMO 로 설명, '하락'·'마감' 같은 흔한 말을 고름.
- 찾는 규칙: 대문자 약어는 대소문자까지 일치, 그 밖의 영문은 단어 경계 필수, 한글은 포함이면 일치, 섹션이 맞는 글에서만. 영어 `attention`·`alignment` 처럼 일상 뜻이 있는 말은 기술 용어 꼴만 넣는다.
- 11-06 실측(운영 글 묶음별 최대 100건): 논문 64% · 커뮤니티 55% · 해설 54% · 릴리스 50% · 연구소 46% · 국내 AI 매체 25% · 경제 언론 21% 에 용어가 잡힘(사전 98개, 오탐 손질 전 수치). 사전에 없는 새 용어는 안 나온다 — `glossary.json` 에 한 줄 더하면 된다.
- 화면: 넓은 화면은 글 오른쪽 칸(17rem), 좁은 화면은 글 아래.

## 오늘의 핫한 소식 (11-06, `domain/hot.py`, `adapter/outbound/http/hot_sources.py`, alembic `20261105_0004`)

- **화제 정도는 모델이 판단하지 않고 사람들의 반응 수치로 정한다.** 논문은 Hugging Face Daily Papers 추천 수(오늘·어제, 상위 30), 커뮤니티는 Hacker News 점수(Algolia API, 48시간·100점 초과·AI 제목만, 상위 30). 키 필요 없음. 단위가 달라 합치지 않고 따로 순위를 매긴다.
- 수집 주기마다 `news_articles.hot_*` 를 덮어쓴다(누적 아님). 새 글은 기사로 저장(`paper`·`community` 묶음, 판정 안 함), arXiv RSS 와 주소가 같은 논문은 한 글로 합쳐진다. 요약 순서에서 핫한 글이 먼저다. `hot_at` 이 12시간(`HOT_WINDOW_HOURS`) 지난 글은 안 보인다 — 노트북이 한나절 넘게 꺼지면 칸이 비고, 화면은 칸을 통째로 뺀다.
- 화면은 AI 섹션 첫 화면에만(검색·탭·묶음·이전 글에는 없음), 출처별 3건. 수치 표시는 이 칸에서만.
- 한계: HN 링크 글은 원문을 가져오지 않으므로 요약이 없고 **제목 번역과 수치만** 나온다. 11-06 실측 HN 19건 중 15건. 요약이 있는 건 작성자가 직접 쓴 글(Ask HN 등)뿐. HF 논문은 초록을 요약한다.
- 11-06 실측(실제 API·로컬 EXAONE): HF 30건·HN 19건 오류 0, 요약 60건 176초(글당 2.9초) 실패 0.

## 영상·팟캐스트 인사이트 (12-17, 12-09 사용자 요청)

- **자막은 저장·노출하지 않는다.** 요약 모델에만 넘기고 만든 인사이트만 `summary_ko` 에 둔다(아침 메일 풀이가 원문 페이지를 읽는 것과 같은 원칙). DB 칸 추가 없음.
- 자막 어댑터 `adapter/outbound/http/youtube_transcript.py`: 스레드에서 30초 제한, 실패(자막 없음·IP 막힘·네트워크)는 로그 한 줄 + 설명글 요약으로 대신.
- 긴 자막은 2,500단어 조각마다 메모 → 한 번 더 불러 3~5줄로 합친다. 앞 6조각(약 15,000단어)까지만 읽는다(`domain/ko_summary.py` `MAX_CHUNKS`).
- 화면은 묶음 탭에 자동으로 생기고, 인사이트 줄바꿈은 카드 요약에 `whitespace-pre-line` 으로 보인다.

## 남은 단계 (newsdesk `docs/구현가이드.md` §7)

3 방문자 검색 캐시·상한 · 4 올라마 2차 판정(llm 층).
본문 30일 보관 정리, 같은 소식 묶음 표시도 아직이다.
6 정답셋·평가는 아침 메일용으로 12-16 추가했다(`apps/news/_docs/digest_gold.jsonl`, `scripts/eval_news_gold.py`). 일부 라벨은 확인 대기다.
