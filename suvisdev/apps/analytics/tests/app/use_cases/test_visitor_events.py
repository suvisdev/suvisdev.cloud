import uuid
from datetime import UTC, datetime, timedelta

import pytest

from analytics.app.dtos.visitor_event_dto import VisitorEventInputDto, VisitorEventRecordDto
from analytics.app.use_cases.list_visitor_events_interactor import ListVisitorEventsInteractor
from analytics.app.use_cases.purge_visitor_events_interactor import PurgeVisitorEventsInteractor
from analytics.app.use_cases.record_visitor_events_interactor import (
    RecordVisitorEventsInteractor,
)
from analytics.tests.app.fakes import _FakeVisitorEventRepository

_BROWSER_UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/128.0 Safari/537.36"
_BOT_UA = "Googlebot/2.1 (+http://www.google.com/bot.html)"


def _record(user_id: int | None, at: datetime, visitor_id: str | None = None):
    return VisitorEventRecordDto(
        visitor_id=visitor_id or str(uuid.uuid4()),
        user_id=user_id,
        occurred_at=at,
        action="page_view",
        path="/mova",
        label=None,
    )


class TestRecordVisitorEvents:
    @pytest.mark.asyncio
    async def test_page_view_and_click_are_saved_with_account(self):
        repo = _FakeVisitorEventRepository(accounts=[(7, "m", "회원")])
        saved = await RecordVisitorEventsInteractor(repository=repo).record(
            str(uuid.uuid4()),
            7,
            [
                VisitorEventInputDto(action="page_view", path="/mova", label="무시됨"),
                VisitorEventInputDto(action="click", path="/mova", label="  추천\n 받기  "),
            ],
            _BROWSER_UA,
        )
        assert saved == 2
        assert [e.user_id for e in repo.events] == [7, 7]
        assert repo.events[0].label is None  # page_view에는 글자를 남기지 않는다
        assert repo.events[1].label == "추천 받기"

    @pytest.mark.asyncio
    async def test_withdrawn_account_with_live_token_is_not_recorded(self):
        # 다른 브라우저에서 탈퇴한 뒤 남은 토큰 — 사건도 접속 시각도 남기지 않는다
        repo = _FakeVisitorEventRepository(accounts=[])
        interactor = RecordVisitorEventsInteractor(repository=repo)
        page = [VisitorEventInputDto(action="page_view", path="/mova")]
        assert await interactor.record(str(uuid.uuid4()), 7, page, _BROWSER_UA) == 0
        await interactor.heartbeat(7, _BROWSER_UA)
        assert repo.events == [] and repo.presence == {}

    @pytest.mark.asyncio
    async def test_unknown_action_bad_path_and_overflow_are_dropped(self):
        repo = _FakeVisitorEventRepository()
        events = [VisitorEventInputDto(action="keypress", path="/a")]
        events.append(VisitorEventInputDto(action="page_view", path="https://evil.example/"))
        events += [VisitorEventInputDto(action="page_view", path=f"/p{i}") for i in range(30)]
        saved = await RecordVisitorEventsInteractor(repository=repo).record(
            str(uuid.uuid4()), None, events, _BROWSER_UA
        )
        # 앞 20개만 보고, 그중 잘못된 2개를 뺀다.
        assert saved == 18
        assert all(e.path.startswith("/p") for e in repo.events)

    @pytest.mark.asyncio
    async def test_admin_paths_are_not_saved_even_if_sent_directly(self):
        repo = _FakeVisitorEventRepository()
        events = [
            VisitorEventInputDto(action="page_view", path=p)
            for p in ("/admin", "/admin/stats/activity", "/administrator-guide")
        ]
        saved = await RecordVisitorEventsInteractor(repository=repo).record(
            str(uuid.uuid4()), None, events, _BROWSER_UA
        )
        assert [e.path for e in repo.events] == ["/administrator-guide"]
        assert saved == 1

    @pytest.mark.asyncio
    async def test_long_label_and_path_are_cut(self):
        repo = _FakeVisitorEventRepository()
        await RecordVisitorEventsInteractor(repository=repo).record(
            str(uuid.uuid4()),
            None,
            [VisitorEventInputDto(action="click", path="/" + "a" * 1000, label="가" * 200)],
            _BROWSER_UA,
        )
        assert len(repo.events[0].path) == 300
        assert repo.events[0].label is not None and len(repo.events[0].label) == 60

    @pytest.mark.asyncio
    async def test_bot_and_invalid_visitor_id_are_ignored(self):
        repo = _FakeVisitorEventRepository()
        interactor = RecordVisitorEventsInteractor(repository=repo)
        ev = [VisitorEventInputDto(action="page_view", path="/")]
        assert await interactor.record(str(uuid.uuid4()), None, ev, _BOT_UA) == 0
        assert await interactor.record("not-a-uuid", None, ev, _BROWSER_UA) == 0
        assert await interactor.record(str(uuid.uuid4()), -1, ev, _BROWSER_UA) == 0  # 관리자
        assert repo.events == []


class TestListVisitorEvents:
    @pytest.mark.asyncio
    async def test_accounts_show_online_recent_and_never(self):
        now = datetime.now(UTC)
        repo = _FakeVisitorEventRepository(
            accounts=[(1, "never", "안옴"), (2, "old", "어제"), (3, "now", "지금")]
        )
        repo.events = [_record(2, now - timedelta(days=1)), _record(3, now - timedelta(minutes=1))]
        accounts = await ListVisitorEventsInteractor(repository=repo).accounts()
        assert [(a.username, a.online) for a in accounts] == [
            ("now", True),
            ("old", False),
            ("never", False),
        ]
        assert accounts[2].last_seen_at is None

    @pytest.mark.asyncio
    async def test_heartbeat_keeps_reading_member_online(self):
        # 마지막 사건은 한 시간 전이어도 방금 heartbeat가 왔으면 접속 중 — 페이지를 읽기만 하는 회원
        now = datetime.now(UTC)
        repo = _FakeVisitorEventRepository(accounts=[(3, "reader", "읽는중")])
        repo.events = [_record(3, now - timedelta(hours=1))]
        await RecordVisitorEventsInteractor(repository=repo).heartbeat(3, _BROWSER_UA)
        [account] = await ListVisitorEventsInteractor(repository=repo).accounts()
        assert account.online

    @pytest.mark.asyncio
    async def test_heartbeat_ignores_anonymous_admin_and_bot(self):
        repo = _FakeVisitorEventRepository()
        rec = RecordVisitorEventsInteractor(repository=repo)
        await rec.heartbeat(None, _BROWSER_UA)
        await rec.heartbeat(-1, _BROWSER_UA)
        await rec.heartbeat(3, "Googlebot/2.1")
        assert repo.presence == {}

    @pytest.mark.asyncio
    async def test_withdrawn_members_heartbeat_is_deleted(self):
        repo = _FakeVisitorEventRepository(accounts=[(1, "stay", "남음")])
        repo.presence = {1: datetime.now(UTC), 2: datetime.now(UTC)}
        await repo.delete_withdrawn()
        assert set(repo.presence) == {1}

    @pytest.mark.asyncio
    async def test_events_filter_by_user_and_show_account(self):
        now = datetime.now(UTC)
        repo = _FakeVisitorEventRepository(accounts=[(3, "now", "지금")])
        repo.events = [_record(None, now), _record(3, now)]
        rows = await ListVisitorEventsInteractor(repository=repo).events(user_id=3)
        assert [(r.user_id, r.account) for r in rows] == [(3, "now")]

    @pytest.mark.asyncio
    async def test_visitor_filter_shows_only_anonymous_rows_of_that_browser(self):
        now = datetime.now(UTC)
        vid = str(uuid.uuid4())
        repo = _FakeVisitorEventRepository(accounts=[(3, "now", "지금")])
        repo.events = [_record(None, now, vid), _record(3, now, vid)]
        rows = await ListVisitorEventsInteractor(repository=repo).events(visitor_id=vid)
        assert [r.user_id for r in rows] == [None]

    @pytest.mark.asyncio
    async def test_source_is_saved_and_rows_filter_or_exclude_by_source(self):
        repo = _FakeVisitorEventRepository()
        record = RecordVisitorEventsInteractor(repository=repo).record
        page = [VisitorEventInputDto(action="page_view", path="/mova")]
        # 한 출처가 방문자 ID를 바꿔 가며 보낸 기록 셋 + 다른 출처 하나
        for _ in range(3):
            await record(str(uuid.uuid4()), None, page, _BROWSER_UA, "flood")
        await record(str(uuid.uuid4()), None, page, _BROWSER_UA, "real")
        assert [e.source for e in repo.events] == ["flood", "flood", "flood", "real"]
        listing = ListVisitorEventsInteractor(repository=repo)
        assert len(await listing.events(source="flood")) == 3
        assert [r.source for r in await listing.events(exclude_source="flood")] == ["real"]

    @pytest.mark.asyncio
    async def test_members_only_hides_anonymous_rows(self):
        now = datetime.now(UTC)
        repo = _FakeVisitorEventRepository(accounts=[(3, "now", "지금")])
        repo.events = [_record(3, now)] + [_record(None, now) for _ in range(5)]
        rows = await ListVisitorEventsInteractor(repository=repo).events(members_only=True)
        assert [r.user_id for r in rows] == [3]


class TestPurgeVisitorEvents:
    @pytest.mark.asyncio
    async def test_withdrawn_members_events_are_deleted(self):
        now = datetime.now(UTC)
        repo = _FakeVisitorEventRepository(accounts=[(3, "stay", "남음")])
        repo.events = [_record(3, now), _record(9, now), _record(None, now)]  # 9는 탈퇴
        assert await PurgeVisitorEventsInteractor(repository=repo).purge_withdrawn() == 1
        assert sorted(e.user_id or 0 for e in repo.events) == [0, 3]

    @pytest.mark.asyncio
    async def test_only_events_older_than_90_days_are_deleted(self):
        now = datetime.now(UTC)
        repo = _FakeVisitorEventRepository()
        repo.events = [
            _record(None, now - timedelta(days=91)),
            _record(None, now - timedelta(days=89)),
        ]
        assert await PurgeVisitorEventsInteractor(repository=repo).purge_expired() == 1
        assert len(repo.events) == 1

    @pytest.mark.asyncio
    async def test_last_seen_older_than_90_days_is_deleted_too(self):
        now = datetime.now(UTC)
        repo = _FakeVisitorEventRepository(accounts=[(1, "gone", "안옴"), (2, "here", "옴")])
        repo.presence = {1: now - timedelta(days=91), 2: now - timedelta(days=1)}
        await PurgeVisitorEventsInteractor(repository=repo).purge_expired()
        accounts = {
            a.username: a.last_seen_at
            for a in await ListVisitorEventsInteractor(repository=repo).accounts()
        }
        assert accounts["gone"] is None and accounts["here"] is not None


@pytest.mark.asyncio
async def test_braced_uuid_is_stored_in_36_char_form():
    repo = _FakeVisitorEventRepository()
    vid = uuid.uuid4()
    await RecordVisitorEventsInteractor(repository=repo).record(
        "{" + str(vid).upper() + "}",
        None,
        [VisitorEventInputDto(action="page_view", path="/")],
        _BROWSER_UA,
    )
    assert repo.events[0].visitor_id == str(vid)


@pytest.mark.asyncio
async def test_nul_characters_are_removed_before_saving():
    repo = _FakeVisitorEventRepository()
    await RecordVisitorEventsInteractor(repository=repo).record(
        str(uuid.uuid4()),
        None,
        [VisitorEventInputDto(action="click", path="/a\x00b", label="x\x00y")],
        _BROWSER_UA,
    )
    assert (repo.events[0].path, repo.events[0].label) == ("/ab", "xy")


@pytest.mark.asyncio
async def test_browser_time_orders_events_within_recent_window():
    # 클릭(먼저 행동)이 페이지 조회보다 늦게 도착해도 브라우저 시각으로 순서가 맞는다. 미래·먼 과거는 범위 끝으로 자른다
    repo = _FakeVisitorEventRepository()
    interactor = RecordVisitorEventsInteractor(repository=repo)
    vid = str(uuid.uuid4())
    now_ms = int(datetime.now(UTC).timestamp() * 1000)
    await interactor.record(
        vid, None, [VisitorEventInputDto(action="page_view", path="/b", at_ms=now_ms)], _BROWSER_UA
    )
    await interactor.record(
        vid,
        None,
        [VisitorEventInputDto(action="click", path="/a", label="b", at_ms=now_ms - 500)],
        _BROWSER_UA,
    )
    click, view = sorted(repo.events, key=lambda e: e.occurred_at)
    assert (click.action, view.action) == ("click", "page_view")
    await interactor.record(
        vid,
        None,
        [VisitorEventInputDto(action="page_view", path="/c", at_ms=now_ms + 10**9)],
        _BROWSER_UA,
    )
    await interactor.record(
        vid, None, [VisitorEventInputDto(action="page_view", path="/d", at_ms=10**20)], _BROWSER_UA
    )
    await interactor.record(
        vid, None, [VisitorEventInputDto(action="page_view", path="/e", at_ms=0)], _BROWSER_UA
    )
    later = datetime.now(UTC)
    for e in repo.events[2:]:
        assert later - timedelta(seconds=61) <= e.occurred_at <= later


@pytest.mark.asyncio
async def test_dropped_events_do_not_query_account():
    # 요청 제한이 세지 않는 버릴 사건(모르는 행동·/admin)으로는 계정 조회도 하지 않는다
    repo = _FakeVisitorEventRepository(accounts=[(7, "m", "회원")])
    asked: list[int] = []
    original = repo.account_exists

    async def counting(uid: int) -> bool:
        asked.append(uid)
        return await original(uid)

    repo.account_exists = counting  # type: ignore[method-assign]
    interactor = RecordVisitorEventsInteractor(repository=repo)
    vid = str(uuid.uuid4())
    dropped = [
        VisitorEventInputDto(action="keypress", path="/"),
        VisitorEventInputDto(action="page_view", path="/admin"),
    ]
    assert await interactor.record(vid, 7, dropped, _BROWSER_UA) == 0
    assert asked == []
    assert (
        await interactor.record(
            vid, 7, [VisitorEventInputDto(action="page_view", path="/")], _BROWSER_UA
        )
        == 1
    )
    assert asked == [7]
