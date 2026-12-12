from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from shared.security.require_admin import AdminPrincipal, require_admin

from reports.adapter.inbound.api.v1.report_router import report_router
from reports.app.ports.output.project_report_repository import DailyMetrics, SecurityReport
from reports.app.use_cases.project_report_interactor import ProjectReportInteractor
from reports.dependencies.project_report_provider import get_project_report_interactor

TOKEN = "test-report-token"


class FakeRepo:
    def __init__(self) -> None:
        self.reports: dict[tuple[str, datetime], SecurityReport] = {}
        self.metrics: dict[tuple[str, date], DailyMetrics] = {}

    async def add_security_report(self, report: SecurityReport) -> bool:
        key = (report.project, report.ran_at)
        if key in self.reports:
            return False
        self.reports[key] = report
        return True

    async def upsert_daily_metrics(self, metrics: DailyMetrics) -> None:
        self.metrics[(metrics.project, metrics.day)] = metrics

    async def recent_security_reports(self, project: str, limit: int) -> list[SecurityReport]:
        rows = [r for r in self.reports.values() if r.project == project]
        return sorted(rows, key=lambda r: r.ran_at, reverse=True)[:limit]

    async def daily_metrics_since(self, project: str, since: date) -> list[DailyMetrics]:
        rows = [m for m in self.metrics.values() if m.project == project and m.day >= since]
        return sorted(rows, key=lambda m: m.day)

    async def projects(self) -> list[str]:
        return sorted({k[0] for k in self.reports} | {k[0] for k in self.metrics})


@pytest.fixture
def repo() -> FakeRepo:
    return FakeRepo()


@pytest.fixture
def client(repo: FakeRepo, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("PROJECT_REPORT_TOKEN", TOKEN)
    app = FastAPI()
    app.include_router(report_router)
    app.dependency_overrides[get_project_report_interactor] = lambda: ProjectReportInteractor(repo)
    return TestClient(app)


def _auth(token: str = TOKEN) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _as_admin(client: TestClient) -> None:
    client.app.dependency_overrides[require_admin] = lambda: AdminPrincipal(user_id=1, username="a")  # type: ignore[attr-defined]


SEC = {"project": "kumoniji", "ran_at": "2026-12-12T05:10:00+09:00", "ok": False, "problems": ["x"]}


def test_security_needs_token(client: TestClient) -> None:
    assert client.post("/reports/security", json=SEC).status_code == 401
    assert client.post("/reports/security", json=SEC, headers=_auth("wrong")).status_code == 401
    assert client.post("/reports/security", json=SEC, headers=_auth()).status_code == 204


def test_receiving_is_off_without_token(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PROJECT_REPORT_TOKEN", "")
    # 토큰이 비면 빈 Bearer로도 통과하면 안 된다
    assert client.post("/reports/security", json=SEC, headers=_auth("")).status_code == 503


def test_same_report_twice_is_stored_once(client: TestClient, repo: FakeRepo) -> None:
    for _ in range(2):
        assert client.post("/reports/security", json=SEC, headers=_auth()).status_code == 204
    assert len(repo.reports) == 1


def test_metrics_same_day_overwrites(client: TestClient, repo: FakeRepo) -> None:
    body = {
        "project": "kumoniji",
        "day": "2026-12-11",
        "metrics": {"active": 8, "games": {"multi": 1}},
    }
    client.post("/reports/metrics", json=body, headers=_auth())
    body["metrics"] = {"active": 9}
    assert client.post("/reports/metrics", json=body, headers=_auth()).status_code == 204
    assert repo.metrics[("kumoniji", date(2026, 12, 11))].metrics == {"active": 9}


def test_metrics_size_and_project_name_are_limited(client: TestClient) -> None:
    big = {"project": "kumoniji", "day": "2026-12-11", "metrics": {"k": "x" * 9000}}
    assert client.post("/reports/metrics", json=big, headers=_auth()).status_code == 413
    bad = {"project": "../x", "day": "2026-12-11", "metrics": {}}
    assert client.post("/reports/metrics", json=bad, headers=_auth()).status_code == 422


def test_view_needs_admin(client: TestClient) -> None:
    assert client.get("/reports/projects/kumoniji").status_code == 401
    # 보고용 토큰으로는 볼 수 없다
    assert client.get("/reports/projects/kumoniji", headers=_auth()).status_code == 401


def test_view_shows_project_and_marks_stale(client: TestClient) -> None:
    old = (datetime.now(UTC) - timedelta(hours=40)).isoformat()
    client.post("/reports/security", json={**SEC, "ran_at": old}, headers=_auth())
    today = datetime.now(UTC).date().isoformat()
    client.post(
        "/reports/metrics",
        json={"project": "kumoniji", "day": today, "metrics": {"active": 3}},
        headers=_auth(),
    )
    client.post(
        "/reports/metrics",
        json={"project": "arda", "day": today, "metrics": {"active": 1}},
        headers=_auth(),
    )
    _as_admin(client)
    assert client.get("/reports/projects").json() == ["arda", "kumoniji"]
    v = client.get("/reports/projects/kumoniji").json()
    assert v["stale"] is True
    assert v["last_report"]["problems"] == ["x"]
    assert [d["metrics"] for d in v["daily"]] == [{"active": 3}]


def test_metrics_only_project_is_not_stale(client: TestClient) -> None:
    today = datetime.now(UTC).date().isoformat()
    client.post(
        "/reports/metrics", json={"project": "arda", "day": today, "metrics": {}}, headers=_auth()
    )
    _as_admin(client)
    v = client.get("/reports/projects/arda").json()
    assert v["stale"] is False and v["last_report"] is None


def test_body_is_not_read_without_token(client: TestClient) -> None:
    # 토큰이 틀리면 본문 형식·크기와 상관없이 401(본문을 읽기 전에 거른다)
    junk = b"x" * 200_000
    headers = {**_auth("wrong"), "Content-Type": "application/json"}
    assert client.post("/reports/metrics", content=junk, headers=headers).status_code == 401


def test_body_size_is_limited(client: TestClient) -> None:
    junk = b"x" * 200_000
    headers = {**_auth(), "Content-Type": "application/json"}
    assert client.post("/reports/security", content=junk, headers=headers).status_code == 413


def test_invalid_body_is_422(client: TestClient) -> None:
    headers = {**_auth(), "Content-Type": "application/json"}
    assert (
        client.post("/reports/security", content=b"{not json", headers=headers).status_code == 422
    )


def test_token_needs_bearer_prefix_and_timezone(client: TestClient) -> None:
    assert (
        client.post("/reports/security", json=SEC, headers={"Authorization": TOKEN}).status_code
        == 401
    )
    naive = {**SEC, "ran_at": "2026-12-12T05:10:00"}
    assert client.post("/reports/security", json=naive, headers=_auth()).status_code == 422


def test_nan_metric_is_422(client: TestClient) -> None:
    body = b'{"project": "kumoniji", "day": "2026-12-11", "metrics": {"active": NaN}}'
    headers = {**_auth(), "Content-Type": "application/json"}
    assert client.post("/reports/metrics", content=body, headers=headers).status_code == 422


def test_null_char_is_422(client: TestClient) -> None:
    sec = {**SEC, "problems": ["a\u0000b"]}
    assert client.post("/reports/security", json=sec, headers=_auth()).status_code == 422
    met = {"project": "kumoniji", "day": "2026-12-11", "metrics": {"k\u0000": 1}}
    assert client.post("/reports/metrics", json=met, headers=_auth()).status_code == 422


def test_literal_backslash_u0000_is_accepted(client: TestClient) -> None:
    met = {"project": "kumoniji", "day": "2026-12-11", "metrics": {"k\\u0000": 1}}
    assert client.post("/reports/metrics", json=met, headers=_auth()).status_code == 204


def test_future_ran_at_is_422(client: TestClient) -> None:
    future = {**SEC, "ran_at": "2099-01-01T00:00:00+09:00"}
    assert client.post("/reports/security", json=future, headers=_auth()).status_code == 422
