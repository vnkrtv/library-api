# Соответствие требованиям

Основание: тема № 9 «Электронная библиотека» из документа
«Информация об итоговых проектах 2026» и требования итогового задания
дисциплины «Язык Python для разработчиков».

| Требование | Реализация | Проверка |
|---|---|---|
| Python, FastAPI, Pydantic, SQLAlchemy | `app/`, `requirements.txt` | Все API-тесты |
| REST/CRUD и async | Отдельные ресурсы, async def и AsyncSession | `test_health_schema_and_async_endpoints`, CRUD |
| Автоматическая локальная БД | PostgreSQL создаёт БД в Compose, Alembic создаёт таблицы в lifespan | Все fixtures, E2E, migration test |
| Миграции | Версия `0001`, upgrade/downgrade | Сравнение metadata, повторный upgrade и downgrade |
| PEP8, комментарии, декомпозиция | Controllers, usecases, CRUD, DI, models, schemas, infra, core | Ruff, docstrings и комментарии инвариантов |
| Docker Compose | API + PostgreSQL + Redis, постоянный том, healthchecks | `docker compose config --quiet`, запуск по README |
| README и воспроизводимый запуск | `README.md`, точные зависимости | Локальный запуск и E2E |
| 3НФ | Отдельные сущности и связующие таблицы | ORM/DDL, FK, UNIQUE, CHECK, тесты каскадов |
| Поиск/фильтры/пагинация книг | title, author, category_id, годы | `test_search_filters_pagination` |
| Авторы, категории, книги CRUD | `/authors`, `/categories`, `/books` | `test_catalog_crud`, ошибки и права |
| Регистрация/вход/смена пароля/refresh | `/auth/*` | `test_auth.py` |
| Избранное и прочитанное | `/favorites`, статусы | `test_private_favorites` |
| Отзывы и рейтинг | `/books/{id}/reviews`, `/reviews/{id}` | `test_reviews_ratings_and_cascade` |
| Чтение книги | `/books/{id}/content` | CRUD и E2E |
| Рекомендации по прочитанному | SQL контентная модель | `test_recommendations`, E2E |
| Redis и таймеры | TTL лимита входа | fakeredis Lua, истечение окна, сбой Redis |
| Защита от SQL-инъекций | ORM-параметры и фиксированная сортировка | Инъекция в поиск, валидация логина |
| Невалидные данные | Pydantic и DB constraints | Параметризованные тесты 422/409 |
| Слои и транзакции | Usecase → CRUD, явный UnitOfWork | Прямой вызов без HTTP, откат refresh, пароля и неуспешной фиксации |
| E2E | `examples/e2e.py` + `tests/test_e2e.py` | Отдельный Uvicorn, PostgreSQL, TCP |

## Функциональное покрытие методов

| Группа | Успешные операции | Негативные сценарии |
|---|---|---|
| Auth | register, login, refresh, me, password | Дубликат, слабые/невалидные поля, неверный пароль, просроченный JWT/refresh, чужие claims, повторный refresh, отзыв после смены пароля, rate limit |
| Authors | create, list, get, patch, delete | Чужой владелец, без токена, 404, пустое имя, неверный год, удаление связанного автора |
| Categories | create, list, get, patch, delete | Те же права, дубликат после нормализации, пустое имя, 404, удаление используемой категории |
| Books | create, list, get, patch, delete, content | Пустые/повторные/несуществующие связи, null, пустой PATCH, неверный год/сортировка/пагинация, 403, 404, 401 |
| Favorites | create, list, get, patch, delete | Дубликат, чужой список и объект, неизвестная книга, неверный статус |
| Reviews | create, list, get, patch, delete | Дубликат, рейтинг вне 1–5, дробь/bool, пустой текст, чужой автор, 404 |
| Recommendations | get | Нет истории, нет кандидатов, исключение избранного, изоляция профилей |
| Operations | health, metrics | Соединение с PostgreSQL; формат и корректность метрик, ошибки и отмена запросов |

Все объявленные методы API проверяются функционально. Число покрытых
методов не подменяется процентом строк; pytest-cov дополнительно измеряет
исполнение ветвей и строк с порогом 90%.

Дополнительная интеграция с Google Books API не включена: в PDF она
помечена дополнительной. Отдельный UI в задании на бэкенд не требуется.

## Сопоставление структуры с заданием

В задании рекомендованы `api/`, `core/`, `models/`, `schemas/`, `services/`,
`db/`, а также отдельные каталоги миграций, тестов и примеров.

| Каталог в задании | Каталог проекта | Назначение |
|---|---|---|
| `api/` | `app/api/v1/controllers/`, `app/api/router.py` | Асинхронные REST-эндпоинты и маршруты |
| `core/` | `app/core/` | Настройки, пароли, JWT, прикладные ошибки |
| `models/` | `app/models/` | SQLAlchemy-модели, связи и ограничения в 3НФ |
| `schemas/` | `app/schemas/` | Pydantic-валидация входных данных и моделей ответа |
| `services/` | `app/usecases/` | Бизнес-логика: отдельный класс на действие, проверка прав, границы транзакции |
| `db/` | `app/crud/`, `app/infra/database/` | SQL-запросы, подключение, сессии, UnitOfWork |
| Alembic | `alembic/` | Создание и изменение структуры PostgreSQL |
| PyTest | `tests/` | API, валидация, бизнес-логика, транзакции, миграции и E2E |
| Examples | `examples/e2e.py` | Сквозной сценарий через HTTP |

Дополнительно `app/api/di/` собирает зависимости, `app/api/utils/` преобразует
ошибки в HTTP-ответы, `app/infra/redis/` реализует таймеры ограничения входа.
Такое разделение соответствует организации
[fastapi-template](https://github.com/ydjin0602/fastapi-template).

## Критерии оценивания

| Критерий задания | Где реализован |
|---|---|
| Функциональность выбранного бэкенда — 0–4 балла | Контроллеры, usecases и CRUD библиотеки; матрица функций выше |
| Не менее 90% методов API покрыты функциональными тестами — 0–2 балла | `tests/test_auth.py`, `test_catalog.py`, `test_reading.py`, `test_infrastructure.py`; все группы методов перечислены выше |
| Модель данных в 3НФ — 0–1 балл | `app/models/`, `alembic/`, описание связей в README |
| Обработка невалидного ввода — 0–1 балл | Pydantic-схемы, ограничения БД, HTTP-адаптер ошибок, негативные тесты |

Для сдачи нужна ссылка на репозиторий с исходниками и README. Секреты,
виртуальное окружение и содержимое БД в репозиторий не включаются.
