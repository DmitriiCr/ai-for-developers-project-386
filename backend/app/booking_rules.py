"""Правила записи: окно записи, свободные старты и предстоящие встречи
(docs/product-rules.md, «Окно записи», «Показ слотов», «Предстоящие встречи»).

Все функции чистые и получают «сейчас» аргументом `now` (ADR 0006): модуль часов не
читает. Календарные дни и старты считает модуль времени владельца.
"""

from collections.abc import Iterable
from datetime import date, datetime, timedelta
from typing import Final, Literal, NamedTuple

from app.generated.models import Booking, ErrorCode
from app.owner_time import day_starts, grid_and_hours_error, owner_day_of, to_utc

BOOKING_WINDOW_DAYS: Final = 14
"""Длина окна записи в календарных днях, считая сегодняшний."""


class WindowDay(NamedTuple):
    """День окна записи и есть ли в нём свободные старты."""

    day: date
    has_free_slots: bool


def booking_window(now: datetime) -> list[date]:
    """Дни окна записи по возрастанию: `[D, D+13]`, где `D` — сегодня по поясу владельца."""
    today = owner_day_of(now)
    return [today + timedelta(days=offset) for offset in range(BOOKING_WINDOW_DAYS)]


def free_starts(
    day: date, duration_minutes: int, now: datetime
) -> list[datetime] | Literal[ErrorCode.outside_booking_window]:
    """Свободные старты дня по возрастанию, в UTC, или `outside_booking_window`.

    Свободен старт из перечня стартов дня строго позже `now`. Нерабочий день и день,
    где ничего не осталось, дают пустой список.
    """
    if day not in booking_window(now):
        return ErrorCode.outside_booking_window
    return _future_starts(day, duration_minutes, now)


def slot_end(start: datetime, duration_minutes: int) -> datetime:
    """Конец слота `[старт, старт + длительность)` в UTC."""
    return to_utc(start) + timedelta(minutes=duration_minutes)


def booking_start_error(start: datetime, duration_minutes: int, now: datetime) -> ErrorCode | None:
    """Старт бронирования → первая нарушенная причина или `None`, если старт допустим.

    Порядок — из docs/product-rules.md, «Ошибки API»: день старта вне окна записи
    (`outside_booking_window`) → старт прошёл, `start <= now` (`start_in_past`) → сетка
    и рабочие часы из модуля времени владельца. Бронирования проверка не смотрит:
    `slot_taken` решает хранилище. Момент без смещения — `ValueError`.
    """
    start = to_utc(start)
    if owner_day_of(start) not in booking_window(now):
        return ErrorCode.outside_booking_window
    if start <= now:
        return ErrorCode.start_in_past
    return grid_and_hours_error(start, duration_minutes)


def window_days(duration_minutes: int, now: datetime) -> list[WindowDay]:
    """Все дни окна записи по возрастанию и есть ли в каждом свободные старты."""
    return [
        WindowDay(day, has_free_slots=bool(_future_starts(day, duration_minutes, now)))
        for day in booking_window(now)
    ]


def upcoming_bookings(bookings: Iterable[Booking], now: datetime) -> list[Booking]:
    """Бронирования, которые ещё не закончились (`end > now`), по возрастанию старта.

    Идущая встреча (`start <= now < end`) в списке остаётся.
    """
    return sorted((item for item in bookings if item.end > now), key=lambda item: item.start)


def _future_starts(day: date, duration_minutes: int, now: datetime) -> list[datetime]:
    return [start for start in day_starts(day, duration_minutes) if start > now]
