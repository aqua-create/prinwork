# Dota Shop — Веб-приложение на FastAPI и Unit-тестирование (Pytest)

Веб-приложение интернет-магазина внутриигровых предметов Dota 2 на **FastAPI**, **PostgreSQL** (SQLAlchemy 2.0 + Alembic) и **Jinja2**, покрытое изолированными модульными тестами на **pytest** в рамках лабораторной работы №6.

* Техническое задание: [`docs/TZ.md`](docs/TZ.md)
* ER-диаграмма базы данных: [`docs/er_diagram.md`](docs/er_diagram.md)

## Unit-тестирование (`tests/`)

Набор из **70 изолированных тестов** на базе `pytest` запускается полностью без подключения к реальной БД PostgreSQL и не зависит от порядка выполнения:

* **`tests/conftest.py`** — общие фикстуры (`@pytest.fixture`): тестовые предметы, покупатель, администратор, активный/неактивный промокоды, фиксированная метка времени (`fixed_time`).
* **`tests/test_dtos.py`** — параметризованные тесты (`@pytest.mark.parametrize`) валидации Pydantic DTO и проверка исключений `ValidationError` через `pytest.raises` на граничных значениях (длины строк, нулевые/отрицательные суммы, диапазон скидки `(0, 90]`, минимумы количества).
* **`tests/test_catalog_and_models.py`** — доменные модели (`User`, `Cart`), пограничные значения баланса (до 1 копейки), пустая корзина, стратегии фильтрации (`ItemFilter`) и фабрика `FilterFactory`.
* **`tests/test_mappers.py`** — мапперы ORM <-> доменные сущности, пустые коллекции (корзина, инвентарь), нормализация промокодов и детерминированное форматирование времени.
* **`tests/test_services.py`** — бизнес-логика `CartService`, `PromoService`, `AuthService`, `EventPublisher` и `TelegramLogObserver` поверх моков репозиториев и уведомлений (`unittest.mock.MagicMock(spec=...)`).
* **`tests/test_payment_and_uow.py`** — сценарии оплаты `BalancePaymentProcessor` (пустая корзина, нехватка средств, скидка по промокоду, защита от дублей в инвентаре) и управление транзакциями `SqlAlchemyUnitOfWork` (`commit`, `rollback`, обработка исключений через `pytest.raises`).
* **`tests/test_api.py`** — изолированные тесты REST API через `TestClient`, подмену `seed_initial_data` с помощью `monkeypatch` и подмену `get_uow` на `FakeUnitOfWork` через `app.dependency_overrides`.

### Запуск тестов и проверка стиля кода

```bash
uv run pytest -v
uv run ruff check src tests
uv run ruff format --check src tests
```

## Архитектура и паттерны проектирования

* **Паттерны Фаулера:** Repository (`src/db/repositories.py`), Data Mapper (`src/db/mappers.py`), Service Layer (`src/auth.py`, `src/cart.py`, `src/promo.py`, `src/payment.py`), Unit of Work (`src/db/uow.py`).
* **Паттерны GoF:** Strategy (`src/catalog.py`, `src/payment.py`), Factory (`FilterFactory`), Observer (`src/events.py`), Facade (`src/facade.py`).
* **Веб-слой:** REST API на FastAPI (`src/api/`), Pydantic DTO (`src/dtos/`) и серверный UI на Jinja2 (`src/web/`, `templates/`).

## Тестовые аккаунты

При запуске сервера `lifespan` автоматически наполняет пустую БД каталогом из 10 предметов, промокодом **`DOTA10`** (`-10%`) и двумя аккаунтами:

| Роль | Логин | Пароль | Примечание |
| :--- | :--- | :--- | :--- |
| Покупатель | `gamer` | `1234` | Стартовый баланс `2000.00` |
| Администратор | `admin` | `admin` | Доступ к `/admin` и `/api/admin/*` |

## Установка и запуск

Требования: **Python 3.13+**, **uv** и **Docker Desktop** (нужен только для запуска самого сайта; для `pytest` Docker не требуется).

1. Клонируйте репозиторий и переключитесь на ветку `lab-6`:
   ```bash
   git clone [https://github.com/aqua-create/prinwork.git](https://github.com/aqua-create/prinwork.git)
   cd prinwork
   git checkout lab-6
   ```

2. Установите зависимости:
   ```bash
   uv sync
   ```

3. Запустите unit-тесты (работают без БД):
   ```bash
   uv run pytest -v
   ```

4. Для запуска веб-приложения поднимите PostgreSQL, примените миграции и стартуйте сервер:
   ```bash
   docker compose up -d
   uv run alembic upgrade head
   uv run python src/main.py
   ```

   * Веб-интерфейс магазина: `http://127.0.0.1:8000`
   * Интерактивная документация Swagger API: `http://127.0.0.1:8000/docs`

## Структура проекта

```text
.
├── alembic/                 # Миграции Alembic (DB-First)
├── docs/                    # TZ.md и er_diagram.md
├── templates/               # HTML-шаблоны Jinja2
├── tests/                   # Изолированные unit-тесты (pytest)
│   ├── conftest.py          # Общие фикстуры
│   ├── test_api.py          # Тесты REST API (monkeypatch + FakeUnitOfWork)
│   ├── test_catalog_and_models.py
│   ├── test_dtos.py
│   ├── test_mappers.py
│   ├── test_payment_and_uow.py
│   └── test_services.py
├── src/
│   ├── api/                 # REST API роутеры FastAPI и Depends
│   ├── db/                  # ORM, мапперы, репозитории, Unit of Work, seed
│   ├── dtos/                # Pydantic-схемы запросов и ответов
│   ├── web/                 # Роутер HTML-страниц (Jinja2)
│   ├── events.py            # Паттерн Observer (EventPublisher)
│   ├── facade.py            # Паттерн Facade (ShopFacade)
│   ├── catalog.py           # Паттерны Strategy и Factory (FilterFactory)
│   ├── payment.py           # Стратегия оплаты с публикацией событий
│   └── main.py              # Единая точка входа FastAPI + Uvicorn
├── alembic.ini
├── docker-compose.yaml
├── pyproject.toml
├── uv.lock
└── README.md
```