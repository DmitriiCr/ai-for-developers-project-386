import os
from pathlib import Path, PurePath

from fastapi import APIRouter, FastAPI
from starlette.exceptions import HTTPException
from starlette.responses import Response
from starlette.staticfiles import StaticFiles
from starlette.types import Scope

from app.generated.models import EventType

api = APIRouter(prefix="/api")

event_types: list[EventType] = []


@api.get("/event-types", operation_id="EventTypes_list", tags=["event-types"])
def list_event_types() -> list[EventType]:
    return event_types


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
    # API регистрируется раньше статики, чтобы `/api/...` всегда доставался ему.
    app.include_router(api)
    if frontend_dist is not None and frontend_dist.is_dir():
        app.mount("/", SpaStaticFiles(directory=frontend_dist), name="frontend")
    return app


app = create_app(Path(dist) if (dist := os.environ.get("FRONTEND_DIST")) else None)
