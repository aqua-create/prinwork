"""Логика оплаты корзины, создания заказов и уведомлений Dota Shop."""

from abc import ABC, abstractmethod

from cart import CartService
from models import PaymentResult, PurchaseItem, User
from notifications import Notifier
from orders import OrderRepository
from promo import PromoService


class PaymentProcessor(ABC):
    """Абстрактный интерфейс обработчика платежей."""

    @abstractmethod
    def process_payment(self, user: User) -> PaymentResult:
        """Проводит оплату текущей корзины пользователя."""


class BalancePaymentProcessor(PaymentProcessor):
    """Обработчик оплаты с внутреннего баланса пользователя."""

    def __init__(
        self,
        cart_service: CartService,
        order_repository: OrderRepository,
        promo_service: PromoService,
        notifier: Notifier,
    ) -> None:
        """Инициализирует обработчик сервисами корзины, заказов и логов."""
        self._cart_service = cart_service
        self._orders = order_repository
        self._promo_service = promo_service
        self._notifier = notifier

    def process_payment(self, user: User) -> PaymentResult:
        """Списывает средства, оформляет заказ и отправляет уведомление."""
        if user.cart.is_empty():
            return PaymentResult(
                success=False,
                message="Корзина пуста.",
            )

        discount_percent = 0.0
        applied_code: str | None = None
        if user.cart.promo_code is not None:
            promo = self._promo_service.get_active_promo(user.cart.promo_code)
            if promo is not None:
                discount_percent = promo.discount_percent
                applied_code = promo.code

        cart_items = self._cart_service.get_items(user.cart)
        subtotal = self._cart_service.calculate_subtotal(user.cart)
        total = self._cart_service.calculate_total(user.cart, discount_percent)

        if not user.withdraw(total):
            self._notifier.notify(
                f"Неудачная оплата от {user.username}: "
                f"нужно {total}, баланс {user.balance}."
            )
            return PaymentResult(
                success=False,
                message=(
                    f"Недостаточно средств для оплаты. "
                    f"Нужно: {total}, баланс: {user.balance}."
                ),
                total=total,
                remaining_balance=user.balance,
            )

        purchased_items = [
            PurchaseItem(
                item_name=item.name,
                unit_price=item.price,
                quantity=quantity,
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
        user.cart.clear()
        self._notifier.notify(
            f"Новый заказ #{order.id} ({order.track_number}) "
            f"от {user.username} на сумму {order.total}."
        )

        return PaymentResult(
            success=True,
            message="Успешная оплата! Предметы отправлены в ваш инвентарь.",
            total=total,
            remaining_balance=user.balance,
            order=order,
        )
