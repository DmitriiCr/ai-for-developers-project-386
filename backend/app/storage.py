"""Хранилище в памяти процесса (docs/product-rules.md, «Хранение данных», ADR 0003).

Хранилище создаёт фабрика приложения, у каждого приложения своё. Все операции
идут под одной блокировкой: чтение отдаёт снимок, а запись (появится вместе с
созданием типов встреч и бронирований) проверяет и вставляет одной операцией.
"""

import threading

from app.generated.models import EventType


class Storage:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        # dict хранит порядок вставки, это и есть порядок создания.
        self._event_types: dict[str, EventType] = {}

    def list_event_types(self) -> list[EventType]:
        """Снимок типов встреч в порядке создания."""
        with self._lock:
            return list(self._event_types.values())
