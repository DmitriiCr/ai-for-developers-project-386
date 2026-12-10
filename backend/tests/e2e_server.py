"""Точка входа сервера браузерных тестов (ADR 0006).

Запуск из `backend/`: `uvicorn tests.e2e_server:create_e2e_app --factory`.
Его делает `e2e/playwright.config.ts`. Модуль лежит вне `app/`, поэтому в
Docker-образ не попадает: подмены, которые понадобятся браузерным тестам,
в рабочем образе недоступны.
"""

import os
from pathlib import Path

from fastapi import FastAPI

from app.main import create_app


def create_e2e_app() -> FastAPI:
    """Приложение со сборкой фронтенда из обязательной переменной `FRONTEND_DIST`."""
    frontend_dist = Path(os.environ["FRONTEND_DIST"])
    if not (frontend_dist / "index.html").is_file():
        msg = f"Нет сборки фронтенда в {frontend_dist}: запустите mise run e2e"
        raise RuntimeError(msg)
    return create_app(frontend_dist)
