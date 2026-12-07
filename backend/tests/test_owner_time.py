import time as time_module
from collections.abc import Callable, Iterator
from datetime import UTC, date, datetime, time

import pytest

from app.owner_time import owner_day_bounds, owner_day_of, owner_local_to_utc, to_utc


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
