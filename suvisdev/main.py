import asyncio
import base64
import hashlib
import hmac
import logging
import os
import secrets
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

logging.basicConfig(level=logging.INFO, format="%(levelname)s:\t%(message)s", force=True)
# httpx는 INFO로 요청 URL 전체를 찍는다 — TMDB·KOFIC 키가 쿼리에 있어 운영 로그에 남았다(12-15 점검).
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from pydantic import BaseModel, Field
from sqlalchemy import text
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response as StarletteResponse

_BACKEND_ROOT = Path(__file__).resolve().parent
_APPS_ROOT = _BACKEND_ROOT / "apps"
for _p in (_BACKEND_ROOT, _APPS_ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from shared.health import health_response, ollama_up, redis_ping
from shared.security.body_limit import BodySizeLimitMiddleware
from shared.security.web_headers import SecurityHeadersMiddleware, allowed_origins
from shared.sentry_drill import SentryDrillMiddleware
from shared.sentry_setup import init_sentry

from analytics.adapter.inbound.api import analytics_router
from core.matrix.grid_oracle_database_manager import (
    create_tables,
    dispose_engine,
    get_mova_session_factory,
    get_session_factory,
    verify_connection,
)
from core.matrix.vauly_keymaker_secret_manager import get_keymaker
from mova.adapter.inbound.api import mova_router
from mova.adapter.outbound.llm.gemini_client import gemini_reply
from mova.app.ports.output.llm_errors import LLMError
from news.adapter.inbound.api import news_router_root
from ontology.adapter.inbound.api import ontology_router
from portfolio.adapter.inbound.api import portfolio_router
from reports.adapter.inbound.api import reports_router
from viewer.adapter.inbound.api import viewer_router
from viewer.adapter.outbound.orm.user_orm import seed_viewer_if_empty
from viewer.adapter.outbound.pg.maintenance_pg_repository import (
    load_maintenance,
    maintenance_service_for,
)

keymaker = get_keymaker()
# .env를 읽은 뒤, FastAPI 앱을 만들기 전에 켠다(SDK가 Starlette·FastAPI에 붙는 시점).
init_sentry()

# 집(GPU/EXAONE) vs EC2(GPU 없음, Gemini)처럼 배포 환경이 갈릴 때, mova의
# 부팅 자동 작업(TMDB 시드·랭킹/KOFIC 스케줄러 — 전부 Ollama/GPU 의존)만
# 코드 변경 없이 끄고 켤 수 있게 하는 플래그. 기본값 true — 안 넣으면 기존
# 동작(집 환경) 그대로 유지.
_ENABLE_MOVA_STARTUP = os.getenv("ENABLE_MOVA_STARTUP", "true").strip().lower() not in (
    "false",
    "0",
    "no",
)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, description="??? ???")
    model: Literal["flash", "flash15", "pro"] | None = Field(
        default=None,
        description="Gemini ?? ? (??? ? .env ???)",
    )


class ChatResponse(BaseModel):
    reply: str
    refined_query: str | None = None
    keywords: list[str] = Field(default_factory=list)


@asynccontextmanager
async def lifespan(app: FastAPI):
    from core.matrix.grid_oracle_database_manager import reload_env

    reload_env()
    try:
        ok, err = await verify_connection()
        if ok:
            try:
                await create_tables()
                await seed_viewer_if_empty()
                if _ENABLE_MOVA_STARTUP:
                    try:
                        from mova.dependencies.import_provider import seed_catalog_if_sparse

                        seed_result = await seed_catalog_if_sparse()
                        if seed_result and seed_result.imported:
                            logger.info(
                                "[main] TMDB 카탈로그 시드 — imported=%s rankings=%s",
                                seed_result.imported,
                                seed_result.rankings_updated,
                            )
                    except Exception as tmdb_err:
                        logger.warning("[main] TMDB 카탈로그 시드 실패: %s", tmdb_err)
                    try:
                        from mova.adapter.inbound.scheduler.market_rankings_scheduler import (
                            run_chat_trend_scheduler,
                        )

                        app.state.rankings_scheduler = asyncio.create_task(
                            run_chat_trend_scheduler()
                        )
                        logger.info("[main] chat_trend 랭킹 스케줄러 시작 (6시간 주기)")
                    except Exception as sched_err:
                        logger.warning("[main] 랭킹 스케줄러 시작 실패: %s", sched_err)
                    try:
                        from mova.adapter.inbound.scheduler.kofic_import_scheduler import (
                            run_kofic_import_scheduler,
                        )

                        app.state.kofic_scheduler = asyncio.create_task(
                            run_kofic_import_scheduler()
                        )
                        logger.info("[main] KOFIC 박스오피스 자동 수입 스케줄러 시작 (24시간 주기)")
                    except Exception as kofic_sched_err:
                        logger.warning("[main] KOFIC 수입 스케줄러 시작 실패: %s", kofic_sched_err)
                    try:
                        from mova.adapter.inbound.scheduler.editor_reviews_scheduler import (
                            run_editor_reviews_scheduler,
                        )

                        app.state.editor_reviews_scheduler = asyncio.create_task(
                            run_editor_reviews_scheduler()
                        )
                        logger.info("[main] 에디터 리뷰 자동 생성 스케줄러 시작 (24시간 주기)")
                    except Exception as editor_sched_err:
                        logger.warning(
                            "[main] 에디터 리뷰 스케줄러 시작 실패: %s", editor_sched_err
                        )
                    try:
                        from mova.adapter.inbound.scheduler.review_sentiment_scheduler import (
                            run_sentiment_scheduler,
                        )

                        app.state.sentiment_scheduler = asyncio.create_task(
                            run_sentiment_scheduler()
                        )
                        logger.info("[main] 리뷰 감정분석 스케줄러 시작 (24시간 주기)")
                    except Exception as sentiment_sched_err:
                        logger.warning(
                            "[main] 감정분석 스케줄러 시작 실패: %s", sentiment_sched_err
                        )
                else:
                    logger.info(
                        "[main] ENABLE_MOVA_STARTUP=false — mova 부팅 작업"
                        "(TMDB 시드·랭킹/KOFIC 스케줄러) 비활성화됨"
                    )
                # news 수집은 mova 와 따로 켠다 — 노트북에서만 ENABLE_NEWS_SCHEDULER=true (기본 꺼짐)
                from news.adapter.inbound.scheduler.news_collect_scheduler import (
                    news_scheduler_enabled,
                    run_news_collect_scheduler,
                )

                if news_scheduler_enabled():
                    from mova.dependencies.market_chat_provider import warm_chat_understanding

                    app.state.news_scheduler = asyncio.create_task(
                        run_news_collect_scheduler(after_cycle=warm_chat_understanding)
                    )
                    logger.info(
                        "[main] 뉴스 수집 스케줄러 시작 (NEWS_COLLECT_INTERVAL_SECONDS 주기)"
                    )
            except Exception as e:
                logger.error(
                    "DB ???/?? ??? ?? ? DB ?? API? 503 ??: %s",
                    e,
                )
                await dispose_engine()
        else:
            logger.warning(
                "DB ?? ?? ? Mova/Viewer DB API ???. suvisdev/.env DATABASE_URL ??: %s",
                err,
            )
        # 방문자 사건 90일 정리(2026-12-08) — 하루 한 번 DELETE 1건이라 어느 서버에서나 켠다. 기동 때 DB 확인이
        # 실패해도 띄운다(루프가 10분마다 다시 시도) — 안 그러면 DB가 돌아와도 재시작 전까지 지우지 않는다.
        from analytics.adapter.inbound.scheduler.visitor_event_purge_scheduler import (
            run_visitor_event_purge_scheduler,
        )

        app.state.visitor_event_purge_scheduler = asyncio.create_task(
            run_visitor_event_purge_scheduler()
        )
        # exaone3.5:7.8b 기동 워밍업은 두지 않는다(2026-09-17) — 노트북 8GB에서 7.8B가
        # 상주하면 lora-server 옆의 bge-m3·라우터 2.4B가 밀려 채팅마다 재로드(최대 9s)된다.
        # 7.8B는 PDF 요약 요청 때만 올렸다가 즉시 내린다(pdf_loader_ollama_summarizer).
        yield
    finally:
        scheduler_task = getattr(app.state, "rankings_scheduler", None)
        if scheduler_task is not None:
            scheduler_task.cancel()
            try:
                await scheduler_task
            except asyncio.CancelledError:
                pass
        kofic_scheduler_task = getattr(app.state, "kofic_scheduler", None)
        if kofic_scheduler_task is not None:
            kofic_scheduler_task.cancel()
            try:
                await kofic_scheduler_task
            except asyncio.CancelledError:
                pass
        sentiment_task = getattr(app.state, "sentiment_scheduler", None)
        if sentiment_task is not None:
            sentiment_task.cancel()
            try:
                await sentiment_task
            except asyncio.CancelledError:
                pass
        editor_reviews_task = getattr(app.state, "editor_reviews_scheduler", None)
        if editor_reviews_task is not None:
            editor_reviews_task.cancel()
            try:
                await editor_reviews_task
            except asyncio.CancelledError:
                pass
        news_task = getattr(app.state, "news_scheduler", None)
        if news_task is not None:
            news_task.cancel()
            try:
                await news_task
            except asyncio.CancelledError:
                pass
        purge_task = getattr(app.state, "visitor_event_purge_scheduler", None)
        if purge_task is not None:
            purge_task.cancel()
            try:
                await purge_task
            except asyncio.CancelledError:
                pass
        await dispose_engine()


_LOGIN_HTML = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Suvisdev API</title>
<style>
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
body{min-height:100vh;background:#0d0f14;display:flex;align-items:center;justify-content:center;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;padding:1rem}
.card{width:100%;max-width:400px;background:#161a24;border:1px solid #252b3b;border-radius:24px;padding:2.5rem}
.brand{margin-bottom:2rem}
.brand-row{display:flex;align-items:center;gap:.5rem}
.brand-name{font-size:1.25rem;font-weight:700;color:#e8e8e8;letter-spacing:-.02em}
.badge{font-size:.65rem;font-family:'SF Mono','Fira Code',monospace;font-weight:600;background:#f0dc3a1a;color:#f0dc3a;border:1px solid #f0dc3a44;border-radius:6px;padding:2px 7px;letter-spacing:.05em;text-transform:uppercase}
.brand-desc{margin-top:.375rem;font-size:.8125rem;color:#6b7280}
.error{margin-bottom:1rem;padding:.625rem 1rem;background:#7f1d1d22;border:1px solid #7f1d1d55;border-radius:10px;font-size:.8125rem;color:#f87171}
.oauth{display:flex;flex-direction:column;gap:.625rem;margin-bottom:1.25rem}
.oauth-btn{display:flex;align-items:center;justify-content:center;gap:.625rem;width:100%;padding:.75rem;border-radius:14px;font-size:.875rem;font-weight:600;cursor:pointer;border:1px solid transparent;transition:filter .15s;letter-spacing:-.01em}
.oauth-btn:hover{filter:brightness(1.06)}
.oauth-btn svg{flex-shrink:0}
.oauth-google{background:#1a1f2e;border-color:#252b3b;color:#e8e8e8}
.oauth-naver{background:#03C75A;color:#fff}
.oauth-kakao{background:#FEE500;color:#191919}
.oauth-note{margin:-.25rem 0 1.25rem;text-align:center;font-size:.75rem;color:#6b7280;min-height:1em}
.divider{display:flex;align-items:center;gap:.75rem;margin-bottom:1.25rem}
.divider .line{flex:1;height:1px;background:#252b3b}
.divider span{font-size:.75rem;color:#4b5563}
.group{margin-bottom:1rem}
label{display:block;font-size:.7rem;font-weight:600;color:#9ca3af;margin-bottom:.375rem;letter-spacing:.06em;text-transform:uppercase}
input[type=text],input[type=password]{width:100%;background:#1a1f2e;border:1px solid #252b3b;border-radius:12px;padding:.75rem 1rem;color:#e8e8e8;font-size:.9375rem;outline:none;transition:border-color .15s}
input:focus{border-color:#f0dc3a66}
input::placeholder{color:#374151}
.btn{display:block;width:100%;margin-top:1.5rem;padding:.875rem;background:#f0dc3a;color:#0d0f14;font-size:.9375rem;font-weight:700;border:none;border-radius:14px;cursor:pointer;transition:background .15s;letter-spacing:-.01em}
.btn:hover{background:#e8d020}
.btn:active{background:#d4bc00}
.footer{margin-top:2rem;padding-top:1.25rem;border-top:1px solid #1e2333;display:flex;align-items:center;justify-content:center;gap:.375rem;font-size:.75rem;color:#374151}
.dot{width:6px;height:6px;background:#22c55e;border-radius:50%;flex-shrink:0}
</style>
</head>
<body>
<div class="card">
  <div class="brand">
    <div class="brand-row">
      <span class="brand-name">suvisdev</span>
      <span class="badge">API</span>
    </div>
    <p class="brand-desc">개발자 전용 대시보드입니다.</p>
  </div>
  __ERROR__
  <div class="oauth">
    <button type="button" class="oauth-btn oauth-google" data-provider="Google">
      <svg width="16" height="16" viewBox="0 0 20 20"><path fill="#4285F4" d="M19.6 10.23c0-.68-.06-1.33-.17-1.96H10v3.71h5.38a4.6 4.6 0 0 1-2 3.02v2.5h3.23c1.89-1.74 2.99-4.3 2.99-7.27Z"/><path fill="#34A853" d="M10 20c2.7 0 4.96-.89 6.61-2.42l-3.23-2.5c-.9.6-2.04.96-3.38.96-2.6 0-4.8-1.76-5.59-4.12H1.07v2.59A10 10 0 0 0 10 20Z"/><path fill="#FBBC05" d="M4.41 11.92a5.99 5.99 0 0 1 0-3.84V5.49H1.07a10 10 0 0 0 0 9.02l3.34-2.59Z"/><path fill="#EA4335" d="M10 3.96c1.47 0 2.79.5 3.83 1.5l2.87-2.87A9.55 9.55 0 0 0 10 0 10 10 0 0 0 1.07 5.49l3.34 2.59C5.2 5.72 7.4 3.96 10 3.96Z"/></svg>
      Google로 계속하기
    </button>
    <button type="button" class="oauth-btn oauth-naver" data-provider="네이버">
      <svg width="14" height="14" viewBox="0 0 20 20"><path fill="#fff" d="M11.6 10.6 8.1 5.3H5.3v9.4h3.1v-5.3l3.5 5.3h2.8V5.3h-3.1z"/></svg>
      네이버로 계속하기
    </button>
    <button type="button" class="oauth-btn oauth-kakao" data-provider="카카오">
      <svg width="16" height="16" viewBox="0 0 20 20"><path fill="#191919" d="M10 2.5c-4.42 0-8 2.79-8 6.24 0 2.2 1.46 4.14 3.66 5.25-.16.58-.58 2.1-.66 2.43-.1.4.15.4.31.29.13-.09 2.06-1.39 2.9-1.96.58.08 1.17.13 1.79.13 4.42 0 8-2.8 8-6.24s-3.58-6.14-8-6.14Z"/></svg>
      카카오로 계속하기
    </button>
  </div>
  <p class="oauth-note" id="oauth-note"></p>
  <div class="divider"><span class="line"></span><span>또는</span><span class="line"></span></div>
  <form method="post" action="/api-login">
    <input type="hidden" name="next" value="__NEXT__">
    <div class="group">
      <label for="u">아이디</label>
      <input type="text" id="u" name="username" placeholder="username" autocomplete="username" autofocus>
    </div>
    <div class="group">
      <label for="p">비밀번호</label>
      <input type="password" id="p" name="password" placeholder="••••••••" autocomplete="current-password">
    </div>
    <button type="submit" class="btn">로그인</button>
  </form>
  <div class="footer">
    <span class="dot"></span>
    <span>api.suvisdev.cloud</span>
  </div>
</div>
<script>
document.querySelectorAll(".oauth-btn").forEach(function (btn) {
  btn.addEventListener("click", function () {
    document.getElementById("oauth-note").textContent = btn.dataset.provider + " 로그인은 준비 중입니다.";
  });
});
</script>
</body>
</html>"""


def _render_login(next_path: str, error: bool = False) -> str:
    safe = next_path if next_path.startswith("/") and not next_path.startswith("//") else "/docs"
    err = '<div class="error">아이디 또는 비밀번호가 올바르지 않습니다.</div>' if error else ""
    return _LOGIN_HTML.replace("__NEXT__", safe).replace("__ERROR__", err)


def _api_auth_token(username: str, password: str) -> str:
    """/docs 로그인 쿠키 값 — 아이디·비밀번호를 그대로 담지 않는다(쿠키가 새도 비밀번호는 안 나온다)."""
    return hmac.new(password.encode(), f"api_auth:{username}".encode(), hashlib.sha256).hexdigest()


class _ApiAuthMiddleware(BaseHTTPMiddleware):
    """개발자 대시보드(/docs, /redoc, /openapi.json)만 막는다.

    프론트엔드(suvis)가 실제로 호출하는 mova/viewer/news 등 나머지 API 경로는
    이 게이트와 무관하게 항상 공개 상태여야 한다 — 여기 걸리면 로그인·채팅 등
    실서비스 전체가 막힌다.
    """

    _GATED = {"/docs", "/redoc", "/openapi.json"}
    _BYPASS = {"/api-login", "/api-logout", "/favicon.ico"}
    _COOKIE = "api_auth"

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> StarletteResponse:
        username = os.getenv("API_USERNAME", "")
        password = os.getenv("API_PASSWORD", "")
        if not username or request.url.path not in self._GATED:
            return await call_next(request)
        if request.url.path in self._BYPASS:
            return await call_next(request)
        expected = _api_auth_token(username, password)
        cookie = request.cookies.get(self._COOKIE, "")
        if cookie and secrets.compare_digest(cookie.encode(), expected.encode()):
            return await call_next(request)
        auth = request.headers.get("Authorization", "")
        if auth.startswith("Basic "):
            try:
                decoded = base64.b64decode(auth[6:]).decode("utf-8")
                u, _, p = decoded.partition(":")
                if secrets.compare_digest(u.encode(), username.encode()) and secrets.compare_digest(
                    p.encode(), password.encode()
                ):
                    return await call_next(request)
            except Exception:
                pass
        return RedirectResponse(url=f"/api-login?next={request.url.path}", status_code=302)


app = FastAPI(title="Suvisdev Main Page", lifespan=lifespan)


# mova 점검 모드(관리자 운영 제어 4단계) — 켜진 서비스의 API 를 503 으로 막는다. CORS 보다 먼저
# 등록해 CORS 가 바깥에 오게 한다(503 에도 CORS 헤더가 붙는다). 상태는 10초 캐시, 못 읽으면 막지 않는다.
@app.middleware("http")
async def maintenance_gate(request: Request, call_next):
    service = maintenance_service_for(request.url.path)
    if service is None or request.method == "OPTIONS":
        return await call_next(request)
    if (await load_maintenance()).get(service):
        return JSONResponse(
            {"detail": "점검 중입니다. 잠시 후 다시 이용해 주세요.", "maintenance": service},
            status_code=503,
        )
    return await call_next(request)


# allow_origins=["*"] + allow_credentials=True는 오구성이다(모든 출처에 자격증명
# 허용). 프론트 실제 origin만 화이트리스트로 둔다(auth_main.py와 동일 방식). localhost는 로컬 개발에서만.
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins(os.environ),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(_ApiAuthMiddleware)
app.add_middleware(SecurityHeadersMiddleware)
# 공개 방문 기록은 본문이 1KB 안팎 — 스키마·요청 제한보다 먼저 큰 본문을 끊는다(파드 메모리·CPU 보호)
app.add_middleware(
    BodySizeLimitMiddleware, path_prefixes=("/api/v1/analytics/visitors/",), max_bytes=16 * 1024
)
# Sentry 연결 훈련(12-16, 일회성): 토큰이 있을 때만 붙는다 — 확인 뒤 이 두 줄과 shared/sentry_drill.py를 지운다
if _drill_token := os.getenv("SENTRY_DRILL_TOKEN"):
    app.add_middleware(SentryDrillMiddleware, token=_drill_token)


@app.middleware("http")
async def request_path_logger(request: Request, call_next):
    response = await call_next(request)
    logger.info(
        "%s %s -> %s",
        request.method,
        request.url.path,
        response.status_code,
    )
    return response


app.include_router(mova_router)
app.include_router(viewer_router)
app.include_router(ontology_router, prefix="/api")
app.include_router(portfolio_router)  # /portfolio/chat — 홈 AI 채팅(공개, IP 제한)
app.include_router(analytics_router, prefix="/api/v1")
app.include_router(
    reports_router, prefix="/api/v1"
)  # /api/v1/reports — 다른 프로젝트의 보안 점검·지표(토큰), 어드민 보기
app.include_router(news_router_root, prefix="/api/v1")  # /api/v1/news — news.suvisdev.cloud


@app.get("/api-login", response_class=HTMLResponse, include_in_schema=False)
async def login_page(next: str = "/docs", error: bool = False) -> HTMLResponse:
    return HTMLResponse(_render_login(next, error))


@app.post("/api-login", include_in_schema=False)
async def login_submit(
    username: str = Form(...),
    password: str = Form(...),
    next: str = Form(default="/docs"),
) -> RedirectResponse:
    api_user = os.getenv("API_USERNAME", "")
    api_pass = os.getenv("API_PASSWORD", "")
    safe_next = next if next.startswith("/") and not next.startswith("//") else "/docs"
    if not api_user or (
        secrets.compare_digest(username.encode(), api_user.encode())
        and secrets.compare_digest(password.encode(), api_pass.encode())
    ):
        token = _api_auth_token(username, password)
        resp = RedirectResponse(url=safe_next, status_code=303)
        resp.set_cookie(
            "api_auth", token, max_age=2 * 3600, httponly=True, samesite="strict", path="/"
        )
        return resp
    return RedirectResponse(url=f"/api-login?next={safe_next}&error=1", status_code=303)


@app.get("/api-logout", include_in_schema=False)
async def logout() -> RedirectResponse:
    resp = RedirectResponse(url="/api-login", status_code=303)
    resp.delete_cookie("api_auth", path="/")
    return resp


@app.get("/healthz", include_in_schema=False)
async def healthz() -> JSONResponse:
    """배포 확인용(backend-deploy 외부 응답 확인) — 앱이 떠 있고 DB 에 닿는지만 본다.

    점검 모드(maintenance_gate)와 무관해야 한다. 10-29 판단기가 /mova/search 를 보다가 Mova 점검
    503 을 장애로 읽고 터널을 내려 사이트 전체가 4분 내려갔다.
    """
    try:
        async with get_mova_session_factory()() as session:
            await asyncio.wait_for(session.execute(text("SELECT 1")), timeout=5)
    except Exception as e:
        logger.warning("[healthz] DB 확인 실패: %s", e)
        return JSONResponse({"ok": False}, status_code=503)
    return JSONResponse({"ok": True})


# 바깥 감시(Zabbix)용 — /healthz(배포 확인·ops-agent 터널 판단)와 따로 둔다. 여기는 Ollama 까지 봐서
# 모델 서버만 죽어도 503 이 되므로, 터널을 내리는 판단에 쓰면 안 된다.
# lora-server 는 안 본다: 꺼지면 Gemini 로 넘어가 서비스가 살아 있다(fallback_recommendation_adapter).
async def _mova_db() -> None:
    async with get_mova_session_factory()() as session:
        await session.execute(text("SELECT 1"))


async def _hub_db() -> None:  # 홈 AI 는 허브 색인을 get_db(기본 엔진)로 읽는다
    async with get_session_factory()() as session:
        await session.execute(text("SELECT 1"))


def _redis_url() -> str:
    return os.getenv("REDIS_URL") or "redis://localhost:6379/0"


def _ollama_url() -> str:
    return os.getenv("OLLAMA_BASE_URL") or "http://localhost:11434"


def _embed_url() -> str:  # ollama_embedding_adapter 와 같은 판정
    return os.getenv("OLLAMA_EMBED_URL") or _ollama_url()


@app.get("/health", include_in_schema=False)
async def health() -> JSONResponse:
    """Mova — DB, Redis(채팅 요청 제한), Ollama(질문 이해 + 검색 임베딩)."""
    return await health_response(
        {
            "db": _mova_db,
            "redis": redis_ping(_redis_url()),
            "llm": ollama_up(_ollama_url(), _embed_url()),
        }
    )


@app.get("/portfolio/health", include_in_schema=False)
async def portfolio_health() -> JSONResponse:
    """홈 AI 채팅 — DB(허브 색인), Redis(요청 제한), Ollama(검색 임베딩 + 답변 모델, gemini 모드면 임베딩만)."""
    urls = [_embed_url()]
    if os.getenv("PORTFOLIO_LLM_BACKEND", "exaone").strip().lower() != "gemini":
        urls.append(os.getenv("PORTFOLIO_LLM_OLLAMA_URL", "").strip() or _ollama_url())
    return await health_response(
        {"db": _hub_db, "redis": redis_ping(_redis_url()), "llm": ollama_up(*urls)}
    )


# News 화면(news.suvisdev.cloud)은 기본 DB의 이 네 테이블만 읽는다. Redis·Ollama·네이버·RSS는 수집·요약·메일 때만
# 쓰고, 끊겨도 모아 둔 기사는 그대로 보이므로 넣지 않는다(12-15 사용자).
_NEWS_TABLES = ("news_topics", "news_articles", "news_topic_articles", "news_verdicts")


async def _news_db() -> None:
    probes = ", ".join(f"(SELECT 1 FROM {t} LIMIT 1)" for t in _NEWS_TABLES)
    async with get_session_factory()() as session:
        await session.execute(text(f"SELECT {probes}"))


@app.get("/news/health", include_in_schema=False)
async def news_health() -> JSONResponse:
    """News — 기사 화면이 읽는 DB 테이블에 닿는지만."""
    return await health_response({"db": _news_db})


@app.get("/")
def read_root():
    return {"message": "FAST API ??? ??", "docs": "/docs"}


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    """?? Gemini ?? (?? ?? ? Mova ??? ??)."""
    try:
        text = gemini_reply(req.message, req.model)
    except LLMError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail) from e
    return ChatResponse(reply=text)


if __name__ == "__main__":
    import selectors

    import uvicorn

    config = uvicorn.Config(
        "main:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
        log_level="info",
        access_log=True,
    )
    server = uvicorn.Server(config)
    if sys.platform == "win32":
        with asyncio.Runner(
            loop_factory=lambda: asyncio.SelectorEventLoop(selectors.SelectSelector()),
        ) as runner:
            runner.run(server.serve())
    else:
        asyncio.run(server.serve())
