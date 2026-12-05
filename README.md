# Dota Shop — Консольный интернет-магазин с PostgreSQL

Консольная реализация интернет-магазина внутриигровых предметов Dota 2 на Python, переведённая на работу с базой данных PostgreSQL через SQLAlchemy 2.0 и миграции Alembic (принцип DB-First) в рамках лабораторной работы №4.

* Полное техническое задание: [`docs/TZ.md`](docs/TZ.md)
* ER-диаграмма сущностей, связей и ограничений: [`docs/er_diagram.md`](docs/er_diagram.md)

## Архитектура базы данных

* **СУБД:** PostgreSQL 16 в Docker-контейнере (`docker-compose.yaml`).
* **Миграции (DB-First):** схема БД создаётся исключительно через Alembic (`alembic init`, `alembic revision --autogenerate`, `alembic upgrade head`). Метод `Base.metadata.create_all()` в проекте не используется.
* **ORM-модели (`src/db/orm_models.py`):** описаны через `Mapped` / `mapped_column` (SQLAlchemy 2.0) с первичными и внешними ключами, ограничениями `CHECK` и `UNIQUE`.
* **Связи и каскады:**
  * `1:N` (`users -> cart_items`, `users -> orders`, `orders -> order_items`, `items -> cart_items`, `promo_codes -> orders`, `promo_codes -> users`, `items -> order_items`, `users -> notification_logs`) — реализованы через `relationship` и `back_populates`. Для зависимых сущностей настроен каскад `all, delete-orphan` + `ON DELETE CASCADE`, для истории заказов и логов — `ON DELETE SET NULL`.
  * `M:N` (`users <-> items` через таблицу-связку `user_inventory`) — инвентарь купленных скинов.
* **Мапперы и репозитории:** `InMemory`-хранилища заменены на SQLAlchemy-репозитории (`src/db/repositories.py`), а преобразование между ORM-сущностями и датаклассами из `src/models.py` вынесено в отдельные классы-мапперы (`src/db/mappers.py`).

## Тестовые данные

При первом запуске `src/db/seed.py` автоматически наполняет пустую БД стартовым каталогом (10 товаров), промокодом **`DOTA10`** (`-10%`) и двумя аккаунтами:

| Роль | Логин | Пароль | Примечание |
| :--- | :--- | :--- | :--- |
| Покупатель | `gamer` | `1234` | Стартовый баланс `2000.0` |
| Администратор | `admin` | `admin` | Открывает панель администратора |

## Установка и запуск

Требования: **Python 3.13+**, **uv** и **Docker Desktop**.

1. Клонируйте репозиторий и перейдите в ветку `lab-4`:
   ```bash
   git clone [https://github.com/aqua-create/prinwork.git](https://github.com/aqua-create/prinwork.git)
   cd prinwork
   git checkout lab-4
   ```

2. Установите зависимости:
   ```bash
   uv sync
   ```

3. Поднимите PostgreSQL в Docker:
   ```bash
   docker compose up -d
   ```

4. Примените миграции Alembic:
   ```bash
   uv run alembic upgrade head
   ```

5. Запустите консольное приложение:
   ```bash
   uv run python src/main.py
   ```

## Проверка стиля кода (`ruff`)

```bash
uv run ruff check src
uv run ruff format --check src
```

## Структура проекта

```text
.
├── alembic/                 # Скрипты миграций Alembic
├── docs/
│   ├── TZ.md                # Техническое задание
│   └── er_diagram.md        # ER-диаграмма (Mermaid) и обоснование каскадов
├── src/
│   ├── db/
│   │   ├── database.py      # Подключение к PostgreSQL и фабрика сессий
│   │   ├── orm_models.py    # ORM-модели SQLAlchemy 2.0 (Mapped / mapped_column)
│   │   ├── mappers.py       # Классы-мапперы ORM <-> датаклассы
│   │   ├── repositories.py  # SQLAlchemy-репозитории
│   │   └── seed.py          # Начальное наполнение БД
│   ├── main.py              # Точка входа и сборка зависимостей
│   ├── models.py            # Доменные датаклассы, роли и статусы
│   ├── catalog.py           # Интерфейс каталога и фильтры
│   ├── auth.py              # Интерфейс пользователей и сервис авторизации
│   ├── cart.py              # Сервис управления корзиной
│   ├── promo.py             # Интерфейс и сервис промокодов
│   ├── orders.py            # Интерфейс репозитория заказов
│   ├── payment.py           # Обработчик оплаты с баланса
│   ├── notifications.py     # Интерфейс уведомлений
│   └── cli.py               # Консольный интерфейс покупателя и админа
├── alembic.ini
├── docker-compose.yaml      # Контейнер PostgreSQL 16
├── pyproject.toml
├── uv.lock
└── README.md
```