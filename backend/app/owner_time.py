"""Время владельца: единственное место, где известен Пояс владельца.

Правила: docs/product-rules.md, раздел «Время и часовой пояс», и ADR 0002.
Смещение вычисляется из IANA-имени. Модуль не читает пояс процесса (`TZ`)
и не берёт «сейчас»: текущий момент передаёт вызывающий код.
Все возвращаемые моменты — aware `datetime` в UTC.
"""

from datetime import UTC, date, datetime, time, timedelta
from typing import Final
from zoneinfo import ZoneInfo

OWNER_TIME_ZONE_NAME: Final = "Europe/Moscow"
OWNER_TIME_ZONE: Final = ZoneInfo(OWNER_TIME_ZONE_NAME)


def to_utc(moment: datetime) -> datetime:
    """Момент с любым смещением → тот же момент в UTC.

    Момент без смещения отклоняется: его пояс пришлось бы угадывать.
    """
    if moment.utcoffset() is None:
        msg = f"Момент без смещения: {moment.isoformat()}"
        raise ValueError(msg)
    return moment.astimezone(UTC)


def owner_local_to_utc(day: date, time_of_day: time) -> datetime:
    """День и время по поясу владельца → момент UTC."""
    return datetime.combine(day, time_of_day, tzinfo=OWNER_TIME_ZONE).astimezone(UTC)


def owner_day_bounds(day: date) -> tuple[datetime, datetime]:
    """Календарный день владельца → полуинтервал моментов UTC `[начало, конец)`."""
    return owner_local_to_utc(day, time.min), owner_local_to_utc(day + timedelta(days=1), time.min)


def owner_day_of(moment: datetime) -> date:
    """Момент → календарный день владельца, к которому он относится."""
    return to_utc(moment).astimezone(OWNER_TIME_ZONE).date()
