# AGENTS.md

Календарь звонков: TypeSpec-контракт, бэкенд на FastAPI, фронтенд на Vite + React. Требования к продукту описаны в `README.md`.

## Структура

- `spec/` — контракт API на TypeSpec (`main.tsp`). Источник правды для API.
- `openapi/openapi.yaml` — OpenAPI, сгенерированный из `spec/`.
- `backend/` — FastAPI, Python 3.14, зависимости через uv (`pyproject.toml`, `uv.lock`).
- `frontend/` — Vite + React + TypeScript, зависимости через pnpm.
- `mise.toml` — версии всех инструментов и задачи. `hk.pkl` — git-хуки и набор проверок.

## Команды

- `mise install`, затем `mise run setup` — инструменты, зависимости и git-хуки.
- `mise run check` — все проверки, тот же набор, что запускает CI. Изменение не готово, пока эта команда не проходит.
- `mise run fix` — безопасные автоисправления (форматирование, часть правил линтеров).
- `mise run generate` — пересобрать всё, что генерируется из контракта.
- `mise run test` — тесты бэкенда.

## Сгенерированные файлы

Эти файлы никогда не правятся вручную. Меняйте `spec/main.tsp` и запускайте `mise run generate`:

- `openapi/openapi.yaml`
- `frontend/src/api/schema.d.ts`
- `backend/app/generated/`

CI пересобирает их (`mise run generate:check`) и падает, если результат отличается от закоммиченного.

## Коммиты

Формат [Conventional Commits](https://www.conventionalcommits.org/): `<type>(<scope>): <описание>`. Хук `commit-msg` и CI проверяют заголовок через commitlint. По этим заголовкам release-please будет считать версию и changelog.

- `feat:` — новая функциональность (minor).
- `fix:` — исправление ошибки (patch).
- `feat!:` или строка `BREAKING CHANGE:` в теле — ломающее изменение (major).
- `docs:`, `test:`, `refactor:`, `build:`, `ci:`, `chore:`, `style:`, `perf:` — без релиза.

Один коммит — одна тема.

## Правила проверок

- Не отключайте правило линтера и не ослабляйте проверку, чтобы изменение прошло. Исключение должно быть узким (один путь и одно правило), содержать причину в комментарии и требует решения человека.
- Не используйте `git commit --no-verify`: CI всё равно запустит те же проверки.
- Не редактируйте `.github/workflows/hexlet-check.yml` — его генерирует Хекслет.
- Actions в workflow закрепляются по полному SHA коммита с комментарием версии.

## Agent skills

### Issue tracker

Задачи и спецификации живут в GitHub Issues этого репозитория, работа через `gh`. См. `docs/agents/issue-tracker.md`.

### Triage labels

Стандартные метки: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. См. `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` и `docs/adr/` в корне. См. `docs/agents/domain.md`.
