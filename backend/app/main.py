from fastapi import FastAPI

from app.generated.models import EventType

app = FastAPI(title="Call Booking API")

event_types: list[EventType] = []


@app.get("/api/event-types", operation_id="EventTypes_list", tags=["event-types"])
def list_event_types() -> list[EventType]:
    return event_types
