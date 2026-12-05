"""Абстрактный интерфейс репозитория заказов Dota Shop."""

from abc import ABC, abstractmethod

from models import Order, OrderStatus, PurchaseItem


class OrderRepository(ABC):
    """Абстрактный интерфейс хранилища заказов."""

    @abstractmethod
    def create(
        self,
        username: str,
        items: list[PurchaseItem],
        subtotal: float,
        discount_percent: float,
        total: float,
        promo_code: str | None = None,
    ) -> Order:
        """Создаёт новый заказ и возвращает сохранённый объект Order."""

    @abstractmethod
    def get_by_username(self, username: str) -> list[Order]:
        """Возвращает заказы указанного пользователя."""

    @abstractmethod
    def get_all(self) -> list[Order]:
        """Возвращает все заказы магазина."""

    @abstractmethod
    def update_status(
        self,
        order_id: int,
        status: OrderStatus,
    ) -> Order | None:
        """Меняет статус заказа по ID и возвращает обновлённый заказ."""
