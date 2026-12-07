from fastapi.testclient import TestClient

from app.main import create_app


def test_list_event_types_is_empty_on_start() -> None:
    client = TestClient(create_app(None))

    response = client.get("/api/event-types")

    assert response.status_code == 200
    assert response.json() == []
