# Code generated from openapi/openapi.yaml by mise run generate. DO NOT EDIT.

from typing import Annotated

from pydantic import BaseModel, Field


class EventType(BaseModel):
    id: Annotated[
        str,
        Field(
            description="Идентификатор типа встречи, его задаёт владелец. См. docs/product-rules.md, «Хранение данных»."
        ),
    ]
    title: Annotated[
        str, Field(description="Название, которое гость видит в Каталоге типов встреч.")
    ]
    description: Annotated[str, Field(description="Описание для гостя.")]
    durationMinutes: Annotated[
        int,
        Field(
            description="Длительность в минутах. См. docs/product-rules.md, «Рабочие часы, шаг сетки и длительность».",
            ge=15,
        ),
    ]
