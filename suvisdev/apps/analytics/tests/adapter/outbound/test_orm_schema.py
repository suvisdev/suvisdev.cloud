from sqlalchemy import create_engine, inspect

from analytics.adapter.outbound.orm.visitor_activity_orm import VisitorActivityOrm
from analytics.adapter.outbound.orm.visitor_event_orm import VisitorEventOrm
from analytics.adapter.outbound.orm.visitor_presence_orm import VisitorPresenceOrm
from core.matrix.grid_neo_theone_base import Base


def _create_all():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(
        engine,
        tables=[
            VisitorActivityOrm.__table__,
            VisitorEventOrm.__table__,
            VisitorPresenceOrm.__table__,
        ],
    )
    return engine


class TestOrmSchema:
    def test_visitor_activity_table_is_created(self):
        engine = _create_all()
        tables = set(inspect(engine).get_table_names())
        assert "visitor_activity" in tables

    def test_pk_is_visitor_id_and_visit_date(self):
        engine = _create_all()
        pk = inspect(engine).get_pk_constraint("visitor_activity")
        assert set(pk["constrained_columns"]) == {"visitor_id", "visit_date"}

    def test_visitor_event_table_has_account_and_time_index(self):
        engine = _create_all()
        cols = {c["name"] for c in inspect(engine).get_columns("visitor_event")}
        assert {"visitor_id", "user_id", "occurred_at", "action", "path", "label"} <= cols
        indexes = {i["name"] for i in inspect(engine).get_indexes("visitor_event")}
        assert "ix_visitor_event_occurred_at" in indexes

    def test_visitor_presence_is_one_row_per_account(self):
        engine = _create_all()
        pk = inspect(engine).get_pk_constraint("visitor_presence")
        assert pk["constrained_columns"] == ["user_id"]
