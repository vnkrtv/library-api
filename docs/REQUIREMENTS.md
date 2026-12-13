# Соответствие требованиям

| Требование | Реализация | Проверка |
|---|---|---|
| Python, FastAPI, Pydantic, SQLAlchemy | `app/`, `requirements.txt` | Все API-тесты |
| REST/CRUD и async | Отдельные ресурсы, async def и AsyncSession | `test_health_schema_and_async_endpoints`, CRUD |
| Автоматическая локальная БД | SQLite, Alembic в lifespan | Все fixtures, E2E, migration test |
| Миграции | Версия `0001`, upgrade/downgrade | Сравнение metadata, повторный upgrade и downgrade |
| PEP8, комментарии, декомпозиция | Controllers, usecases, CRUD, DI, models, schemas, infra, core | Ruff, docstrings и комментарии инвариантов |
| Docker Compose | API + Redis, volume, healthcheck | Статическая проверка; запуск отложен владельцем |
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
| Слои и транзакции | Usecase → CRUD, явный UnitOfWork | Прямой вызов без HTTP, откат refresh/пароля/commit |
| E2E | `examples/e2e.py` + `tests/test_e2e.py` | Отдельный Uvicorn, SQLite, TCP |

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
| Operations | health | Соединение с реальной SQLite |

Все объявленные методы API проверяются функционально. Число покрытых
методов не подменяется процентом строк; pytest-cov дополнительно измеряет
исполнение ветвей и строк. Точный результат запуска — в `VERIFICATION.md`.

Дополнительная интеграция с Google Books API не включена: в PDF она
помечена дополнительной. Отдельный UI в задании на бэкенд не требуется.
