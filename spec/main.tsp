import "@typespec/http";

using Http;

/** Календарь звонков: владелец публикует типы встреч, гость записывается на слот. */
@service(#{ title: "Call Booking API" })
@server("/", "Тот же хост, что и фронтенд")
namespace CallBooking;

/** Тип встречи, который создаёт владелец. */
model EventType {
  /** Идентификатор типа встречи. */
  id: string;

  /** Название, например «Консультация». */
  title: string;

  /** Описание для гостя. */
  description: string;

  /** Длительность в минутах, кратна 15. */
  @minValue(15)
  durationMinutes: int32;
}

@route("/api/event-types")
@tag("event-types")
interface EventTypes {
  /** Список типов встреч. */
  @get list(): EventType[];
}
