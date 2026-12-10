import "@typespec/http";

using Http;

/**
 * Календарь звонков: владелец публикует типы встреч, гость записывается на слот.
 * Правила продукта — в docs/product-rules.md, doc-комментарии ссылаются на его разделы.
 */
@service(#{ title: "Call Booking API" })
@server("/", "Тот же хост, что и фронтенд")
namespace CallBooking;

/** Тип встречи, который создаёт владелец. См. docs/product-rules.md, «Каталог типов встреч». */
model EventType {
  /** Идентификатор типа встречи, его задаёт владелец. См. docs/product-rules.md, «Хранение данных». */
  id: string;

  /** Название, которое гость видит в Каталоге типов встреч. */
  title: string;

  /** Описание для гостя. */
  description: string;

  /** Длительность в минутах. См. docs/product-rules.md, «Рабочие часы, шаг сетки и длительность». */
  @minValue(15)
  durationMinutes: int32;
}

@route("/api/event-types")
@tag("guest")
interface EventTypes {
  /** Типы встреч владельца в порядке создания. См. docs/product-rules.md, «Каталог типов встреч». */
  @get list(): EventType[];
}
