"""Хранение оплаченных заказов и управление их статусами."""

from abc import ABC, abstractmethod

from models import Order, OrderStatus, PurchaseItem


class OrderRepository(ABC):
    """Абстрактный интерфейс репозитория заказов."""

    @abstractmethod
    def create(
        self,
        username: str,
        items: list[PurchaseItem],
        subtotal: float,
        discount_percent: float,
        total: float,
        promo_code: str | None,
    ) -> Order:
        """Создаёт и сохраняет новый заказ с присвоением трек-номера."""

    @abstractmethod
    def get_all(self) -> list[Order]:
        """Возвращает список всех заказов магазина."""

    @abstractmethod
    def get_by_username(self, username: str) -> list[Order]:
        """Возвращает заказы конкретного покупателя."""

    @abstractmethod
    def update_status(
        self,
        order_id: int,
        status: OrderStatus,
    ) -> Order | None:
        """Меняет статус заказа по ID и возвращает обновлённый заказ."""


class InMemoryOrderRepository(OrderRepository):
    """Реализация хранилища заказов в оперативной памяти."""

    def __init__(self) -> None:
        """Инициализирует пустой список заказов и счётчик идентификаторов."""
        self._orders: list[Order] = []
        self._next_id: int = 1

    def create(
        self,
        username: str,
        items: list[PurchaseItem],
        subtotal: float,
        discount_percent: float,
        total: float,
        promo_code: str | None,
    ) -> Order:
        """Формирует заказ с уникальным ID и трек-номером."""
        order = Order(
            id=self._next_id,
            username=username,
            items=items,
            subtotal=subtotal,
            discount_percent=discount_percent,
            total=total,
            promo_code=promo_code,
            track_number=f"DOTA-{self._next_id:04d}",
        )
        self._next_id += 1
        self._orders.append(order)
        return order

    def get_all(self) -> list[Order]:
        """Возвращает копию полного списка заказов."""
        return list(self._orders)

    def get_by_username(self, username: str) -> list[Order]:
        """Возвращает заказы, оформленные указанным пользователем."""
        target = username.strip().lower()
        return [order for order in self._orders if order.username.lower() == target]

    def update_status(
        self,
        order_id: int,
        status: OrderStatus,
    ) -> Order | None:
        """Ищет заказ по ID и обновляет его статус."""
        for order in self._orders:
            if order.id == order_id:
                order.status = status
                return order
        return None
