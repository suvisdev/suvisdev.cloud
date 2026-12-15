"""KOFIC 주간 박스오피스 기본 날짜 = 지난 완료 주의 일요일(2026-12-15).

"어제"를 넣던 때는 주가 끝나지 않은 날(화~일) 0건이라 사실상 월요일에만 수입됐다(12-12 점검).
"""

from datetime import date
from unittest.mock import patch

from mova.adapter.outbound.http import kofic_adapter


def _on(day: date) -> str:
    class _D(date):
        @classmethod
        def today(cls) -> date:
            return day

    with patch.object(kofic_adapter, "date", _D):
        return kofic_adapter.KoficAdapter.default_target_date()


def test_every_weekday_points_to_last_sunday() -> None:
    # 2026-12-14 월 ~ 12-20 일 → 모두 12-13(일)
    for d in range(14, 21):
        assert _on(date(2026, 12, d)) == "20261213", d


def test_monday_is_yesterday() -> None:
    assert _on(date(2026, 12, 21)) == "20261220"
