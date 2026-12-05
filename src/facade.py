"""Фасад приложения Dota Shop для координации сервисов и Unit of Work."""

from dataclasses import dataclass

from auth import AuthService
from cart import CartService
from catalog import FilterFactory
from db.uow import AbstractUnitOfWork
from events import EventPublisher, ShopEvent, TelegramLogObserver
from models import (
    AuthResult,
    Item,
    Order,
    OrderStatus,
    PaymentResult,
    PromoCode,
    User,
)
from payment import BalancePaymentProcessor
from promo import PromoService


@dataclass
class CartLine:
    """Одна позиция в сводке корзины с расчётом стоимости."""

    item: Item
    quantity: int
    line_total: float


@dataclass
class CartSummary:
    """Полная сводка корзины пользователя со скидкой и итогом."""

    lines: list[CartLine]
    total_count: int
    subtotal: float
    promo_code: str | None
    discount_percent: float
    total: float


class ShopFacade:
    """Единый фасад бизнес-сценариев для REST API и веб-интерфейса."""

    def __init__(self, uow: AbstractUnitOfWork) -> None:
        """Инициализирует фасад экземпляром Unit of Work."""
        self._uow = uow

    def _build_publisher(self) -> EventPublisher:
        """Создаёт шину событий и подписывает на неё Telegram-логгер."""
        publisher = EventPublisher()
        publisher.subscribe(TelegramLogObserver(self._uow.notifications))
        return publisher

    def register(
        self,
        username: str,
        password: str,
        initial_balance: float = 1000.0,
    ) -> AuthResult:
        """Регистрирует нового покупателя в единой транзакции."""
        with self._uow:
            auth_service = AuthService(
                self._uow.users,
                self._uow.notifications,
            )
            result = auth_service.register(
                username=username,
                password=password,
                initial_balance=initial_balance,
            )
            if result.success:
                self._uow.commit()
            return result

    def login(self, username: str, password: str) -> AuthResult:
        """Аутентифицирует пользователя по логину и паролю."""
        with self._uow:
            auth_service = AuthService(
                self._uow.users,
                self._uow.notifications,
            )
            return auth_service.login(username=username, password=password)

    def get_user(self, username: str) -> User | None:
        """Возвращает профиль пользователя с корзиной и инвентарём."""
        with self._uow:
            return self._uow.users.get_by_username(username)

    def list_items(
        self,
        hero: str | None = None,
        rarity: str | None = None,
        min_price: float | None = None,
        max_price: float | None = None,
        query: str | None = None,
        sort: str | None = None,
    ) -> list[Item]:
        """Возвращает каталог с применением FilterFactory и сортировки."""
        item_filter = FilterFactory.create(
            hero=hero,
            rarity=rarity,
            min_price=min_price,
            max_price=max_price,
            query=query,
        )
        with self._uow:
            items = self._uow.catalog.filter(item_filter)

        if sort == "price_asc":
            return sorted(items, key=lambda item: (item.price, item.id))
        if sort == "price_desc":
            return sorted(
                items,
                key=lambda item: (-item.price, item.id),
            )
        return items

    def get_item(self, item_id: int) -> Item | None:
        """Возвращает товар по его идентификатору или None."""
        with self._uow:
            return self._uow.catalog.find_by_id(item_id)

    def deposit_balance(
        self,
        username: str,
        amount: float,
    ) -> tuple[bool, str, float]:
        """Пополняет баланс пользователя на положительную сумму."""
        with self._uow:
            user = self._uow.users.get_by_username(username)
            if user is None:
                return False, "Пользователь не найден.", 0.0
            if not user.deposit(amount):
                return False, "Сумма пополнения должна быть больше нуля.", user.balance
            self._uow.users.save(user)
            self._uow.commit()
            return True, "Баланс успешно пополнен.", user.balance

    def reset_balance(self, username: str) -> tuple[bool, str, float]:
        """Обнуляет баланс пользователя."""
        with self._uow:
            user = self._uow.users.get_by_username(username)
            if user is None:
                return False, "Пользователь не найден.", 0.0
            user.reset_balance()
            self._uow.users.save(user)
            self._uow.commit()
            return True, "Баланс обнулён.", user.balance

    def get_cart_summary(self, username: str) -> CartSummary | None:
        """Собирает состав корзины и рассчитывает скидку с итоговой суммой."""
        with self._uow:
            user = self._uow.users.get_by_username(username)
            if user is None:
                return None

            cart_service = CartService(self._uow.catalog)
            promo_service = PromoService(self._uow.promos)

            raw_items = cart_service.get_items(user.cart)
            lines = [
                CartLine(
                    item=item,
                    quantity=quantity,
                    line_total=round(item.price * quantity, 2),
                )
                for item, quantity in raw_items
            ]
            subtotal = cart_service.calculate_subtotal(user.cart)
            discount_percent = 0.0
            active_code: str | None = None

            if user.cart.promo_code is not None:
                promo = promo_service.get_active_promo(user.cart.promo_code)
                if promo is not None:
                    discount_percent = promo.discount_percent
                    active_code = promo.code

            total = cart_service.calculate_total(user.cart, discount_percent)
            return CartSummary(
                lines=lines,
                total_count=user.cart.total_count(),
                subtotal=subtotal,
                promo_code=active_code,
                discount_percent=discount_percent,
                total=total,
            )

    def add_to_cart(
        self,
        username: str,
        item_id: int,
        quantity: int = 1,
    ) -> tuple[bool, str]:
        """Добавляет указанный товар в корзину пользователя."""
        with self._uow:
            user = self._uow.users.get_by_username(username)
            if user is None:
                return False, "Пользователь не найден."

            cart_service = CartService(self._uow.catalog)
            if not cart_service.add_item(user.cart, item_id, quantity):
                return False, "Товар не найден или указано неверное количество."

            self._uow.users.save(user)
            self._uow.commit()
            return True, "Товар добавлен в корзину."

    def update_cart_item(
        self,
        username: str,
        item_id: int,
        quantity: int,
    ) -> tuple[bool, str]:
        """Изменяет количество товара в корзине или удаляет его при <= 0."""
        with self._uow:
            user = self._uow.users.get_by_username(username)
            if user is None:
                return False, "Пользователь не найден."

            cart_service = CartService(self._uow.catalog)
            if not cart_service.change_quantity(user.cart, item_id, quantity):
                return False, "Товар отсутствует в корзине."

            self._uow.users.save(user)
            self._uow.commit()
            return True, "Количество товара в корзине обновлено."

    def remove_from_cart(
        self,
        username: str,
        item_id: int,
    ) -> tuple[bool, str]:
        """Удаляет позицию из корзины пользователя."""
        with self._uow:
            user = self._uow.users.get_by_username(username)
            if user is None:
                return False, "Пользователь не найден."

            cart_service = CartService(self._uow.catalog)
            if not cart_service.remove_item(user.cart, item_id):
                return False, "Товар отсутствует в корзине."

            self._uow.users.save(user)
            self._uow.commit()
            return True, "Товар удалён из корзины."

    def apply_promo(
        self,
        username: str,
        code: str,
    ) -> tuple[bool, str]:
        """Проверяет и привязывает активный промокод к корзине пользователя."""
        with self._uow:
            user = self._uow.users.get_by_username(username)
            if user is None:
                return False, "Пользователь не найден."

            promo_service = PromoService(self._uow.promos)
            promo = promo_service.get_active_promo(code)
            if promo is None:
                return False, "Промокод не найден или уже отключён."

            user.cart.promo_code = promo.code
            self._uow.users.save(user)
            self._uow.commit()
            return (
                True,
                f"Промокод {promo.code} (-{promo.discount_percent}%) применён.",
            )

    def clear_promo(self, username: str) -> tuple[bool, str]:
        """Сбрасывает применённый промокод в корзине."""
        with self._uow:
            user = self._uow.users.get_by_username(username)
            if user is None:
                return False, "Пользователь не найден."
            user.cart.promo_code = None
            self._uow.users.save(user)
            self._uow.commit()
            return True, "Промокод сброшен."

    def checkout(self, username: str) -> PaymentResult:
        """Проводит атомарную оплату корзины через Unit of Work и Observer."""
        with self._uow:
            user = self._uow.users.get_by_username(username)
            if user is None:
                return PaymentResult(
                    success=False,
                    message="Пользователь не найден.",
                )

            publisher = self._build_publisher()
            processor = BalancePaymentProcessor(
                cart_service=CartService(self._uow.catalog),
                promo_service=PromoService(self._uow.promos),
                order_repository=self._uow.orders,
                user_repository=self._uow.users,
                event_publisher=publisher,
            )
            result = processor.process_payment(user)
            self._uow.commit()
            return result

    def get_user_orders(self, username: str) -> list[Order]:
        """Возвращает заказы указанного покупателя."""
        with self._uow:
            return self._uow.orders.get_by_username(username)

    def get_all_orders(self) -> list[Order]:
        """Возвращает все заказы магазина для панели администратора."""
        with self._uow:
            return self._uow.orders.get_all()

    def update_order_status(
        self,
        order_id: int,
        status: OrderStatus,
    ) -> Order | None:
        """Обновляет статус заказа и публикует событие через Observer."""
        with self._uow:
            updated = self._uow.orders.update_status(order_id, status)
            if updated is None:
                return None

            publisher = self._build_publisher()
            publisher.publish(
                ShopEvent(
                    event_type="order_status_updated",
                    message=(
                        f"Статус заказа #{updated.id} ({updated.track_number}) "
                        f"изменён на «{updated.status.value}»."
                    ),
                )
            )
            self._uow.commit()
            return updated

    def list_promos(self) -> list[PromoCode]:
        """Возвращает все промокоды магазина."""
        with self._uow:
            return PromoService(self._uow.promos).get_all()

    def create_promo(
        self,
        code: str,
        discount_percent: float,
    ) -> tuple[bool, str]:
        """Создаёт новый скидочный промокод."""
        with self._uow:
            promo_service = PromoService(self._uow.promos)
            success, message = promo_service.create_promo(
                code=code,
                discount_percent=discount_percent,
            )
            if success:
                self._uow.commit()
            return success, message

    def deactivate_promo(self, code: str) -> bool:
        """Отключает активный промокод по его текстовому коду."""
        with self._uow:
            promo_service = PromoService(self._uow.promos)
            deactivated = promo_service.deactivate_promo(code)
            if deactivated:
                self._uow.commit()
            return deactivated

    def get_notification_logs(self) -> list[str]:
        """Возвращает журнал уведомлений администратора."""
        with self._uow:
            return self._uow.notifications.get_logs()
