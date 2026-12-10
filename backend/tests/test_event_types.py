from tests.contract import ContractClient


def test_list_event_types_is_empty_on_start(client: ContractClient) -> None:
    response = client.get("/api/event-types")

    assert response.status_code == 200
    assert response.json() == []
