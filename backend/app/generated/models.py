# Code generated from openapi/openapi.yaml by mise run generate. DO NOT EDIT.

from typing import Annotated

from pydantic import BaseModel, Field


class EventType(BaseModel):
    id: Annotated[str, Field(description="Идентификатор типа встречи.")]
    title: Annotated[str, Field(description="Название, например «Консультация».")]
    description: Annotated[str, Field(description="Описание для гостя.")]
    durationMinutes: Annotated[int, Field(description="Длительность в минутах, кратна 15.", ge=15)]
