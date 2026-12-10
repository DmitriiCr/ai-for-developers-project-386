import os
from pathlib import Path, PurePath
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, Request
from starlette.exceptions import HTTPException
from starlette.responses import Response
from starlette.staticfiles import StaticFiles
from starlette.types import Scope

from app.generated.models import EventType
from app.storage import Storage

api = APIRouter(prefix="/api")


def get_storage(request: Request) -> Storage:
    """Хранилище приложения, которое обрабатывает запрос."""
    return request.app.state.storage


StorageDep = Annotated[Storage, Depends(get_storage)]


@api.get("/event-types", operation_id="EventTypes_list", tags=["guest"])
def list_event_types(storage: StorageDep) -> list[EventType]:
    return storage.list_event_types()


class SpaStaticFiles(StaticFiles):
    """Сборка фронтенда: файл отдаётся как есть, любой другой путь страницы — index.html.

    Под `/api` статика не отвечает никогда: там только API и его JSON 404.
    Под `/assets` отсутствующий файл тоже 404, чтобы битая ссылка была видна.
    """

    async def get_response(self, path: str, scope: Scope) -> Response:
        first_segment = next(iter(PurePath(path).parts), "")
        if first_segment == "api":
            raise HTTPException(status_code=404)
        try:
            return await super().get_response(path, scope)
        except HTTPException as exc:
            if exc.status_code != 404 or first_segment == "assets":
                raise
        return await super().get_response("index.html", scope)


def create_app(frontend_dist: Path | None) -> FastAPI:
    """Приложение с API и, если папка сборки есть, с фронтендом (ADR 0001)."""
    app = FastAPI(title="Call Booking API")
    # Своё пустое хранилище у каждого приложения, а значит и у каждого теста (ADR 0003).
    app.state.storage = Storage()
    # API регистрируется раньше статики, чтобы `/api/...` всегда доставался ему.
    app.include_router(api)
    if frontend_dist is not None and frontend_dist.is_dir():
        app.mount("/", SpaStaticFiles(directory=frontend_dist), name="frontend")
    return app


app = create_app(Path(dist) if (dist := os.environ.get("FRONTEND_DIST")) else None)
