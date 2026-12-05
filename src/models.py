"""Модели данных для Dota Shop."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class UserRole(Enum):
    """Роли пользователей в системе."""

    BUYER = "buyer"
    ADMIN = "admin"


class OrderStatus(Enum):
    """Статусы обработки оплаченного заказа."""

    PAID = "Оплачен"
    PACKED = "Собран"
    DELIVERED = "Передан в инвентарь"


@dataclass
class Item:
    """Товар в каталоге магазина."""

    id: int
    name: str
    hero: str
    rarity: str
    price: float
    image_url: str = ""


@dataclass
class PromoCode:
    """Скидочный промокод магазина."""

    code: str
    discount_percent: float
    is_active: bool = True
    id: int | None = None


@dataclass
class Cart:
    """Корзина пользователя с товарами и применённым промокодом."""

    items: dict[int, int] = field(default_factory=dict)
    promo_code: str | None = None

    def add(self, item_id: int, quantity: int = 1) -> None:
        """Добавляет товар в корзину или увеличивает его количество."""
        if quantity <= 0:
            return
        self.items[item_id] = self.items.get(item_id, 0) + quantity

    def remove(self, item_id: int) -> None:
        """Удаляет товар из корзины по идентификатору."""
        if item_id in self.items:
            del self.items[item_id]

    def set_quantity(self, item_id: int, quantity: int) -> None:
        """Устанавливает новое количество товара или удаляет его при <= 0."""
        if quantity <= 0:
            self.remove(item_id)
        else:
            self.items[item_id] = quantity

    def clear(self) -> None:
        """Полностью очищает корзину и сбрасывает промокод."""
        self.items.clear()
        self.promo_code = None

    def is_empty(self) -> bool:
        """Возвращает True, если в корзине нет товаров."""
        return len(self.items) == 0

    def total_count(self) -> int:
        """Возвращает общее количество единиц товаров в корзине."""
        return sum(self.items.values())


@dataclass
class PurchaseItem:
    """Отдельная позиция в оплаченном заказе."""

    item_name: str
    unit_price: float
    quantity: int
    item_id: int | None = None

    def subtotal(self) -> float:
        """Возвращает стоимость позиции с учётом количества."""
        return round(self.unit_price * self.quantity, 2)


@dataclass
class Order:
    """Запись об оплаченном заказе пользователя."""

    id: int
    username: str
    items: list[PurchaseItem]
    subtotal: float
    discount_percent: float
    total: float
    promo_code: str | None = None
    status: OrderStatus = OrderStatus.PAID
    track_number: str = ""
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class User:
    """Зарегистрированный пользователь магазина."""

    username: str
    password: str
    role: UserRole = UserRole.BUYER
    balance: float = 1000.0
    cart: Cart = field(default_factory=Cart)
    inventory: list[Item] = field(default_factory=list)
    id: int | None = None

    def deposit(self, amount: float) -> bool:
        """Пополняет баланс пользователя на положительную сумму."""
        if amount <= 0:
            return False
        self.balance = round(self.balance + amount, 2)
        return True

    def withdraw(self, amount: float) -> bool:
        """Списывает указанную сумму с баланса при наличии средств."""
        if amount <= 0 or self.balance < amount:
            return False
        self.balance = round(self.balance - amount, 2)
        return True

    def reset_balance(self) -> None:
        """Обнуляет текущий баланс пользователя."""
        self.balance = 0.0


@dataclass
class PaymentResult:
    """Результат попытки оплаты корзины."""

    success: bool
    message: str
    total: float = 0.0
    remaining_balance: float = 0.0
    order: Order | None = None


@dataclass
class AuthResult:
    """Результат попытки регистрации или входа в аккаунт."""

    success: bool
    message: str
    user: User | None = None
