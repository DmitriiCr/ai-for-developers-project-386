# Ошибки TypeSpec в генераторах клиента и моделей бэкенда

Исследование к [#10](https://github.com/DmitriiCr/ai-for-developers-project-386/issues/10). Вопрос: как ответы с ошибками из `spec/main.tsp` (`@error`, union возвращаемых типов, коды 409 и 422) проходят в `openapi/openapi.yaml`, `frontend/src/api/schema.d.ts` с `openapi-fetch` и `backend/app/generated/models.py`, что теряется и совпадает ли это с тем, как FastAPI отдаёт 422.

Здесь только факты и варианты. Решение о форме ошибок принимается в тикете контракта.

## Версии и метод

Версии из lock-файлов на момент исследования: `@typespec/compiler`, `@typespec/http`, `@typespec/openapi3` 1.18.0; `openapi-typescript` 7.13.0; `openapi-fetch` 0.17.0 (`openapi-typescript-helpers` 0.1.0); `datamodel-code-generator` 0.107.0; FastAPI 0.165.0.

Эксперимент: во временную копию `spec/main.tsp` добавлены `POST /api/bookings` с ответами `201 | ConflictError (409) | OverlapError (409) | ValidationError (422) | GenericError (@error без кода)`, затем `mise run generate`, проверка типов `tsc` на пробном вызове `api.POST` и прогон пробного FastAPI-приложения через `TestClient`. Все изменения откачены, в репозиторий не попали.

Пробный фрагмент контракта:

```typespec
@error
model ConflictError {
  @statusCode _: 409;
  code: "slot_taken";
  message: string;
}

@error
model GenericError {
  message: string;
}

@post create(@body body: BookingRequest): {
  @statusCode _: 201;
  @body booking: Booking;
} | ConflictError | OverlapError | ValidationError | GenericError;
```

## 1. TypeSpec → OpenAPI

- Каждый вариант union возвращаемого типа становится отдельным ответом под своим кодом из `@statusCode`. Наблюдение: в `responses` появились `'201'`, `'409'`, `'422'`.
- `@error`-модель без `@statusCode` становится ответом `default` с описанием «An unexpected error response.». Источник: в `@typespec/http` при отсутствии кода у error-модели ставится `"*"` ([responses.ts](https://github.com/microsoft/typespec/blob/main/packages/http/src/responses.ts)), эмиттер openapi3 превращает его в `default`.
- Сам признак `@error` в OpenAPI не попадает: нет расширения `x-...`, схема ошибки в `components/schemas` выглядит как любая другая модель. Его единственные видимые следствия: код `default`, если код не задан, и источник описания ответа (`@errorsDoc` вместо `@returnsDoc`). Определение декоратора: [decorators.tsp](https://github.com/microsoft/typespec/blob/main/packages/compiler/lib/std/decorators.tsp), справка: [built-in decorators](https://typespec.io/docs/standard-library/built-in-decorators/).
- Свойство `@statusCode _` — метаданные, из схемы модели оно удаляется. Код ответа живёт только в `paths.*.responses`, не в `components/schemas`.
- Две error-модели с одним кодом (409 `ConflictError` и 409 `OverlapError`) сливаются в один ответ со схемой `anyOf: [ConflictError, OverlapError]`. Описание ответа берётся из doc-комментария первой модели («Слот занят.»), описание второй теряется. Дискриминатор (`discriminator`) не генерируется.
- Doc-комментарий модели становится `description` схемы и описанием ответа.
- Литерал `code: "slot_taken"` становится `type: string, enum: [slot_taken]`.
- `vacuum lint` на результате: 0 ошибок, только предупреждения про отсутствие примеров и описаний.

## 2. OpenAPI → `schema.d.ts` и `openapi-fetch`

- `openapi-typescript` переносит каждый код как есть: в `operations["Bookings_create"]["responses"]` ключи `201`, `409`, `422`, `default`. Ответ 409 с `anyOf` становится `ConflictError | OverlapError`. Литерал остаётся литералом: `code: "slot_taken"`. Здесь ничего не теряется.
- В `openapi-fetch` поле `error` имеет тип объединения тел **всех** ошибочных ответов: коды 4xx, 5xx и `default` ([openapi-fetch](https://openapi-ts.dev/openapi-fetch/), типы `ErrorStatus` и `ErrorResponse` в [openapi-typescript-helpers](https://github.com/openapi-ts/openapi-typescript/blob/main/packages/openapi-typescript-helpers/src/index.ts), `FetchResponse` в [openapi-fetch](https://github.com/openapi-ts/openapi-typescript/blob/main/packages/openapi-fetch/src/index.d.ts)). В эксперименте `error` получил тип `ConflictError | OverlapError | ValidationError | GenericError`.
- **Связь «код → тело» в типе `error` теряется.** `response` — обычный `Response`, `status` у него `number`. Проверка `response.status === 409` не сужает `error`: `tsc` выдал `Property 'code' does not exist on type '{ message: string; }'` внутри такой ветки.
- Сужение работает только по форме тела: `'detail' in error` сузил до `ValidationError`. Если у всех ошибок есть общее поле-литерал (`code`), `switch (error.code)` даёт полноценное сужение. Если у одной из ошибок такого поля нет (как у `GenericError`), обращение к `error.code` не компилируется, пока не отсечь её проверкой `in`.
- Ответ `default` тоже входит в `error`. Описанная схема `default` расширяет union у каждой операции, где она есть.

## 3. OpenAPI → `backend/app/generated/models.py`

- `datamodel-codegen` с текущими флагами из `mise.toml` генерирует модели только из `components/schemas` (область по умолчанию `--openapi-scopes schemas`, см. `datamodel-codegen --help` и [репозиторий](https://github.com/koxudaxi/datamodel-code-generator)). Получились обычные `BaseModel`: `ConflictError`, `OverlapError`, `ValidationError`, `ValidationErrorItem`, `GenericError`.
- **Теряется всё, что лежит в `paths`:** какой код у какой ошибки, какие ошибки возвращает какая операция, union `ConflictError | OverlapError` для 409, ответ `default`. В моделях нет ни признака «это ошибка», ни кода статуса. Эту связь бэкенд обязан повторить вручную в `responses=` декоратора маршрута и в коде, который формирует ответ.
- Литерал из одного значения стал отдельным классом `StrEnum` с именем по полю: `class Code(StrEnum): slot_taken`, у второй модели `class Code1(StrEnum): overlap`. Имена `Code`, `Code1` нестабильны: зависят от порядка схем и меняются при добавлении новой ошибки. Варианты обхода, оба без правки сгенерированных файлов:
  - флаг `--enum-field-as-literal one` (литерал из одного значения становится `Literal["slot_taken"]`) или `all`;
  - именованный enum или union в TypeSpec (например, один `union ErrorCode { "slot_taken", "overlap" }` для поля `code`), тогда у класса стабильное имя из контракта.
- Описание схемы (`description`) в docstring класса не попадает без флага `--use-schema-description`. Описания полей переносятся в `Field(description=...)`, как сейчас у `EventType`.
- `loc: (string | int32)[]` стал `list[str | int]`, `utcDateTime` стал `AwareDatetime`. Наивная дата без часового пояса в запросе даёт 422 `timezone_aware` (проверено в пробе).

## 4. Как FastAPI отдаёт ошибки по умолчанию

### 422 от валидации запроса

- Обработчик по умолчанию отдаёт `422` с телом `{"detail": jsonable_encoder(exc.errors())}` ([exception_handlers.py](https://github.com/fastapi/fastapi/blob/master/fastapi/exception_handlers.py), [Handling Errors](https://fastapi.tiangolo.com/tutorial/handling-errors/)).

- Реальное тело из пробы (Pydantic v2) содержит поля `type`, `loc`, `msg`, `input` и иногда `ctx`:

  ```json
  {"detail": [{"type": "string_too_long", "loc": ["body", "guestName"],
    "msg": "String should have at most 100 characters", "input": "xxx…",
    "ctx": {"max_length": 100}}]}
  ```

- В свою OpenAPI-схему FastAPI добавляет 422 сам, если у маршрута есть параметры или тело и ни `422`, ни `4XX`, ни `default` не объявлены. Схемы называются `HTTPValidationError` (`detail: ValidationError[]`, поле `detail` **не обязательное**) и `ValidationError` (обязательные `loc`, `msg`, `type`; необязательные `input` без типа и `ctx: object`). Источник: `validation_error_definition` и `validation_error_response_definition` в [openapi/utils.py](https://github.com/fastapi/fastapi/blob/master/fastapi/openapi/utils.py).

- Значения `msg` и `type` — английские тексты и коды Pydantic. Для интерфейса на русском их придётся переводить на фронтенде по `type` и `loc` или заменить обработчик.

### Ошибки из `HTTPException`

- `raise HTTPException(409, detail=...)` всегда оборачивает тело в `{"detail": ...}`. В пробе `detail={"code": "slot_taken", "message": "занят"}` дал `{"detail": {"code": "slot_taken", "message": "занят"}}`. Это **не совпадает** с моделью `ConflictError` из контракта, где `code` и `message` лежат на верхнем уровне.
- `responses={409: {"model": ConflictError}}` только документирует ответ в OpenAPI FastAPI. Сериализацию по этой модели FastAPI не делает. Документация прямо требует вернуть `JSONResponse` самому ([Additional Responses](https://fastapi.tiangolo.com/advanced/additional-responses/)).

### Можно ли описать форму 422 в контракте

Да. Форма FastAPI выражается в TypeSpec без потерь, кроме необязательных полей с произвольным типом:

```typespec
model ValidationError {
  loc: (string | int32)[];
  msg: string;
  type: string;
  input?: unknown;
  ctx?: Record<unknown>;
}

@error
model HTTPValidationError {
  @statusCode _: 422;
  detail: ValidationError[];
}
```

В эксперименте `loc` превратился в `anyOf [string, integer(int32)]`, то есть в ту же форму, что у FastAPI (у FastAPI без `format: int32`). Поле `detail` в контракте можно сделать обязательным: обработчик по умолчанию отдаёт его всегда, схема FastAPI просто этого не требует.

**Риск совпадения имён.** FastAPI кладёт свои схемы в `components/schemas` под именами `ValidationError` и `HTTPValidationError` и делает это через `definitions.update(...)`. Если в контракте под именем `ValidationError` лежит другая форма (например, конверт с `detail`, как в эксперименте) и у какого-то маршрута 422 не объявлен, OpenAPI самого FastAPI получит две разные схемы под одним именем, и одна перезапишет другую. Отсюда два безопасных варианта: назвать модели в контракте ровно как у FastAPI (`HTTPValidationError` и `ValidationError` с той же формой) или выбрать имена, которые с ними не пересекаются.

Сейчас в проекте нет проверки, что `app.openapi()` совпадает с `openapi/openapi.yaml`. Без неё расхождение формы ошибок между контрактом и рантаймом найдётся только тестами на конкретные ответы.

## 5. Сводка: что поддерживается и что теряется

| Что | OpenAPI | `schema.d.ts` / `openapi-fetch` | `models.py` |
| --- | --- | --- | --- |
| Код статуса ошибки | есть (`paths`) | есть в `operations`, но не в типе `error` | теряется |
| Признак `@error` | теряется (только `default`, если кода нет) | — | теряется |
| Несколько ошибок с одним кодом | `anyOf`, без дискриминатора, описание первой | union | отдельные модели, union теряется |
| Литерал `code` | `enum` из одного значения | литерал | `StrEnum` с именем `Code`, `Code1`… |
| Doc-комментарий модели | `description` | JSDoc | теряется без `--use-schema-description` |
| Форма 422 FastAPI | описывается | описывается | описывается |

## 6. Варианты для решения в тикете контракта

Ни один вариант здесь не выбран.

**A. Ошибка 422 — форма FastAPI как есть.** Описать в контракте `HTTPValidationError` и `ValidationError` с теми же именами и полями, что у FastAPI. Бэкенд ничего не переопределяет, контракт и рантайм совпадают по построению. Минусы: английские `msg` от Pydantic, `loc` с префиксом `body`, клиенту нужен разбор `loc` для привязки ошибки к полю формы.

**B. Ошибка 422 — своя форма.** Описать в контракте свою модель (например, `{ code, message, fields: [{ field, message }] }`) и переопределить обработчик `RequestValidationError` в FastAPI. Плюсы: единая форма со всеми остальными ошибками, тексты на русском. Минусы: ручной код обработчика, а маршруты FastAPI по-прежнему будут дописывать в свою OpenAPI 422 со схемой по умолчанию, если в `responses=` 422 не объявлен.

**C. Бизнес-ошибки (409 и подобные) — плоское тело с полем-дискриминатором.** Все `@error`-модели получают общее поле `code` со строковым литералом (или одну модель с `code: union`). На фронтенде `switch (error.code)` сужает тип, хотя `openapi-fetch` не сужает по `status`. На бэкенде ответ формирует `JSONResponse` или свой обработчик исключения, а не `HTTPException` (иначе тело уедет в `detail`). Если выбран вариант A, у 422 поля `code` нет, и её придётся отсекать проверкой `'detail' in error`.

**D. Бизнес-ошибки — тело в стиле `HTTPException`.** Описать в контракте конверт `{ detail: ... }`, чтобы `raise HTTPException(409, detail=...)` совпадал с контрактом без своего кода. Минусы: дополнительный уровень вложенности в каждом ответе, и у всех ошибок поле `detail` разной формы, что усложняет сужение на фронтенде.

**E. Ответ `default`.** Либо объявлять общую `@error`-модель без кода (она попадёт в `default` и в union `error` у каждой операции), либо не объявлять и считать необъявленные коды неожиданными. От этого зависит, нужно ли фронтенду обрабатывать «прочие» ошибки по типу.

Сопутствующие настройки, которые стоит решить вместе с формой ошибок:

- флаг `--enum-field-as-literal one` в `mise.toml` или именованные enum в контракте, чтобы не было классов `Code`, `Code1`;
- флаг `--use-schema-description`, если doc-комментарии ошибок нужны в коде бэкенда;
- тест, сравнивающий `app.openapi()` с `openapi/openapi.yaml` (например, через уже установленный `oasdiff`), если нужна гарантия совпадения контракта и рантайма.
