import time as time_module
from collections.abc import Callable, Iterator
from datetime import UTC, date, datetime, time, timedelta
from itertools import pairwise

import pytest

from app.owner_time import (
    day_starts,
    owner_day_bounds,
    owner_day_of,
    owner_local_to_utc,
    to_utc,
)


@pytest.fixture(
    autouse=True,
    params=[None, "America/New_York", "Asia/Vladivostok"],
    ids=["process-tz-unchanged", "process-tz-America/New_York", "process-tz-Asia/Vladivostok"],
)
def process_time_zone(
    request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
) -> Iterator[None]:
    """Каждый тест идёт и под поясом процесса, отличным от пояса владельца.

    Пояс процесса меняется через TZ и time.tzset, которого нет под Windows.
    """
    zone = request.param
    if zone is None:
        yield
        return
    if not hasattr(time_module, "tzset"):
        pytest.skip("time.tzset недоступен под Windows")
    monkeypatch.setenv("TZ", zone)
    time_module.tzset()
    yield
    monkeypatch.undo()
    time_module.tzset()


def test_owner_day_is_a_half_interval_of_utc_moments() -> None:
    start, end = owner_day_bounds(date(2026, 12, 8))

    assert start.tzinfo is UTC
    assert end.tzinfo is UTC
    assert start.isoformat() == "2026-12-07T21:00:00+00:00"
    assert end.isoformat() == "2026-12-08T21:00:00+00:00"


def test_owner_local_time_becomes_a_utc_moment() -> None:
    moment = owner_local_to_utc(date(2026, 12, 8), time(9, 0))

    assert moment.tzinfo is UTC
    assert moment.isoformat() == "2026-12-08T06:00:00+00:00"


@pytest.mark.parametrize(
    ("moment", "owner_day"),
    [
        ("2026-12-07T21:30:00Z", date(2026, 12, 8)),
        ("2026-12-08T20:59:59Z", date(2026, 12, 8)),
        ("2026-12-08T21:00:00Z", date(2026, 12, 9)),
    ],
)
def test_moment_belongs_to_owner_calendar_day(moment: str, owner_day: date) -> None:
    assert owner_day_of(datetime.fromisoformat(moment)) == owner_day


@pytest.mark.parametrize(
    "moment",
    ["2026-12-08T10:00:00+03:00", "2026-12-08T07:00:00Z", "2026-12-08T07:00:00.000Z"],
)
def test_moment_with_any_offset_becomes_the_same_utc_moment(moment: str) -> None:
    in_utc = to_utc(datetime.fromisoformat(moment))

    assert in_utc.tzinfo is UTC
    assert in_utc.isoformat() == "2026-12-08T07:00:00+00:00"


@pytest.mark.parametrize("convert", [to_utc, owner_day_of])
def test_moment_without_offset_is_rejected(convert: Callable[[datetime], object]) -> None:
    with pytest.raises(ValueError, match="смещения"):
        convert(datetime.fromisoformat("2026-12-08T10:00:00"))


# Перечень стартов дня: docs/product-rules.md, «Рабочие часы, шаг сетки и длительность».
# 2026-12-07 — понедельник, 2026-12-08 — вторник, 2026-12-11 — пятница, 2026-12-12 — суббота.


@pytest.mark.parametrize(
    ("duration_minutes", "last", "count"),
    [
        (60, "2026-12-08T14:00:00+00:00", 33),
        (30, "2026-12-08T14:30:00+00:00", 35),
        (15, "2026-12-08T14:45:00+00:00", 36),
        (240, "2026-12-08T11:00:00+00:00", 21),
    ],
)
def test_day_starts_cover_working_hours_for_duration(
    duration_minutes: int, last: str, count: int
) -> None:
    starts = day_starts(date(2026, 12, 8), duration_minutes)

    assert starts[0].isoformat() == "2026-12-08T06:00:00+00:00"
    assert starts[-1].isoformat() == last
    assert len(starts) == count
    assert all(start.tzinfo is UTC for start in starts)


def test_day_starts_go_up_by_grid_step() -> None:
    starts = day_starts(date(2026, 12, 8), 60)

    assert [later - earlier for earlier, later in pairwise(starts)] == [timedelta(minutes=15)] * 32


@pytest.mark.parametrize("day", [date(2026, 12, 7), date(2026, 12, 11)])
def test_monday_and_friday_are_full_working_days(day: date) -> None:
    starts = day_starts(day, 60)

    assert starts[0] == owner_local_to_utc(day, time(9, 0))
    assert starts[-1] == owner_local_to_utc(day, time(17, 0))
    assert len(starts) == 33


@pytest.mark.parametrize("day", [date(2026, 12, 12), date(2026, 12, 13)])
@pytest.mark.parametrize("duration_minutes", [15, 60, 240])
def test_weekend_has_no_starts(day: date, duration_minutes: int) -> None:
    assert day_starts(day, duration_minutes) == []
