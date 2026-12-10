import pytest
from fastapi import FastAPI

from app.main import create_app
from tests.clock import FakeClock
from tests.contract import ContractClient


@pytest.fixture
def clock() -> FakeClock:
    """Часы приложения теста, стоят на опорном моменте, пока тест их не сдвинет."""
    return FakeClock()


@pytest.fixture
def app(clock: FakeClock) -> FastAPI:
    """Приложение без фронтенда с часами `clock` и своим пустым хранилищем."""
    return create_app(None, clock)


@pytest.fixture
def client(app: FastAPI) -> ContractClient:
    """Клиент API-тестов: каждый ответ сверяется с openapi/openapi.yaml."""
    return ContractClient(app)
