# Dota Shop — REST API на FastAPI с OpenAPI-документацией

Веб-приложение интернет-магазина внутриигровых предметов Dota 2 на **FastAPI**, **Pydantic v2**, **PostgreSQL** (SQLAlchemy 2.0 + Alembic) и **Jinja2** с полной спецификацией OpenAPI, валидацией DTO, глобальной обработкой ошибок и изолированными unit-тестами (`pytest`).

* Техническое задание: [`docs/TZ.md`](docs/TZ.md)
* ER-диаграмма базы данных: [`docs/er_diagram.md`](docs/er_diagram.md)

## Документирование REST API и валидация (Лабораторная работа №7)

* **Пакет Pydantic DTO (`src/dtos/`):** схемы запросов (`requests.py`) и ответов (`responses.py`) используют `Field` (ограничения, описания, `examples`), `@field_validator` (нормализация логинов и промокодов, запрет пробелов, округление сумм) и `@model_validator` (проверка диапазона цен `min_price <= max_price`, инварианты итоговых сумм корзины и заказа).
* **Единый стиль ответов:** на всех REST-маршрутах указан `response_model` с соответствующим DTO ответа.
* **Модульные роутеры (`src/api/`):** маршруты сгруппированы в отдельные `APIRouter` с тегами `Auth & Profile`, `Catalog`, `Cart`, `Orders` и `Admin` (описания тегов заданы в `openapi_tags`).
* **Полная OpenAPI-документация:** каждый эндпоинт содержит docstring, `summary`, `description`, `examples` для полей и параметров (`Path`, `Query`, `Header`, `Cookie`), а также параметр `responses` со всеми успешными кодами и возможными ошибками (`ErrorResponse`).
* **Глобальный обработчик ошибок (`src/api/errors.py`):** перехватывает ошибки валидации (`422`), HTTP-ошибки (`400`, `401`, `403`, `404`, `409`), конфликты БД (`IntegrityError` -> `409`), доменные `ValueError` (`400`) и непредвиденные исключения, гарантируя единый человекочитаемый формат `{"detail": "..."}` и отсутствие ответов `500 Internal Server Error`.

## Тестовые аккаунты

При запуске сервера `lifespan` автоматически наполняет пустую БД каталогом из 10 предметов, промокодом **`DOTA10`** (`-10%`) и двумя аккаунтами:

| Роль | Логин | Пароль | Примечание |
| :--- | :--- | :--- | :--- |
| Покупатель | `gamer` | `1234` | Стартовый баланс `2000.00` |
| Администратор | `admin` | `admin` | Доступ к `/admin` и `/api/admin/*` |

## Установка и запуск

Требования: **Python 3.13+**, **uv** и **Docker Desktop**.

1. Клонируйте репозиторий и переключитесь на ветку `lab-7`:
   ```bash
   git clone [https://github.com/aqua-create/prinwork.git](https://github.com/aqua-create/prinwork.git)
   cd prinwork
   git checkout lab-7