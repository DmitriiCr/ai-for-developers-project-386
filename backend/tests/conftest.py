import pytest
from fastapi import FastAPI

from app.main import create_app
from tests.contract import ContractClient


@pytest.fixture
def app() -> FastAPI:
    """Приложение без фронтенда со своим пустым хранилищем."""
    return create_app(None)


@pytest.fixture
def client(app: FastAPI) -> ContractClient:
    """Клиент API-тестов: каждый ответ сверяется с openapi/openapi.yaml."""
    return ContractClient(app)
