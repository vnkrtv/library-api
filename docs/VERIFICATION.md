# Протокол проверки

Дата: 13 декабря 2026 года. Среда: Linux, Python 3.10.12, отдельное `.venv`.

| Проверка | Результат |
|---|---|
| `python -m pytest -q` | 64 passed, включая E2E через настоящий HTTP |
| Покрытие строк | 694/695 |
| Покрытие ветвей | 79/82 |
| Совокупное покрытие | 99.49% при пороге 90% |
| `ruff check .` | Успешно |
| `ruff format --check .` | Изменений не требуется |
| `python -m pip check` | No broken requirements found |
| `docker compose config --quiet` | Успешно, без запуска контейнеров |
| Миграция | upgrade на пустой БД, повторный upgrade, downgrade и сравнение с ORM прошли |

Функционально проверены все 33 объявленные операции API, включая health.
Для привязки требований к тестам см. `REQUIREMENTS.md`.

В pytest-cov включены `concurrency = ["thread", "greenlet"]`: async SQLAlchemy
использует greenlet; без этой настройки трассировка теряет исполняемые строки
после await. Это настройка измерения, а не исключение бизнес-кода из покрытия.
См. [документацию coverage](https://coverage.readthedocs.io/en/latest/commands/cmd_run.html).

В запуске остаётся одно DeprecationWarning внутри зависимости FastAPI:
импорт старого имени модуля OpenTelemetry. На результат проверок не влияет.

## Что не проверялось

- Docker build, старт контейнеров и E2E внутри Compose: пользователь разрешил
  только установку в venv, без сборки Docker-образов.
- Настоящий Redis Server: его не устанавливали и не запускали. Lua, TTL,
  лимит запросов, отказ Redis и lifecycle проверены с fakeredis.
- Публикация на GitHub/GitLab: удалённый репозиторий не задан.
- Производственная нагрузка и публичное размещение: это учебный локальный API.

Для завершения контейнерной проверки после отдельного разрешения:

```bash
docker compose up --build -d
.venv/bin/python examples/e2e.py --base-url http://127.0.0.1:8000
docker compose down
```
