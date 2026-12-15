from __future__ import annotations

import logging
import os
from typing import Any

from fastapi import APIRouter, Header, HTTPException, Response
from fastapi.responses import RedirectResponse

from auth.google_mobile_verifier import GoogleTokenInvalid
from auth.kakao_mobile_verifier import KakaoTokenInvalid
from auth.mobile_refresh_store import MobileTokenInvalid
from auth.oauth_adapters import OAuthError
from auth.refresh_store import RefreshSuperseded, ReuseDetected
from auth.repository import EmailAlreadyExists, UsernameAlreadyExists
from auth.schemas import (
    GoogleMobileLoginRequest,
    KakaoMobileLoginRequest,
    KakaoMobileTokenResponse,
    LoginRequest,
    MobileEmailRequest,
    OAuthExchangeRequest,
    RefreshRequest,
    SessionSubjectResponse,
    SignupRequest,
    TokenResponse,
)
from auth.security import JwtAdapter
from auth.services import (
    AuthService,
    InvalidCredentials,
    OAuthIdentityNotLinked,
    OAuthStateInvalid,
)

router = APIRouter()
logger = logging.getLogger(__name__)

_service = AuthService()
_issuer = JwtAdapter()
_FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:3000")

_DEFAULT_RETURN_TO = "/test-auth-login/result"
# return_to는 로그인 시작 시점에 쿼리로 들어오는 사용자 입력이라 오픈 리다이렉트로
# 악용될 수 있다 — 알려진 프리픽스만 화이트리스트로 허용하고, 그 외는 실패를
# 알리지 않고(공격 시도 티 내지 않기 위해) 조용히 기본값으로 폴백한다.
_ALLOWED_RETURN_TO_PREFIXES = ("/mova", "/titanic", "/gildle", "/test-auth-login/result")


def _sanitize_return_to(value: str | None) -> str:
    if not value or not value.startswith("/") or value.startswith("//"):
        return _DEFAULT_RETURN_TO
    if not any(value == p or value.startswith(f"{p}/") for p in _ALLOWED_RETURN_TO_PREFIXES):
        return _DEFAULT_RETURN_TO
    return value


@router.post("/auth/login", response_model=TokenResponse)
async def login(body: LoginRequest) -> TokenResponse:
    try:
        return await _service.login_with_password(body.username, body.password, body.aud)
    except InvalidCredentials as e:
        raise HTTPException(status_code=401, detail=str(e)) from e


@router.post("/auth/signup", response_model=TokenResponse, status_code=201)
async def signup(body: SignupRequest) -> TokenResponse:
    try:
        return await _service.signup(body.email, body.password, body.username, body.aud)
    except (EmailAlreadyExists, UsernameAlreadyExists) as e:
        raise HTTPException(status_code=409, detail=str(e)) from e


@router.post("/auth/logout", status_code=204)
async def logout(body: RefreshRequest) -> None:
    await _service.logout(body.refresh_token)


@router.post("/auth/refresh", response_model=TokenResponse)
async def refresh(body: RefreshRequest) -> TokenResponse:
    try:
        return await _service.refresh(body.refresh_token)
    except RefreshSuperseded as e:
        # 늦은 중복 요청 — 계열은 살아 있다. 401(쿠키 삭제)과 구분해 클라이언트가 현재 쿠키로 재시도.
        raise HTTPException(status_code=409, detail="refresh_superseded") from e
    except ReuseDetected as e:
        raise HTTPException(status_code=401, detail=str(e)) from e


@router.post("/auth/session/subject", response_model=SessionSubjectResponse)
async def session_subject(body: RefreshRequest) -> SessionSubjectResponse:
    # 회전하지 않고 "이 refresh가 살아 있는 세션의 것인가, 누구인가"만 답한다 — 방문 기록 BFF가 access가 만료된
    # 회원의 행동을 그 순간의 계정에 붙일 때 쓴다. 토큰을 가진 사람만 자기 sub를 알 수 있다.
    sub = await _service.session_subject(body.refresh_token)
    if sub is None:
        raise HTTPException(status_code=401, detail="invalid_session")
    return SessionSubjectResponse(sub=sub)


@router.get("/auth/login/{provider}")
async def start_oauth_login(
    provider: str, aud: str, return_to: str | None = None
) -> RedirectResponse:
    try:
        url = _service.start_oauth_login(provider, aud, _sanitize_return_to(return_to))
    except OAuthError as e:
        raise HTTPException(status_code=e.status_code, detail=str(e)) from e
    return RedirectResponse(url=url, status_code=302)


@router.get("/auth/callback/{provider}")
async def oauth_callback(provider: str, code: str, state: str | None = None) -> RedirectResponse:
    """토큰을 URL에 직접 싣지 않고 1회용 handoff code만 실어 프론트로 리다이렉트한다
    (viewer의 oauth_router.py와 동일한 패턴). 프론트는 POST /auth/exchange로 code를
    실제 토큰과 맞바꾼다.

    리다이렉트 목적지는 로그인 시작 시점에 저장해둔 return_to(이미 화이트리스트
    검증됨) — 없으면 기본값(/test-auth-login/result)."""
    try:
        token_response, return_to = await _service.handle_oauth_callback(provider, code, state)
    except OAuthStateInvalid as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except OAuthIdentityNotLinked as e:
        raise HTTPException(status_code=409, detail=str(e)) from e
    except OAuthError as e:
        raise HTTPException(status_code=e.status_code, detail=str(e)) from e

    handoff_code = _service.create_oauth_handoff(token_response)
    destination = return_to or _DEFAULT_RETURN_TO
    return RedirectResponse(
        url=f"{_FRONTEND_URL}{destination}?code={handoff_code}",
        status_code=302,
    )


@router.post("/auth/exchange", response_model=TokenResponse)
async def oauth_exchange(body: OAuthExchangeRequest) -> TokenResponse:
    token_response = await _service.exchange_handoff(body.code)
    if token_response is None:
        raise HTTPException(status_code=404, detail="handoff code가 없거나 만료되었습니다.")
    return token_response


@router.post("/auth/kakao/mobile", response_model=KakaoMobileTokenResponse)
async def kakao_mobile_login(body: KakaoMobileLoginRequest) -> KakaoMobileTokenResponse:
    """susu(Flutter) 전용 — 클라는 access_token만 보낸다(me() 호출 금지, 검증은 여기서만)."""
    try:
        return await _service.login_with_kakao_mobile(body.access_token)
    except KakaoTokenInvalid as e:
        raise HTTPException(status_code=401, detail=str(e)) from e


@router.post("/auth/google/mobile", response_model=KakaoMobileTokenResponse)
async def google_mobile_login(body: GoogleMobileLoginRequest) -> KakaoMobileTokenResponse:
    """길들 앱 구글 로그인 — 클라는 id_token만 보낸다. 같은 이메일 계정이 있으면 409."""
    try:
        return await _service.login_with_google_mobile(body.id_token)
    except GoogleTokenInvalid as e:
        raise HTTPException(status_code=401, detail=str(e)) from e
    except EmailAlreadyExists as e:
        raise HTTPException(status_code=409, detail=str(e)) from e


@router.post("/auth/mobile/signup", response_model=KakaoMobileTokenResponse, status_code=201)
async def mobile_signup(body: MobileEmailRequest) -> KakaoMobileTokenResponse:
    """길들 앱 이메일 회원가입 — 이메일·비밀번호만 받고, 가입 즉시 로그인 상태로."""
    try:
        return await _service.mobile_signup(body.email, body.password)
    except EmailAlreadyExists as e:
        raise HTTPException(status_code=409, detail=str(e)) from e


@router.post("/auth/mobile/login", response_model=KakaoMobileTokenResponse)
async def mobile_email_login(body: MobileEmailRequest) -> KakaoMobileTokenResponse:
    try:
        return await _service.mobile_email_login(body.email, body.password)
    except InvalidCredentials as e:
        raise HTTPException(status_code=401, detail=str(e)) from e


@router.delete("/auth/mobile/account", status_code=204)
async def delete_mobile_account(authorization: str | None = Header(default=None)) -> Response:
    """길들 앱 회원 탈퇴(Google Play 계정 삭제 정책). 앱은 먼저 gildle 데이터를 지운다."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="인증이 필요합니다.")
    try:
        await _service.delete_mobile_account(authorization.removeprefix("Bearer ").strip())
    except InvalidCredentials as e:
        raise HTTPException(status_code=401, detail=str(e)) from e
    return Response(status_code=204)


@router.post("/auth/mobile/refresh", response_model=TokenResponse)
async def mobile_refresh(body: RefreshRequest) -> TokenResponse:
    try:
        return await _service.mobile_refresh(body.refresh_token)
    except MobileTokenInvalid as e:
        raise HTTPException(status_code=401, detail=str(e)) from e


@router.post("/auth/mobile/logout", status_code=204)
async def mobile_logout(body: RefreshRequest) -> None:
    await _service.mobile_logout(body.refresh_token)


@router.get("/.well-known/jwks.json")
async def jwks() -> dict[str, Any]:
    return _issuer.build_jwks()
