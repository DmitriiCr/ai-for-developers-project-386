# Что проверяют тесты Хекслета и демо проекта

Исследование к issue [#3](https://github.com/DmitriiCr/ai-for-developers-project-386/issues/3) (карта решений [#2](https://github.com/DmitriiCr/ai-for-developers-project-386/issues/2)). Дата: 2026-12-06.

## Короткий ответ

Автопроверка Хекслета **не знает ничего про API**: ни путей, ни полей, ни кодов ответов, ни сценария бронирования. Она собирает образ по `Dockerfile` из корня репозитория, запускает контейнер с `PORT=8080` и проверяет одним Playwright-тестом, что `GET /` отдаёт `200`. Всё остальное (контракт, бронирование, конфликты, тесты, трекер) проверяет наставник вручную по чек-листу. Пути, методы и поля выбираем сами.

Тесты читаемы: исходники action открыты на GitHub, а тестовый образ публичный на Docker Hub.

## Как устроена проверка

1. Workflow `.github/workflows/hexlet-check.yml` вызывает `hexlet/project-action@release` с секретом `HEXLET_ID`. Источник: файл workflow в репозитории.
2. Action запрашивает у API Хекслета (`/api/user_project_github_workflow/project_members/<id>.json`) описание проекта. Если у проекта выключен флаг `tests_on`, action пишет предупреждение `Tests will run during review step` и выходит успешно, ничего не проверив. Источник: [`src/index.js`](https://github.com/Hexlet/project-action/blob/release/src/index.js), функция `runTests`; [`src/routes.js`](https://github.com/Hexlet/project-action/blob/release/src/routes.js).
3. Иначе action скачивает образ `hexletprojects/<image_name>:latest`, копирует из него `/project` в `/var/tmp/source`, удаляет оттуда эталон `code/` и кладёт на его место весь наш репозиторий. Источник: `src/index.js`, функция `prepareProject`.
4. Затем выполняются `docker compose -f docker-compose.yml run --rm app make setup` и `docker compose -f docker-compose.yml run --rm test`. Вердикт определяется кодом выхода сервиса `test`. Источник: `src/index.js`, функция `check`.

Имя образа приходит из закрытого API Хекслета, но находится однозначно: страница демо `https://files.hexlet.app/a/2ipc5m` называется «ai development calendar slot project ru», а `__data__/spec.yml` образа [`hexletprojects/ai_assisted_development_calendar_slot_project_ru`](https://hub.docker.com/r/hexletprojects/ai_assisted_development_calendar_slot_project_ru) содержит то же название («Календарь звонков»), ту же ссылку на демо и тот же summary, что и наш `README.md`. Образ прочитан через Docker Registry API, версия `latest` от 2026-11-24.

## Что лежит в тестовом образе

Файлы `/project` в образе `hexletprojects/ai_assisted_development_calendar_slot_project_ru:latest`:

- `Makefile`: `setup` → `docker build -t calendar-slot-code:local -f code/Dockerfile code`; `code-run-compose` → `docker run --rm --name calendar-slot-code --network container:$HOSTNAME -e PORT=8080 calendar-slot-code:local`.
- `docker-compose.yml`: сервис `app` запускает `make code-run-compose`, healthcheck `curl -fsS http://localhost:8080/` каждые 2 с, до 300 попыток после `start_period: 10s`. У `app` сетевой алиас `calendar.test`. Сервис `test` ждёт `service_healthy` и выполняет `make test` (`playwright test`) с `BASE_URL=http://calendar.test:8080`.
- `playwright.config.ts`: `testDir: "__tests__"`, `timeout: 10_000`, `navigationTimeout: 5_000`, `locale: "ru-RU"`, Chromium.
- `__tests__/00-smoke.spec.ts` — единственный тест:

```ts
test("smoke: application opens", async ({ page }) => {
  const response = await page.goto("/");
  expect(response?.status()).toBe(200);
});
```

- `README.md` образа: «Проверка Хекслета собирает `code/Dockerfile`, запускает контейнер с `PORT=8080` и проверяет `GET /` с ответом `200`. Этот уровень не знает маршрутов API и структуры приложения студента».
- `__data__/checklist.md` (виден студенту) и `__data__/review-checklist.md` (для наставника) говорят то же: «Про контракт, бронирования, тесты и трекер автопроверка не знает ничего».
- `code/` — эталонное решение авторов (Node + Vite, свои пути `/api/event-types`, `/api/bookings`). Оно удаляется перед проверкой и заменяется нашим репозиторием, поэтому его пути нас ни к чему не обязывают.

## Факты, которые ограничивают проект

| # | Факт | Источник |
|---|------|----------|
| 1 | `Dockerfile` должен лежать в корне репозитория. Без него проверка падает с `open Dockerfile: no such file or directory`. | `__data__/checklist.md`; `Makefile` образа (`-f code/Dockerfile code`); шаг `__data__/steps/60-deploy.md` |
| 2 | Контекст сборки — весь корень репозитория, поэтому на сборку влияет корневой `.dockerignore`. Сборка без аргументов `--build-arg` и без указания `--target`, то есть собирается последняя стадия. | `Makefile` образа, цель `setup` |
| 3 | Контейнер запускается без команды и без томов: приложение должно стартовать само (`CMD`/`ENTRYPOINT`). | `Makefile` образа (`code-run-compose`); `60-deploy.md`; `checklist.md` |
| 4 | Порт берётся из переменной окружения `PORT`, в проверке `PORT=8080`. Тот же `PORT` использует хостинг (Render/Railway). | `Makefile` образа; `60-deploy.md` |
| 5 | Приложение должно слушать `0.0.0.0`, а не `127.0.0.1`: тест обращается к `http://calendar.test:8080` из соседнего контейнера (общая сеть через `--network container:`). Healthcheck по `localhost` прошёл бы и при `127.0.0.1`, а Playwright уже нет. | `docker-compose.yml` образа (алиас `calendar.test`, `BASE_URL`) |
| 6 | Приложение стартует без внешних зависимостей (никакой БД или другого сервиса рядом нет). | `60-deploy.md` («без внешних зависимостей, например без базы данных»); `docker-compose.yml` образа (только `app` и `test`) |
| 7 | `GET /` должен вернуть итоговый статус `200` в течение 5 секунд (`navigationTimeout`). Редиректы допустимы: Playwright берёт ответ последнего редиректа. На `/` должна отдаваться страница, а не 404 от бэкенда. | `__tests__/00-smoke.spec.ts`; `playwright.config.ts` образа |
| 8 | На старт контейнера отводится примерно 10 минут (10 с + 300 × 2 с), проверка готовности — `curl` на `/` изнутри сети контейнера. | `docker-compose.yml` образа |
| 9 | Пути API, методы, поля и коды ответов автопроверка не проверяет. Наставник сверяет ответы живого API с нашим же контрактом: «Пути, методы и поля вы выбираете сами». | `README.md` образа; `review-checklist.md`; `__data__/steps/40-spec.md` |
| 10 | Наставник проверяет, что API отвечает по контракту: пути, методы, имена полей, коды, включая ошибки данных и конфликт занятого времени. Ошибки фреймворка (невалидный JSON, неизвестный маршрут, неверный `Content-Type`) и ограничения сверх контракта поводом для возврата не служат. | `review-checklist.md`; `__data__/steps/50-implement.md` |
| 11 | Окно 14 дней, рабочие часы, часовой пояс, начало окна и шаг стартов выбираем сами, но записываем в спецификацию. Занятые слоты не должны показываться свободными. | `40-spec.md`; `review-checklist.md` |
| 12 | Конфликтный тест должен покрывать частичное наложение встреч разной длительности (пример: 60 минут в 10:00 и 30 минут в 10:30). | `50-implement.md`; `checklist.md` |
| 13 | Нужна ссылка на опубликованное приложение в `README.md`, и по ней должен проходить сценарий гостя и владельца, включая отказ повторного бронирования. В `README.md` описать, сбрасываются ли данные после перезапуска. | `60-deploy.md`; `review-checklist.md` |
| 14 | Если в `/project/tmp/artifacts/` появятся файлы, action загрузит их как артефакт `test-results`. Для нас это не требование: наш код в этот каталог ничего не пишет. | [README project-action](https://github.com/Hexlet/project-action/blob/release/README.md); `src/index.js`, `uploadArtifacts` |

## Демо проекта

Страница `https://files.hexlet.app/a/2ipc5m` — это 7 скриншотов и видео `demo.webm`. В образе лежат их исходники (`__data__/assets/demo/`): главная, каталог типов встреч, страница типа с календарём и слотами, подтверждение, успех, повторная попытка, админские «Встречи» и «Типы встреч». Это иллюстрация эталона, тестами не проверяется. Из неё видно, как эталон решил открытые вопросы: слоты с 09:00, занятые слоты показаны неактивными с пометкой «Занято», навигация «Записаться» / «Админка». В эталонном ADR записано: 09:00–18:00 UTC, окно с завтрашнего дня, шаг стартов равен длительности типа. Для нас это пример, а не требование: `40-spec.md` оставляет эти решения студенту.

Страница программы `https://ru.hexlet.io/programs/ai-for-developers` — маркетинговый лендинг. Технических требований к проверке там не нашлось.

## Состояние проверки в нашем репозитории

- Сейчас у проекта выключен `tests_on`. Все прогоны `hexlet-check` на `main` зелёные, но в логе только `Tests will run during review step` (например, run [46980329744](https://github.com/DmitriiCr/ai-for-developers-project-386/actions/runs/46980329744)). Зелёный значок пока ничего не доказывает. Когда Хекслет включит проверку, начнёт работать сценарий из раздела «Как устроена проверка».
- На ветках Dependabot `hexlet-check` падает с `Input required and not supplied: hexlet-id` (run [47036834799](https://github.com/DmitriiCr/ai-for-developers-project-386/actions/runs/47036834799)): push от Dependabot не получает обычные секреты репозитория. Workflow редактировать нельзя, это ожидаемый красный статус для PR Dependabot. Как вариант, добавить `HEXLET_ID` в Dependabot secrets — это решает человек.

## Что проверить локально

Повторить автопроверку можно так (из корня репозитория, нужен Docker):

```sh
docker build -t call-booking:check .
docker run --rm -e PORT=8080 -p 8080:8080 call-booking:check
curl -i http://localhost:8080/   # ожидаем 200
```
