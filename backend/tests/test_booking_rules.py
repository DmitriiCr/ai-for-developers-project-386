"""Правила записи с явным `now`: docs/product-rules.md, «Окно записи» и «Показ слотов».

Опорный момент — четверг `2026-12-10`, 12:00 по Москве (`2026-12-10T09:00:00Z`).
"""

from datetime import date, datetime, timedelta

import pytest

from app.booking_rules import booking_start_error, booking_window, free_starts, window_days
from app.generated.models import ErrorCode
from app.owner_time import day_starts, owner_day_bounds
from tests.clock import REFERENCE_NOW

pytestmark = pytest.mark.usefixtures("process_time_zone")

TODAY = date(2026, 12, 10)


def at(moment: str) -> datetime:
    return datetime.fromisoformat(moment)


def test_booking_window_is_fourteen_days_from_owner_today() -> None:
    window = booking_window(REFERENCE_NOW)

    assert window[0] == TODAY
    assert window[-1] == date(2026, 12, 23)
    assert window == [TODAY + timedelta(days=offset) for offset in range(14)]
    assert TODAY - timedelta(days=1) not in window
    assert date(2026, 12, 24) not in window


@pytest.mark.parametrize(
    ("now", "first_day", "last_day"),
    [
        ("2026-12-10T20:59:59Z", date(2026, 12, 10), date(2026, 12, 23)),
        ("2026-12-10T21:00:00Z", date(2026, 12, 11), date(2026, 12, 24)),
    ],
)
def test_booking_window_moves_at_owner_midnight(now: str, first_day: date, last_day: date) -> None:
    window = booking_window(at(now))

    assert (window[0], window[-1], len(window)) == (first_day, last_day, 14)


@pytest.mark.parametrize("day", [date(2026, 12, 9), date(2026, 12, 24)])
def test_free_starts_of_day_outside_window_are_rejected(day: date) -> None:
    assert free_starts(day, 60, REFERENCE_NOW) == ErrorCode.outside_booking_window


def test_free_starts_today_are_only_starts_after_now() -> None:
    starts = free_starts(TODAY, 60, REFERENCE_NOW)

    assert isinstance(starts, list)
    # 12:15 и 17:00 по Москве.
    assert starts[0].isoformat() == "2026-12-10T09:15:00+00:00"
    assert starts[-1].isoformat() == "2026-12-10T14:00:00+00:00"
    assert len(starts) == 20


def test_start_equal_to_now_is_not_free() -> None:
    # 17:00 по Москве: последний старт на 60 минут ровно сейчас, остальные прошли.
    assert free_starts(TODAY, 60, at("2026-12-10T14:00:00Z")) == []


def test_free_starts_of_future_working_day_are_all_its_starts() -> None:
    day = date(2026, 12, 11)

    assert free_starts(day, 30, REFERENCE_NOW) == day_starts(day, 30)


@pytest.mark.parametrize("day", [date(2026, 12, 12), date(2026, 12, 13)])
def test_free_starts_of_weekend_in_window_are_empty(day: date) -> None:
    assert free_starts(day, 15, REFERENCE_NOW) == []


def test_window_days_tell_which_days_have_free_starts() -> None:
    days = window_days(60, REFERENCE_NOW)

    weekends = {date(2026, 12, 12), date(2026, 12, 13), date(2026, 12, 19), date(2026, 12, 20)}
    assert [day for day, _ in days] == booking_window(REFERENCE_NOW)
    assert {day for day, has_free_slots in days if not has_free_slots} == weekends


def test_today_has_no_free_starts_when_its_last_start_is_now() -> None:
    days = window_days(60, at("2026-12-10T14:00:00Z"))

    assert days[0] == (TODAY, False)
    assert days[1] == (date(2026, 12, 11), True)


# Проверка старта бронирования: порядок из docs/product-rules.md, «Ошибки API».


@pytest.mark.parametrize(
    ("start", "result"),
    [
        ("2026-12-09T07:07:00Z", ErrorCode.outside_booking_window),  # вчера 10:07
        ("2026-12-10T05:00:00Z", ErrorCode.start_in_past),  # сегодня 08:00
        ("2026-12-10T09:00:00Z", ErrorCode.start_in_past),  # ровно now
        ("2026-12-10T09:07:00Z", ErrorCode.start_off_grid),  # сегодня 12:07
        ("2026-12-10T09:15:00Z", None),  # сегодня 12:15
        ("2026-12-12T07:00:00Z", ErrorCode.outside_working_hours),  # суббота 10:00
        ("2026-12-11T14:15:00Z", ErrorCode.outside_working_hours),  # пятница 17:15
        ("2026-12-23T14:00:00Z", None),  # последний день окна, 17:00
        ("2026-12-24T06:00:00Z", ErrorCode.outside_booking_window),
    ],
)
def test_booking_start_check_follows_rule_order(start: str, result: ErrorCode | None) -> None:
    assert booking_start_error(at(start), 60, REFERENCE_NOW) == result


def test_booking_start_check_rejects_moment_without_offset() -> None:
    with pytest.raises(ValueError, match="смещения"):
        booking_start_error(at("2026-12-11T10:00:00"), 60, REFERENCE_NOW)


@pytest.mark.parametrize("duration_minutes", [15, 30, 60, 240])
def test_booking_start_check_passes_exactly_the_free_starts(duration_minutes: int) -> None:
    for day in booking_window(REFERENCE_NOW):
        free = free_starts(day, duration_minutes, REFERENCE_NOW)
        assert isinstance(free, list)
        day_start, day_end = owner_day_bounds(day)
        moments: list[datetime] = []
        moment = day_start
        while moment < day_end:
            moments.append(moment)
            moment += timedelta(minutes=15)

        passed = [
            m for m in moments if booking_start_error(m, duration_minutes, REFERENCE_NOW) is None
        ]

        assert passed == free, day
