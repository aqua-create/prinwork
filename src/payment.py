"""Логика оплаты корзины, оформления заказа и пополнения инвентаря."""

from abc import ABC, abstractmethod

from auth import UserRepository
from cart import CartService
from events import EventPublisher, ShopEvent
from models import PaymentResult, PurchaseItem, User
from orders import OrderRepository
from promo import PromoService


class PaymentProcessor(ABC):
    """Абстрактный интерфейс стратегии обработки платежей."""

    @abstractmethod
    def process_payment(self, user: User) -> PaymentResult:
        """Проводит оплату текущей корзины пользователя."""


class BalancePaymentProcessor(PaymentProcessor):
    """Стратегия оплаты с баланса пользователя с публикацией событий."""

    def __init__(
        self,
        cart_service: CartService,
        promo_service: PromoService,
        order_repository: OrderRepository,
        user_repository: UserRepository,
        event_publisher: EventPublisher,
    ) -> None:
        """Инициализирует обработчик сервисами, репозиториями и шиной событий."""
        self._cart_service = cart_service
        self._promo_service = promo_service
        self._orders = order_repository
        self._users = user_repository
        self._events = event_publisher

    def process_payment(self, user: User) -> PaymentResult:
        """Списывает баланс, создаёт заказ, пополняет инвентарь и шлёт событие."""
        if user.cart.is_empty():
            return PaymentResult(
                success=False,
                message="Корзина пуста.",
            )

        cart_items = self._cart_service.get_items(user.cart)
        subtotal = self._cart_service.calculate_subtotal(user.cart)
        discount_percent = 0.0
        applied_code: str | None = None

        if user.cart.promo_code is not None:
            promo = self._promo_service.get_active_promo(user.cart.promo_code)
            if promo is not None:
                discount_percent = promo.discount_percent
                applied_code = promo.code

        total = self._cart_service.calculate_total(user.cart, discount_percent)

        if not user.withdraw(total):
            self._events.publish(
                ShopEvent(
                    event_type="payment_failed",
                    message=(
                        f"Ошибка оплаты у {user.username}: недостаточно "
                        f"средств (нужно {total}, баланс {user.balance})."
                    ),
                    user_id=user.id,
                )
            )
            return PaymentResult(
                success=False,
                message=(
                    f"Недостаточно средств для оплаты. Нужно: {total}, "
                    f"баланс: {user.balance}"
                ),
                total=total,
                remaining_balance=user.balance,
            )

        purchased_items = [
            PurchaseItem(
                item_name=item.name,
                unit_price=item.price,
                quantity=quantity,
                item_id=item.id,
            )
            for item, quantity in cart_items
        ]
        order = self._orders.create(
            username=user.username,
            items=purchased_items,
            subtotal=subtotal,
            discount_percent=discount_percent,
            total=total,
            promo_code=applied_code,
        )

        owned_ids = {owned.id for owned in user.inventory}
        for item, _ in cart_items:
            if item.id not in owned_ids:
                user.inventory.append(item)
                owned_ids.add(item.id)

        user.cart.clear()
        self._users.save(user)

        self._events.publish(
            ShopEvent(
                event_type="order_paid",
                message=(
                    f"Новый оплаченный заказ #{order.id} "
                    f"({order.track_number}) от {user.username} "
                    f"на сумму {total}."
                ),
                user_id=user.id,
            )
        )
        return PaymentResult(
            success=True,
            message="Успешная оплата! Предметы отправлены в ваш инвентарь.",
            total=total,
            remaining_balance=user.balance,
            order=order,
        )
