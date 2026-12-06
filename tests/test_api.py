"""Изолированные тесты REST API FastAPI без подключения к PostgreSQL."""

from collections.abc import Iterator
from copy import deepcopy
from datetime import datetime
from types import TracebackType
from typing import Self
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

import main as main_module
from api.dependencies import get_uow
from auth import UserRepository
from catalog import CatalogRepository, ItemFilter
from db.uow import AbstractUnitOfWork
from models import (
    Item,
    Order,
    OrderStatus,
    PromoCode,
    PurchaseItem,
    User,
)
from notifications import Notifier
from orders import OrderRepository
from promo import PromoRepository


class FakeCatalogRepo(CatalogRepository):
    """Изолированное хранилище каталога в памяти для тестов API."""

    def __init__(self, items: list[Item]) -> None:
        """Сохраняет копию переданного списка товаров."""
        self._items = deepcopy(items)

    def get_all(self) -> list[Item]:
        """Возвращает все товары."""
        return list(self._items)

    def find_by_id(self, item_id: int) -> Item | None:
        """Находит товар по ID."""
        return next((i for i in self._items if i.id == item_id), None)

    def filter(self, item_filter: ItemFilter) -> list[Item]:
        """Фильтрует товары с помощью переданной стратегии."""
        return [i for i in self._items if item_filter.matches(i)]

    def sort_by_price(self, descending: bool = False) -> list[Item]:
        """Сортирует товары по цене."""
        return sorted(
            self._items,
            key=lambda item: item.price,
            reverse=descending,
        )


class FakeUserRepo(UserRepository):
    """Изолированное хранилище пользователей для тестов API."""

    def __init__(self, users: list[User]) -> None:
        """Сохраняет пользователей по нормализованному логину."""
        self._users = {u.username.lower(): deepcopy(u) for u in users}

    def get_by_username(self, username: str) -> User | None:
        """Ищет пользователя по логину."""
        user = self._users.get(username.strip().lower())
        return deepcopy(user) if user is not None else None

    def add(self, user: User) -> None:
        """Добавляет нового пользователя."""
        user.id = len(self._users) + 1
        self._users[user.username.strip().lower()] = deepcopy(user)

    def exists(self, username: str) -> bool:
        """Проверяет существование логина."""
        return username.strip().lower() in self._users

    def save(self, user: User) -> None:
        """Обновляет состояние пользователя."""
        self._users[user.username.strip().lower()] = deepcopy(user)


class FakePromoRepo(PromoRepository):
    """Изолированное хранилище промокодов для тестов API."""

    def __init__(self, promos: list[PromoCode]) -> None:
        """Сохраняет промокоды по коду в верхнем регистре."""
        self._promos = {p.code.upper(): deepcopy(p) for p in promos}

    def get_by_code(self, code: str) -> PromoCode | None:
        """Ищет промокод по тексту."""
        return self._promos.get(code.strip().upper())

    def get_all(self) -> list[PromoCode]:
        """Возвращает все промокоды."""
        return list(self._promos.values())

    def add(self, promo: PromoCode) -> None:
        """Добавляет новый промокод."""
        promo.id = len(self._promos) + 1
        self._promos[promo.code.upper()] = deepcopy(promo)

    def deactivate(self, code: str) -> bool:
        """Отключает активный промокод."""
        promo = self._promos.get(code.strip().upper())
        if promo is None or not promo.is_active:
            return False
        promo.is_active = False
        return True


class FakeOrderRepo(OrderRepository):
    """Изолированное хранилище заказов для тестов API."""

    def __init__(self, fixed_time: datetime) -> None:
        """Инициализирует пустой список заказов с фиксированным временем."""
        self._orders: list[Order] = []
        self._fixed_time = fixed_time

    def create(
        self,
        username: str,
        items: list[PurchaseItem],
        subtotal: float,
        discount_percent: float,
        total: float,
        promo_code: str | None = None,
    ) -> Order:
        """Создаёт новый заказ в памяти."""
        order_id = len(self._orders) + 1
        order = Order(
            id=order_id,
            username=username,
            items=items,
            subtotal=subtotal,
            discount_percent=discount_percent,
            total=total,
            promo_code=promo_code,
            status=OrderStatus.PAID,
            track_number=f"DOTA-{order_id:04d}",
            created_at=self._fixed_time,
        )
        self._orders.append(order)
        return order

    def get_by_username(self, username: str) -> list[Order]:
        """Возвращает заказы пользователя."""
        return [o for o in self._orders if o.username.lower() == username.lower()]

    def get_all(self) -> list[Order]:
        """Возвращает все заказы."""
        return list(self._orders)

    def update_status(
        self,
        order_id: int,
        status: OrderStatus,
    ) -> Order | None:
        """Обновляет статус заказа по ID."""
        for order in self._orders:
            if order.id == order_id:
                order.status = status
                return order
        return None


class FakeNotifier(Notifier):
    """Изолированный журнал уведомлений для тестов API."""

    def __init__(self) -> None:
        """Инициализирует пустой список логов."""
        self._logs: list[str] = []

    def notify(
        self,
        message: str,
        event_type: str = "system",
        user_id: int | None = None,
    ) -> None:
        """Сохраняет уведомление в список."""
        self._logs.append(f"[{event_type}] {message}")

    def get_logs(self) -> list[str]:
        """Возвращает все зафиксированные уведомления."""
        return list(self._logs)


class FakeUnitOfWork(AbstractUnitOfWork):
    """Фейковый Unit of Work без подключения к реальной БД."""

    def __init__(
        self,
        items: list[Item],
        users: list[User],
        promos: list[PromoCode],
        fixed_time: datetime,
    ) -> None:
        """Инициализирует изолированные репозитории для одного теста."""
        self.catalog = FakeCatalogRepo(items)
        self.users = FakeUserRepo(users)
        self.promos = FakePromoRepo(promos)
        self.orders = FakeOrderRepo(fixed_time)
        self.notifications = FakeNotifier()
        self.committed = False

    def __enter__(self) -> Self:
        """Возвращает текущий экземпляр UoW."""
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """Откатывает транзакцию при исключении."""
        if exc_type is not None:
            self.rollback()

    def commit(self) -> None:
        """Отмечает успешную фиксацию транзакции."""
        self.committed = True

    def rollback(self) -> None:
        """Сбрасывает флаг фиксации."""
        self.committed = False


@pytest.fixture
def api_client(
    monkeypatch: pytest.MonkeyPatch,
    sample_items: list[Item],
    buyer_user: User,
    admin_user: User,
    active_promo: PromoCode,
    fixed_time: datetime,
) -> Iterator[TestClient]:
    """Поднимает изолированный TestClient с моком seed и FakeUnitOfWork."""
    mock_seed = MagicMock()
    monkeypatch.setattr(main_module, "seed_initial_data", mock_seed)

    fake_uow = FakeUnitOfWork(
        items=sample_items,
        users=[buyer_user, admin_user],
        promos=[active_promo],
        fixed_time=fixed_time,
    )
    main_module.app.dependency_overrides[get_uow] = lambda: fake_uow

    with TestClient(main_module.app) as client:
        yield client

    main_module.app.dependency_overrides.clear()
    mock_seed.assert_called_once()


def test_api_catalog_filter_sort_and_404(api_client: TestClient) -> None:
    """Каталог фильтрует, сортирует товары и возвращает 404 для чужого ID."""
    response = api_client.get(
        "/api/catalog/items",
        params={"rarity": "Immortal", "sort": "price_desc"},
    )
    assert response.status_code == 200
    data = response.json()
    assert [item["name"] for item in data] == [
        "Dragonclaw Hook",
        "Blink Dagger",
    ]

    missing = api_client.get("/api/catalog/items/999")
    assert missing.status_code == 404


def test_api_auth_required_and_balance_boundaries(
    api_client: TestClient,
) -> None:
    """Без заголовка возвращается 401, а нулевой депозит даёт 422."""
    assert api_client.get("/api/auth/me").status_code == 401

    headers = {"X-Username": "gamer"}
    profile = api_client.get("/api/auth/me", headers=headers)
    assert profile.status_code == 200
    assert profile.json()["balance"] == 2000.0

    bad_deposit = api_client.post(
        "/api/auth/balance/deposit",
        json={"amount": 0},
        headers=headers,
    )
    assert bad_deposit.status_code == 422

    ok_deposit = api_client.post(
        "/api/auth/balance/deposit",
        json={"amount": 500.0},
        headers=headers,
    )
    assert ok_deposit.status_code == 200
    assert ok_deposit.json()["balance"] == 2500.0


def test_api_checkout_empty_cart_and_full_purchase_flow(
    api_client: TestClient,
) -> None:
    """Пустая корзина даёт 400, а оплата с промокодом создаёт заказ (201)."""
    headers = {"X-Username": "gamer"}

    empty_checkout = api_client.post("/api/orders/checkout", headers=headers)
    assert empty_checkout.status_code == 400

    add_resp = api_client.post(
        "/api/cart/items",
        json={"item_id": 1, "quantity": 2},
        headers=headers,
    )
    assert add_resp.status_code == 200

    promo_resp = api_client.post(
        "/api/cart/promo",
        json={"code": "DOTA10"},
        headers=headers,
    )
    assert promo_resp.status_code == 200

    checkout = api_client.post("/api/orders/checkout", headers=headers)
    assert checkout.status_code == 201
    payload = checkout.json()
    assert payload["total"] == 900.0
    assert payload["remaining_balance"] == 1100.0
    assert payload["order"]["track_number"] == "DOTA-0001"

    orders = api_client.get("/api/orders/my", headers=headers)
    assert orders.status_code == 200
    assert len(orders.json()) == 1


def test_api_admin_forbidden_and_conflict_codes(
    api_client: TestClient,
) -> None:
    """Покупатель получает 403 в админке, а дубликаты возвращают 409."""
    buyer_headers = {"X-Username": "gamer"}
    admin_headers = {"X-Username": "admin"}

    forbidden = api_client.get("/api/admin/promos", headers=buyer_headers)
    assert forbidden.status_code == 403
    assert isinstance(forbidden.json().get("detail"), str)

    dup_user = api_client.post(
        "/api/auth/register",
        json={"username": "gamer", "password": "secret"},
    )
    assert dup_user.status_code == 409
    assert isinstance(dup_user.json().get("detail"), str)

    dup_promo = api_client.post(
        "/api/admin/promos",
        json={"code": "DOTA10", "discount_percent": 15.0},
        headers=admin_headers,
    )
    assert dup_promo.status_code == 409
    assert isinstance(dup_promo.json().get("detail"), str)
