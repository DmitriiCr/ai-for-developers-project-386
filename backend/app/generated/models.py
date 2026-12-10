# Code generated from openapi/openapi.yaml by mise run generate. DO NOT EDIT.

from datetime import date as date_aliased
from enum import StrEnum
from typing import Annotated

from pydantic import AwareDatetime, BaseModel, Field


class BookingWindowDay(BaseModel):
    date: Annotated[
        date_aliased,
        Field(
            description="Календарный день по поясу владельца. См. docs/product-rules.md, «Время и часовой пояс»."
        ),
    ]
    hasFreeSlots: Annotated[
        bool,
        Field(
            description="Есть ли в этот день свободные старты для типа встречи. См. docs/product-rules.md, «Показ слотов»."
        ),
    ]


class ErrorCode(StrEnum):
    validation_error = "validation_error"
    event_type_not_found = "event_type_not_found"
    outside_booking_window = "outside_booking_window"
    start_in_past = "start_in_past"
    start_off_grid = "start_off_grid"
    outside_working_hours = "outside_working_hours"
    slot_taken = "slot_taken"
    event_type_id_taken = "event_type_id_taken"
    not_found = "not_found"
    method_not_allowed = "method_not_allowed"
    internal_error = "internal_error"


class EventType(BaseModel):
    id: Annotated[
        str,
        Field(
            description="Идентификатор типа встречи, его задаёт владелец. См. docs/product-rules.md, «Типы встреч владельца».",
            max_length=64,
            min_length=1,
            pattern="^[a-z0-9]+(-[a-z0-9]+)*$",
        ),
    ]
    title: Annotated[
        str,
        Field(
            description="Название, которое гость видит в Каталоге типов встреч; не из одних пробелов. См. docs/product-rules.md, «Типы встреч владельца».",
            max_length=100,
            min_length=1,
            pattern="\\S",
        ),
    ]
    description: Annotated[
        str,
        Field(
            description="Описание для гостя, может быть пустым. См. docs/product-rules.md, «Типы встреч владельца».",
            max_length=1000,
        ),
    ]
    durationMinutes: Annotated[
        int,
        Field(
            description="Длительность в минутах. См. docs/product-rules.md, «Рабочие часы, шаг сетки и длительность».",
            ge=15,
            le=240,
            multiple_of=15,
        ),
    ]


class FieldError(BaseModel):
    field: Annotated[str, Field(description="Имя поля или параметра запроса.")]
    message: Annotated[str, Field(description="Текст для разработчика.")]


class OwnerProfile(BaseModel):
    name: Annotated[
        str, Field(description="Имя владельца в именительном падеже, его показывает шапка гостя.")
    ]
    timeZone: Annotated[
        str,
        Field(
            description="Пояс владельца, IANA-имя. См. docs/product-rules.md, «Время и часовой пояс»."
        ),
    ]


class Slot(BaseModel):
    start: Annotated[
        AwareDatetime,
        Field(
            description="Момент старта в UTC. См. docs/product-rules.md, «Время и часовой пояс»."
        ),
    ]


class ApiError(BaseModel):
    code: Annotated[ErrorCode, Field(description="Код ошибки, по нему интерфейс выбирает текст.")]
    message: Annotated[
        str, Field(description="Текст для разработчика, интерфейс его не показывает.")
    ]
    fields: Annotated[
        list[FieldError] | None, Field(description="Нарушения схемы, только у `validation_error`.")
    ] = None
