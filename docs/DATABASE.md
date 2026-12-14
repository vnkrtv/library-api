# Схема базы данных

База данных — PostgreSQL. Схема определяется моделями `app/models/`
и исходной миграцией `alembic/versions/0001_library.py`.

## ER-диаграмма

Диаграмма показывает все девять таблиц приложения, их поля и внешние ключи.
`PK` — первичный ключ, `FK` — внешний ключ, `UK` — уникальное поле.
`||` означает ровно одну запись, `o{` — от нуля до многих записей.

```mermaid
erDiagram
    t_user {
        integer id PK
        varchar(50) username UK
        varchar(100) first_name
        varchar(100) last_name
        varchar(255) password_hash
        integer token_version
    }
    t_refresh_session {
        varchar(64) token_hash PK
        integer user_id FK
        timestamptz expires_at
    }
    t_author {
        integer id PK
        varchar(200) name
        integer birth_year "nullable"
        text biography
        integer owner_id FK
    }
    t_category {
        integer id PK
        varchar(100) name UK
        integer owner_id FK
    }
    t_book {
        integer id PK
        varchar(300) title
        text description
        integer year
        text content "nullable"
        integer owner_id FK
    }
    t_book_author {
        integer book_id PK, FK
        integer author_id PK, FK
    }
    t_book_category {
        integer book_id PK, FK
        integer category_id PK, FK
    }
    t_favorite {
        integer id PK
        integer user_id FK
        integer book_id FK
        varchar(20) status
        timestamptz added_at
    }
    t_review {
        integer id PK
        integer user_id FK
        integer book_id FK
        integer rating
        text text
        timestamptz created_at
    }

    t_user ||--o{ t_refresh_session : "user_id"
    t_user ||--o{ t_author : "owner_id"
    t_user ||--o{ t_category : "owner_id"
    t_user ||--o{ t_book : "owner_id"
    t_user ||--o{ t_favorite : "user_id"
    t_user ||--o{ t_review : "user_id"
    t_book ||--o{ t_book_author : "book_id"
    t_author ||--o{ t_book_author : "author_id"
    t_book ||--o{ t_book_category : "book_id"
    t_category ||--o{ t_book_category : "category_id"
    t_book ||--o{ t_favorite : "book_id"
    t_book ||--o{ t_review : "book_id"
```

На диаграмме показаны ограничения самой БД: внешние ключи не требуют наличия
строк в связующих таблицах. API дополнительно требует у книги хотя бы одного
автора и хотя бы одну категорию. Все поля обязательны на уровне БД, кроме
`t_author.birth_year` и `t_book.content`. Время хранится как `TIMESTAMP WITH TIME ZONE` (`timestamptz`);
приложение создаёт даты в UTC, соединения с PostgreSQL используют UTC.
`added_at` и `created_at` получают текущее время по умолчанию как в ORM,
так и при прямой вставке в БД (`now()`). `expires_at` задаётся явно как
текущее UTC-время плюс срок действия refresh-токена. PostgreSQL хранит
момент времени; исходное название часового пояса в `timestamptz` не сохраняется.

Служебная таблица `alembic_version` хранит версию схемы и не связана
с предметными сущностями.

## Назначение связей

| Сущности | Тип связи | Реализация и смысл |
|---|---|---|
| Пользователь → refresh-сессии | 1:N | `t_refresh_session.user_id → t_user.id`. Пользователь может иметь несколько сессий; каждая принадлежит одному пользователю. В БД хранится SHA-256 токена, срок действия — в `expires_at`. |
| Пользователь → авторы | 1:N | `t_author.owner_id → t_user.id`. Пользователь создал запись об авторе и управляет ею; это не связь литературного авторства. |
| Пользователь → категории | 1:N | `t_category.owner_id → t_user.id`. Создатель категории может изменять и удалять её. |
| Пользователь → книги | 1:N | `t_book.owner_id → t_user.id`. Создатель карточки управляет ею; авторы произведения указаны отдельно. |
| Книги ↔ авторы | M:N | Через `t_book_author`: `book_id → t_book.id`, `author_id → t_author.id`. У книги несколько авторов, у автора несколько книг. |
| Книги ↔ категории | M:N | Через `t_book_category`: `book_id → t_book.id`, `category_id → t_category.id`. Книга может относиться к нескольким категориям. |
| Пользователи ↔ книги в избранном | M:N | Через `t_favorite`: `user_id → t_user.id`, `book_id → t_book.id`. Запись хранит личный статус чтения и дату добавления. |
| Пользователи ↔ книги с отзывами | M:N | Через `t_review`: `user_id → t_user.id`, `book_id → t_book.id`. Запись хранит текст отзыва, оценку и дату создания. |

У связующих таблиц `t_book_author` и `t_book_category` первичный ключ
составной: пара идентификаторов. Повторно связать одну и ту же книгу
с тем же автором или категорией нельзя.

У `t_favorite` и `t_review` есть собственный `id` для адресации через API
и отдельное ограничение `UNIQUE (user_id, book_id)`. Поэтому пользователь
может добавить книгу в избранное один раз и оставить на неё только один отзыв.

## Удаление и целостность

| Внешний ключ | ON DELETE | Поведение |
|---|---|---|
| `t_refresh_session.user_id` | CASCADE | При удалении пользователя удаляются его refresh-сессии. |
| `t_favorite.user_id` | CASCADE | При удалении пользователя удаляются записи его избранного. |
| `t_author.owner_id`, `t_category.owner_id`, `t_book.owner_id`, `t_review.user_id` | NO ACTION | Удалить пользователя с такими зависимостями нельзя, пока они существуют. |
| `t_book_author.book_id`, `t_book_category.book_id` | CASCADE | При удалении книги удаляются её связи с авторами и категориями. Сами авторы и категории сохраняются. |
| `t_favorite.book_id`, `t_review.book_id` | CASCADE | При удалении книги удаляются связанные записи избранного и отзывы. |
| `t_book_author.author_id` | RESTRICT | Нельзя удалить автора, пока на него ссылаются книги. |
| `t_book_category.category_id` | RESTRICT | Нельзя удалить категорию, пока на неё ссылаются книги. |

`NO ACTION` — поведение PostgreSQL по умолчанию для этих внешних ключей.
В API удаления пользователей нет; соответствующие правила относятся
к целостности БД. Удаление используемых авторов и категорий API отклоняет
с кодом 409. Все внешние ключи обязательны и не могут содержать `NULL`.

## Ограничения и индексы

- `t_user.username` и `t_category.name` уникальны.
- `t_book.year` ограничен диапазоном 1–9999.
- `t_review.rating` — целое число от 1 до 5.
- `t_favorite.status` принимает `planned`, `reading` или `read`.
- Первичные и уникальные ключи обеспечиваются индексами PostgreSQL.
- Дополнительные индексы: `t_book.title`, `t_refresh_session.user_id`,
  `t_favorite.user_id`, `t_favorite.book_id`, `t_review.user_id`,
  `t_review.book_id`.

## Соответствие 3НФ

Данные пользователя, автора, категории и книги хранятся отдельно. Имена
авторов и названия категорий не дублируются в карточке книги. Связи M:N
вынесены в отдельные таблицы. Статус чтения и отзыв зависят от пары
пользователь–книга. Средний рейтинг и количество отзывов вычисляются
из `t_review`, а не хранятся копией в `t_book`.

Требования задания и их реализация перечислены в
[REQUIREMENTS.md](REQUIREMENTS.md), организация слоёв — в
[ARCHITECTURE.md](ARCHITECTURE.md).
