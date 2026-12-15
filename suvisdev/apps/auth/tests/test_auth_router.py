from __future__ import annotations

import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import jwt as pyjwt
import pytest
from fastapi.testclient import TestClient

_BACKEND_ROOT = Path(__file__).resolve().parents[3]
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

from auth import oauth_handoff_store as oauth_handoff_module
from auth import oauth_state_store as oauth_state_module
from auth import refresh_store as refresh_module
from auth.oauth_adapters import OAuthError, OAuthIdentity
from auth.oauth_handoff_store import OAuthHandoffStore
from auth.oauth_state_store import OAuthStateStore
from auth.rbac import Role
from auth.refresh_store import RefreshTokenStore
from auth.repository import EmailAlreadyExists, User
from auth.security import JwtAdapter
from auth.services import AuthService


class _FakeRedis:
    def __init__(self) -> None:
        self._store: dict[str, str] = {}

    def set(self, key, value, ex=None, nx=False):
        if nx and key in self._store:
            return None
        self._store[key] = value
        return True

    def get(self, key):
        return self._store.get(key)

    def delete(self, key):
        self._store.pop(key, None)


class _FakeUserRepository:
    def __init__(self) -> None:
        self._emails: set[str] = {"existing@example.com"}
        self._next_id = 100
        self.create_user_calls: list[dict] = []
        # refresh 재확인용 — sub → 현재 역할. 테스트가 지우거나 바꿔 탈퇴·권한 회수를 재현한다.
        self.accounts: dict[str, list[Role]] = {"1": [Role.ADMIN], "2": [Role.USER]}

    async def find_by_credentials(self, username, password):
        if username == "admin" and password == "correct-password":
            return User(user_id=1, username="admin", roles=[Role.ADMIN])
        if username == "new-signup-user" and password == "correct-password123":
            return User(user_id=101, username="new-signup-user", roles=[Role.USER])
        return None

    async def find_by_subject(self, sub):
        roles = self.accounts.get(sub)
        return None if roles is None else User(user_id=int(sub), username="", roles=roles)

    async def find_by_oauth_identity(self, provider, provider_user_id):
        if provider == "google" and provider_user_id == "linked-sub":
            return User(user_id=2, username="linked-user", roles=[Role.USER])
        return None

    async def create_user(self, *, email, password, username):
        self.create_user_calls.append({"email": email, "password": password, "username": username})
        if email in self._emails:
            raise EmailAlreadyExists(f"이미 가입된 이메일입니다: {email}")
        self._emails.add(email)
        self._next_id += 1
        return User(user_id=self._next_id, username=username, roles=[Role.USER])


class _FakeGoogleAdapter:
    def build_authorize_url(self, state):
        return f"https://example.com/authorize?state={state}"

    async def exchange_code(self, code):
        if code == "valid-code":
            return OAuthIdentity(provider="google", provider_user_id="linked-sub", email="a@b.com")
        if code == "unlinked-code":
            return OAuthIdentity(
                provider="google", provider_user_id="unlinked-sub", email="c@d.com"
            )
        raise OAuthError("잘못된 코드", status_code=400)


@pytest.fixture()
def user_repo():
    return _FakeUserRepository()


@pytest.fixture()
def client(rsa_keypair, monkeypatch, user_repo):
    fake_redis = _FakeRedis()
    monkeypatch.setattr(refresh_module.redis, "from_url", lambda *a, **k: fake_redis)
    monkeypatch.setattr(oauth_state_module.redis, "from_url", lambda *a, **k: fake_redis)
    monkeypatch.setattr(oauth_handoff_module.redis, "from_url", lambda *a, **k: fake_redis)

    service = AuthService(
        user_repository=user_repo,
        token_issuer=JwtAdapter(),
        refresh_store=RefreshTokenStore(),
        oauth_adapters={"google": _FakeGoogleAdapter()},
        oauth_state_store=OAuthStateStore(),
        oauth_handoff_store=OAuthHandoffStore(),
    )

    import auth_main

    from auth import router as auth_router_module

    monkeypatch.setattr(auth_router_module, "_service", service)
    return TestClient(auth_main.app)


def test_login_success_issues_tokens(client):
    resp = client.post(
        "/auth/login",
        json={"username": "admin", "password": "correct-password", "aud": "suvis-mova"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["access_token"]
    assert body["refresh_token"]


def test_login_wrong_password_returns_401(client):
    resp = client.post(
        "/auth/login", json={"username": "admin", "password": "wrong", "aud": "suvis-mova"}
    )
    assert resp.status_code == 401


def test_refresh_rotates_and_reuse_is_rejected(client, monkeypatch):
    login_resp = client.post(
        "/auth/login",
        json={"username": "admin", "password": "correct-password", "aud": "suvis-mova"},
    )
    refresh_token = login_resp.json()["refresh_token"]

    refreshed = client.post("/auth/refresh", json={"refresh_token": refresh_token})
    assert refreshed.status_code == 200
    new_refresh_token = refreshed.json()["refresh_token"]
    assert new_refresh_token != refresh_token

    # 10초 유예 안의 재요청은 같은 새 토큰(BFF 다중 인스턴스 동시 refresh)
    racing = client.post("/auth/refresh", json={"refresh_token": refresh_token})
    assert racing.status_code == 200
    assert racing.json()["refresh_token"] == new_refresh_token

    real_now = refresh_module._now
    monkeypatch.setattr(refresh_module, "_now", lambda: real_now() + 11)  # 10초 유예 만료
    reuse = client.post("/auth/refresh", json={"refresh_token": refresh_token})
    assert reuse.status_code == 401

    # 재사용 감지로 family 전체가 폐기되어, 정상 파생 토큰도 더 이상 못 씀
    also_revoked = client.post("/auth/refresh", json={"refresh_token": new_refresh_token})
    assert also_revoked.status_code == 401


def test_late_duplicate_refresh_returns_409_superseded_and_keeps_session(client):
    a = _login_admin_refresh_token(client)
    b = client.post("/auth/refresh", json={"refresh_token": a}).json()["refresh_token"]
    c = client.post("/auth/refresh", json={"refresh_token": b}).json()["refresh_token"]

    late = client.post("/auth/refresh", json={"refresh_token": a})
    assert late.status_code == 409
    assert late.json() == {"detail": "refresh_superseded"}
    assert client.post("/auth/refresh", json={"refresh_token": c}).status_code == 200


def test_logout_with_old_rotated_token_kills_latest(client):
    a = _login_admin_refresh_token(client)
    b = client.post("/auth/refresh", json={"refresh_token": a}).json()["refresh_token"]
    c = client.post("/auth/refresh", json={"refresh_token": b}).json()["refresh_token"]

    assert client.post("/auth/logout", json={"refresh_token": a}).status_code == 204
    assert client.post("/auth/refresh", json={"refresh_token": c}).status_code == 401


def _login_admin_refresh_token(client) -> str:
    resp = client.post(
        "/auth/login",
        json={"username": "admin", "password": "correct-password", "aud": "suvis-mova"},
    )
    return resp.json()["refresh_token"]


def test_refresh_uses_current_roles_not_stored_ones(client, user_repo):
    """권한 회수 후 refresh는 Redis에 저장된 옛 roles(admin)가 아니라 현재 역할로 발급한다."""
    refresh_token = _login_admin_refresh_token(client)
    user_repo.accounts["1"] = [Role.USER]  # DB에서 관리자 권한 회수

    resp = client.post("/auth/refresh", json={"refresh_token": refresh_token})
    assert resp.status_code == 200
    claims = pyjwt.decode(resp.json()["access_token"], options={"verify_signature": False})
    assert claims["roles"] == ["user"]


def test_refresh_rejects_and_revokes_when_account_is_gone(client, user_repo):
    refresh_token = _login_admin_refresh_token(client)
    del user_repo.accounts["1"]  # 탈퇴

    resp = client.post("/auth/refresh", json={"refresh_token": refresh_token})
    assert resp.status_code == 401


def _start_login_and_extract_state(
    client, provider: str = "google", aud: str = "suvis-mova", return_to: str | None = None
) -> str:
    params = {"aud": aud}
    if return_to is not None:
        params["return_to"] = return_to
    resp = client.get(f"/auth/login/{provider}", params=params, follow_redirects=False)
    assert resp.status_code == 302
    location = resp.headers["location"]
    state = parse_qs(urlparse(location).query)["state"][0]
    return state


def test_start_oauth_login_redirects_to_provider_authorize_url(client):
    resp = client.get("/auth/login/google", params={"aud": "suvis-mova"}, follow_redirects=False)
    assert resp.status_code == 302
    location = resp.headers["location"]
    assert location.startswith("https://example.com/authorize?state=")


def test_start_oauth_login_unknown_provider_returns_404(client):
    resp = client.get("/auth/login/facebook", params={"aud": "suvis-mova"}, follow_redirects=False)
    assert resp.status_code == 404


def test_start_oauth_login_without_aud_returns_422(client):
    """aud는 로그인 시작 시점에 프론트가 반드시 알려줘야 함 — 기본값 없이 강제."""
    resp = client.get("/auth/login/google", follow_redirects=False)
    assert resp.status_code == 422


def _callback_and_extract_handoff_code(
    client, *, code: str, state: str, expected_path: str = "/test-auth-login/result"
) -> str:
    resp = client.get(
        "/auth/callback/google", params={"code": code, "state": state}, follow_redirects=False
    )
    assert resp.status_code == 302
    location = resp.headers["location"]
    assert expected_path in location
    return parse_qs(urlparse(location).query)["code"][0]


def test_oauth_callback_linked_identity_redirects_with_handoff_code(client):
    state = _start_login_and_extract_state(client, aud="suvis-mova")
    handoff_code = _callback_and_extract_handoff_code(client, code="valid-code", state=state)
    assert handoff_code


def test_oauth_callback_unlinked_identity_returns_409(client):
    state = _start_login_and_extract_state(client)
    resp = client.get(
        "/auth/callback/google",
        params={"code": "unlinked-code", "state": state},
        follow_redirects=False,
    )
    assert resp.status_code == 409


def test_oauth_callback_missing_state_returns_400(client):
    resp = client.get(
        "/auth/callback/google", params={"code": "valid-code"}, follow_redirects=False
    )
    assert resp.status_code == 400


def test_oauth_callback_wrong_state_returns_400(client):
    _start_login_and_extract_state(client)  # 정상 state 하나 발급해두되 사용하지 않음
    resp = client.get(
        "/auth/callback/google",
        params={"code": "valid-code", "state": "not-the-real-state"},
        follow_redirects=False,
    )
    assert resp.status_code == 400


def test_oauth_callback_reused_state_returns_400(client):
    """state는 1회 소비 — 콜백 성공 후 같은 state로 다시 호출하면 거부."""
    state = _start_login_and_extract_state(client)
    _callback_and_extract_handoff_code(client, code="valid-code", state=state)

    second = client.get(
        "/auth/callback/google",
        params={"code": "valid-code", "state": state},
        follow_redirects=False,
    )
    assert second.status_code == 400


def test_oauth_callback_uses_aud_saved_at_login_start(client):
    """콜백이 쿼리로 aud를 받는 게 아니라, 로그인 시작 시점에 state에 저장해둔
    aud를 그대로 써서 토큰을 발급하는지 확인(실서비스 버그 회귀 방지)."""
    state = _start_login_and_extract_state(client, aud="suvis-gildle")
    handoff_code = _callback_and_extract_handoff_code(client, code="valid-code", state=state)

    exchanged = client.post("/auth/exchange", json={"code": handoff_code})
    assert exchanged.status_code == 200

    import jwt as pyjwt

    claims = pyjwt.decode(exchanged.json()["access_token"], options={"verify_signature": False})
    assert claims["aud"] == "suvis-gildle"


def test_exchange_valid_handoff_code_returns_tokens_once(client):
    state = _start_login_and_extract_state(client)
    handoff_code = _callback_and_extract_handoff_code(client, code="valid-code", state=state)

    first = client.post("/auth/exchange", json={"code": handoff_code})
    assert first.status_code == 200
    assert first.json()["access_token"]

    # 1회 소비 — 같은 code 재사용 불가
    second = client.post("/auth/exchange", json={"code": handoff_code})
    assert second.status_code == 404


def test_exchange_unknown_code_returns_404(client):
    resp = client.post("/auth/exchange", json={"code": "never-issued"})
    assert resp.status_code == 404


def test_oauth_callback_redirects_to_whitelisted_return_to(client):
    state = _start_login_and_extract_state(client, return_to="/mova")
    _callback_and_extract_handoff_code(
        client, code="valid-code", state=state, expected_path="/mova?code="
    )


def test_oauth_callback_falls_back_silently_for_non_whitelisted_return_to(client):
    """화이트리스트에 없는 경로는 에러 없이 조용히 기본값으로 폴백한다."""
    state = _start_login_and_extract_state(client, return_to="/not-an-allowed-path")
    _callback_and_extract_handoff_code(client, code="valid-code", state=state)


def test_oauth_callback_falls_back_silently_for_protocol_relative_return_to(client):
    """//evil.com 같은 프로토콜 상대경로(오픈 리다이렉트 시도)는 조용히 기본값으로 폴백한다."""
    state = _start_login_and_extract_state(client, return_to="//evil.com")
    _callback_and_extract_handoff_code(client, code="valid-code", state=state)


class TestSanitizeReturnTo:
    """auth.router._sanitize_return_to 화이트리스트 검증 단위 테스트."""

    @staticmethod
    def _sanitize(value):
        from auth.router import _sanitize_return_to

        return _sanitize_return_to(value)

    def test_none_falls_back_to_default(self):
        assert self._sanitize(None) == "/test-auth-login/result"

    def test_exact_prefix_match_allowed(self):
        assert self._sanitize("/mova") == "/mova"

    def test_subpath_of_allowed_prefix_allowed(self):
        assert self._sanitize("/mova/main") == "/mova/main"

    def test_prefix_collision_rejected(self):
        """/movaXYZ는 /mova로 시작하지만 다른 경로다 — 화이트리스트 우회 방지."""
        assert self._sanitize("/movaXYZ") == "/test-auth-login/result"

    def test_protocol_relative_rejected(self):
        assert self._sanitize("//evil.com") == "/test-auth-login/result"

    def test_absolute_url_rejected(self):
        assert self._sanitize("https://evil.com") == "/test-auth-login/result"

    def test_non_whitelisted_absolute_path_rejected(self):
        assert self._sanitize("/some-other-page") == "/test-auth-login/result"


def test_signup_success_issues_tokens_immediately(client):
    """가입과 동시에 로그인된 상태(토큰 발급)여야 한다 — 별도 로그인 재요구 없음."""
    resp = client.post(
        "/auth/signup",
        json={
            "email": "new-user@example.com",
            "password": "correct-password123",
            "username": "new-signup-user",
            "aud": "suvis-mova",
        },
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["access_token"]
    assert body["refresh_token"]


def test_signup_duplicate_email_returns_409(client):
    resp = client.post(
        "/auth/signup",
        json={
            "email": "existing@example.com",
            "password": "correct-password123",
            "aud": "suvis-mova",
        },
    )
    assert resp.status_code == 409


def test_signup_weak_password_returns_422(client):
    resp = client.post(
        "/auth/signup",
        json={"email": "weak-pw@example.com", "password": "short", "aud": "suvis-mova"},
    )
    assert resp.status_code == 422


def test_signup_invalid_email_returns_422(client):
    resp = client.post(
        "/auth/signup",
        json={"email": "not-an-email", "password": "correct-password123", "aud": "suvis-mova"},
    )
    assert resp.status_code == 422


def test_signup_without_username_defaults_to_email_prefix(client, user_repo):
    resp = client.post(
        "/auth/signup",
        json={
            "email": "prefix-user@example.com",
            "password": "correct-password123",
            "aud": "suvis-mova",
        },
    )
    assert resp.status_code == 201
    assert user_repo.create_user_calls[-1]["username"] == "prefix-user"


def test_login_works_for_account_created_via_signup(client):
    """새 signup으로 만든 계정이 기존 /auth/login(같은 users 테이블, 같은 해싱
    검증 경로)으로 정상 로그인되는지 확인 — 회귀 방지."""
    signup_resp = client.post(
        "/auth/signup",
        json={
            "email": "roundtrip@example.com",
            "password": "correct-password123",
            "username": "new-signup-user",
            "aud": "suvis-mova",
        },
    )
    assert signup_resp.status_code == 201

    login_resp = client.post(
        "/auth/login",
        json={
            "username": "new-signup-user",
            "password": "correct-password123",
            "aud": "suvis-mova",
        },
    )
    assert login_resp.status_code == 200
    assert login_resp.json()["access_token"]


def test_session_subject_answers_without_rotating(client, monkeypatch):
    # 방문 기록 귀속용 — 회전하지 않고 sub만 답한다. 로그아웃·유예 지난 옛 토큰은 401
    a = _login_admin_refresh_token(client)
    first = client.post("/auth/session/subject", json={"refresh_token": a})
    assert first.status_code == 200 and first.json()["sub"]
    # 회전되지 않았다 — 같은 토큰으로 정상 refresh가 된다
    b = client.post("/auth/refresh", json={"refresh_token": a}).json()["refresh_token"]
    # 막 회전된 옛 토큰은 유예(10초) 안이면 아직 같은 세션
    assert client.post("/auth/session/subject", json={"refresh_token": a}).status_code == 200
    real_now = refresh_module._now
    monkeypatch.setattr(refresh_module, "_now", lambda: real_now() + 11)
    assert client.post("/auth/session/subject", json={"refresh_token": a}).status_code == 401
    assert client.post("/auth/session/subject", json={"refresh_token": b}).status_code == 200
    assert client.post("/auth/logout", json={"refresh_token": b}).status_code == 204
    assert client.post("/auth/session/subject", json={"refresh_token": b}).status_code == 401
    assert client.post("/auth/session/subject", json={"refresh_token": "nope"}).status_code == 401


def test_session_subject_rejects_deleted_account(client, user_repo):
    # 다른 브라우저에서 탈퇴한 뒤 남은 refresh로는 탈퇴 계정의 신원을 답하지 않고, 그 세션도 끊는다
    a = _login_admin_refresh_token(client)
    del user_repo.accounts["1"]
    assert client.post("/auth/session/subject", json={"refresh_token": a}).status_code == 401
    user_repo.accounts["1"] = [Role.ADMIN]  # 계정이 돌아와도 끊긴 세션은 살아나지 않는다
    assert client.post("/auth/session/subject", json={"refresh_token": a}).status_code == 401
