# Архитектура библиотеки

Организация кода основана на идее controllers → usecases → CRUD из
[fastapi-template](https://github.com/ydjin0602/fastapi-template).
## Путь запроса

```mermaid
flowchart LR
    HTTP[HTTP-запрос] --> Controller[Controller]
    DI[api/di] --> Controller
    DI --> UC[Usecase]
    Controller --> UC
    UC --> CRUD[CRUD]
    CRUD --> DB[(PostgreSQL)]
    UC --> UOW[UnitOfWork]
    UOW --> TX[фиксация / откат]
    UC --> DTO[Pydantic DTO]
    DTO --> Controller
```

| Слой | Ответственность | Пример |
|---|---|---|
| `api/v1/controllers` | HTTP-параметры, вызов сценария, ответ | `books.py` |
| `api/di` | Создание зависимостей, их время жизни, Bearer extraction | `request.py`, `usecase.py`, `security.py` |
| `usecases/<сущность>/<действие>.py` | Один бизнес-сценарий, права, транзакция, результат | `books/create.py` |
| `crud` | SQL-запросы, загрузка и запись ORM-объектов | `books.py`, `base.py` |
| `models` | ORM-модели и связи, общие для приложения | `books.py`, `associations.py` |
| `schemas` | Контракты входа и выхода, валидация | `books.py`, `auth.py` |
| `infra/database` | Engine, миграции, UnitOfWork | `session.py`, `uow.py` |
| `infra/redis` | Redis-ограничитель входа | `rate_limit.py` |
| `core` | Настройки, криптография, ошибки приложения | `exceptions.py`, `security.py` |
| `api/utils` | Преобразование ошибок в HTTP, параметры пагинации | `exception_handlers.py` |

Модели, схемы, CRUD и сценарии расположены вне `api/v1`: они не зависят
от версии HTTP-интерфейса и могут использоваться из CLI или другой версии API.

## Пример: создание книги

1. `controllers/books.py:create_book` получает валидированный `BookCreate`
   и текущего пользователя. В нём нет SQL и бизнес-правил.
2. `api/di/usecase.py` передаёт `CreateBookUsecase` общий для запроса
   `UnitOfWork`.
3. `usecases/books/create.py` открывает `async with self.uow`.
4. `usecases/books/common.py` проверяет существование всех авторов и
   категорий через соответствующие CRUD-классы.
5. `BookCRUD.create` создаёт книгу и выполняет `flush`: доступны ID и
   значения defaults, но транзакция ещё не зафиксирована.
6. Сценарий собирает `BookOut`. Выход из контекста фиксирует транзакцию;
   при любой ошибке данные откатываются.
7. Контроллер отдаёт ответ 201.

Сценарий можно вызвать напрямую:

```python
async with session_factory() as session:
    uow = UnitOfWork(session)
    result = await CreateBookUsecase(uow)(data, current_user)
```

Такой вызов проверяется в `tests/test_usecases.py`; HTTP-клиент не нужен.

## Транзакции

- Один `AsyncSession` и один `UnitOfWork` на запрос. FastAPI кэширует
  результаты dependency-функций в рамках запроса.
- Запись всегда выполняется внутри `async with self.uow` в изменяющем
  сценарии. CRUD отправляет изменения в БД, но не фиксирует транзакцию.
- Чтение при аутентификации может уже открыть транзакцию через SQLAlchemy
  autobegin. Сценарий использует эту же сессию; вложенная транзакция не нужна.
- При успешном выходе транзакция фиксируется, при исключении — откатывается.
- `IntegrityError` превращается в `Conflict`, а HTTP-адаптер отдаёт 409.
  Другие ошибки сохраняют исходный тип после отката.
- Ротация refresh-токена атомарна: удаление старой сессии и создание новой
  находятся в одном контексте. Если создание новой сессии упало, старый
  токен остаётся действительным.
- Смена пароля и отзыв refresh-сессий тоже атомарны.
- При закрытии request-сессии незавершённая транзакция чтения откатывается.

Изменяющие usecases не вызывают друг друга и не вкладывают свои контексты:
общие операции вынесены в обычные функции `common.py`.

## Зависимости и границы

DI реализован встроенным `Depends` FastAPI. Фабрики в `api/di/usecase.py`
собирают сценарии из явно объявленных зависимостей. Авторизационные сценарии
дополнительно получают настройки и лимитер. Контроллеры не создают CRUD.

- Usecases не импортируют FastAPI, Starlette или SQLAlchemy.
- CRUD не импортирует HTTP, usecases или Pydantic-схемы.
- Контроллеры не импортируют ORM, CRUD или инфраструктуру.
- Сценарии возвращают DTO; исключение — внутренний AuthenticateUsecase,
  который возвращает объект текущего пользователя другим сценариям.
- Ошибки приложения описаны без HTTP-кодов. Преобразование в status code,
  `detail`, `WWW-Authenticate` и `Retry-After` сосредоточено в HTTP-адаптере.

Это прагматичная слоистая архитектура: usecases используют конкретный
UnitOfWork и ORM-объект текущего пользователя. Дополнительные интерфейсы
репозиториев и отдельная доменная модель для учебного проекта не вводились.

## Хранение данных и запуск

[ER-схема и связи таблиц](DATABASE.md) описывают физическую модель БД,
ключи, ограничения и каскадные удаления.

PostgreSQL хранит сущности и связи. Драйвер asyncpg и AsyncSession обеспечивают
асинхронный доступ. Время в таблицах хранится как `TIMESTAMP WITH TIME ZONE` (`timestamptz`);
приложение создаёт даты в UTC, соединения с PostgreSQL используют UTC.
Compose создаёт базу при первом старте; Alembic создаёт и обновляет таблицы
до приёма HTTP-запросов. Данные сохраняются в отдельном томе `postgres-data`.

Redis хранит счётчики попыток входа с TTL. Без Redis локальный лимитер работает
в памяти одного процесса. В Compose API зависит от готовности PostgreSQL
и Redis.

`compose.dev.yaml` самостоятельно описывает только PostgreSQL и Redis
с фиксированными именами контейнеров. `compose.yaml` описывает prod
в отдельном Compose-проекте со своей сетью и томом БД.

Соответствие слоёв исходному заданию — [REQUIREMENTS.md](REQUIREMENTS.md).
