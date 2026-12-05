# Dota Shop — Веб-приложение на FastAPI (Паттерны GoF и Фаулера)

Веб-приложение интернет-магазина внутриигровых предметов Dota 2 на **FastAPI**, **PostgreSQL** (SQLAlchemy 2.0 + Alembic) и **Jinja2**, реализованное в рамках лабораторной работы №5.

* Техническое задание: [`docs/TZ.md`](docs/TZ.md)
* ER-диаграмма базы данных: [`docs/er_diagram.md`](docs/er_diagram.md)

## Архитектура и паттерны проектирования

### Паттерны Мартина Фаулера (PoEAA)
* **Repository (`src/db/repositories.py`):** изоляция SQL-запросов SQLAlchemy за абстрактными интерфейсами (`CatalogRepository`, `UserRepository`, `PromoRepository`, `OrderRepository`).
* **Data Mapper (`src/db/mappers.py`):** преобразование ORM-сущностей в доменные датаклассы (`src/models.py`) и обратно.
* **Service Layer (`src/auth.py`, `src/cart.py`, `src/promo.py`, `src/payment.py`):** бизнес-логика, независимая от веб-слоя и БД.
* **Unit of Work (`src/db/uow.py`):** класс `SqlAlchemyUnitOfWork` объединяет все репозитории в одну `Session` и гарантирует атомарность транзакций (`commit()` / `rollback()`).

### Паттерны GoF
* **Strategy (`src/catalog.py`, `src/payment.py`):** взаимозаменяемые стратегии фильтрации (`ItemFilter`) и обработки платежей (`PaymentProcessor` -> `BalancePaymentProcessor`).
* **Factory (`src/catalog.py`):** `FilterFactory.create(...)` собирает составной фильтр по параметрам HTTP-запроса.
* **Observer (`src/events.py`):** издатель `EventPublisher` публикует доменные события (`ShopEvent`), а наблюдатель `TelegramLogObserver` записывает их в журнал уведомлений.
* **Facade (`src/facade.py`):** `ShopFacade` объединяет сценарии работы с каталогом, корзиной, оплатой и админ-панелью для REST API и HTML-интерфейса.

### Веб-слой и DTO
* **Pydantic DTO (`src/dtos/requests.py`, `src/dtos/responses.py`):** валидация входных данных и типизированные схемы ответов (`response_model`).
* **REST API (`src/api/`):** модульные `APIRouter` (`auth`, `catalog`, `cart`, `orders`, `admin`) с внедрением зависимостей через `Depends`.
* **Минимальный UI (`src/web/router.py`, `templates/`):** серверный рендеринг на Jinja2 (витрина с фильтрами и сортировкой, вход и регистрация, корзина с промокодами, профиль с балансом и инвентарём, админ-панель).

## Тестовые аккаунты

При запуске сервера `lifespan` автоматически наполняет пустую БД каталогом из 10 предметов, промокодом **`DOTA10`** (`-10%`) и двумя аккаунтами:

| Роль | Логин | Пароль | Примечание |
| :--- | :--- | :--- | :--- |
| Покупатель | `gamer` | `1234` | Стартовый баланс `2000.00` |
| Администратор | `admin` | `admin` | Доступ к `/admin` и `/api/admin/*` |

## Установка и запуск

Требования: **Python 3.13+**, **uv** и **Docker Desktop**.

1. Клонируйте репозиторий и переключитесь на ветку `lab-5`:
   ```bash
   git clone [https://github.com/aqua-create/prinwork.git](https://github.com/aqua-create/prinwork.git)
   cd prinwork
   git checkout lab-5