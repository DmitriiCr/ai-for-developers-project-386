"""Дни окна записи через API: docs/product-rules.md, «Окно записи», «Показ слотов».

Часы стоят на опорном моменте: четверг `2026-12-10`, 12:00 по Москве.
"""

from datetime import UTC, datetime
from typing import Any

import pytest

from tests.clock import FakeClock
from tests.contract import ContractClient
from tests.test_api_errors import assert_api_error

CONSULTATION: dict[str, Any] = {
    "id": "consultation",
    "title": "Консультация",
    "description": "",
    "durationMinutes": 60,
}


@pytest.fixture
def consultation(client: ContractClient) -> str:
    response = client.post("/api/owner/event-types", json=CONSULTATION)
    assert response.status_code == 201
    return CONSULTATION["id"]


def test_days_are_fourteen_window_days_with_weekends_inactive(
    client: ContractClient, consultation: str
) -> None:
    response = client.get(f"/api/event-types/{consultation}/days")

    assert response.status_code == 200
    days = response.json()
    assert [day["date"] for day in days] == [f"2026-12-{number}" for number in range(10, 24)]
    assert [day["date"] for day in days if not day["hasFreeSlots"]] == [
        "2026-12-12",
        "2026-12-13",
        "2026-12-19",
        "2026-12-20",
    ]


def test_window_starts_next_day_at_owner_midnight(
    client: ContractClient, clock: FakeClock, consultation: str
) -> None:
    clock.now = datetime(2026, 12, 10, 21, 0, tzinfo=UTC)

    days = client.get(f"/api/event-types/{consultation}/days").json()

    assert days[0]["date"] == "2026-12-11"
    assert days[-1]["date"] == "2026-12-24"
    assert len(days) == 14


def test_today_is_inactive_when_no_future_starts_remain(
    client: ContractClient, clock: FakeClock, consultation: str
) -> None:
    # 17:00 по Москве: последний старт на 60 минут уже не в будущем.
    clock.now = datetime(2026, 12, 10, 14, 0, tzinfo=UTC)

    days = client.get(f"/api/event-types/{consultation}/days").json()

    assert days[0] == {"date": "2026-12-10", "hasFreeSlots": False}
    assert days[1] == {"date": "2026-12-11", "hasFreeSlots": True}


def test_days_of_unknown_event_type_are_not_found(
    client: ContractClient, consultation: str
) -> None:
    assert_api_error(client.get("/api/event-types/short-call/days"), 404, "not_found")


def test_days_of_event_type_id_off_format_are_validation_error(client: ContractClient) -> None:
    response = client.get("/api/event-types/Consultation/days")

    assert_api_error(response, 422, "validation_error", ["eventTypeId"])
