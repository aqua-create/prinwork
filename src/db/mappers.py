"""Классы-мапперы для преобразования между ORM-моделями и датаклассами."""

from decimal import Decimal

from db.orm_models import (
    ItemORM,
    NotificationLogORM,
    OrderItemORM,
    OrderORM,
    PromoCodeORM,
    UserORM,
)
from models import (
    Cart,
    Item,
    Order,
    OrderStatus,
    PromoCode,
    PurchaseItem,
    User,
    UserRole,
)


def _to_decimal(value: float) -> Decimal:
    """Преобразует float в Decimal с округлением до 2 знаков."""
    return Decimal(f"{value:.2f}")


class ItemMapper:
    """Маппер между ItemORM и датаклассом Item."""

    @staticmethod
    def to_domain(orm_item: ItemORM) -> Item:
        """Преобразует ORM-модель товара в доменный датакласс Item."""
        return Item(
            id=orm_item.id,
            name=orm_item.name,
            hero=orm_item.hero,
            rarity=orm_item.rarity,
            price=float(orm_item.price),
            image_url=orm_item.image_url,
        )

    @staticmethod
    def to_orm(item: Item) -> ItemORM:
        """Преобразует доменный датакласс Item в ORM-модель ItemORM."""
        return ItemORM(
            name=item.name,
            hero=item.hero,
            rarity=item.rarity,
            price=_to_decimal(item.price),
            image_url=item.image_url,
        )


class PromoCodeMapper:
    """Маппер между PromoCodeORM и датаклассом PromoCode."""

    @staticmethod
    def to_domain(orm_promo: PromoCodeORM) -> PromoCode:
        """Преобразует ORM-модель промокода в доменный PromoCode."""
        return PromoCode(
            id=orm_promo.id,
            code=orm_promo.code,
            discount_percent=float(orm_promo.discount_percent),
            is_active=orm_promo.is_active,
        )

    @staticmethod
    def to_orm(promo: PromoCode) -> PromoCodeORM:
        """Преобразует доменный PromoCode в ORM-модель PromoCodeORM."""
        return PromoCodeORM(
            code=promo.code.strip().upper(),
            discount_percent=_to_decimal(promo.discount_percent),
            is_active=promo.is_active,
        )


class OrderItemMapper:
    """Маппер между OrderItemORM и датаклассом PurchaseItem."""

    @staticmethod
    def to_domain(orm_item: OrderItemORM) -> PurchaseItem:
        """Преобразует ORM-позицию заказа в доменный PurchaseItem."""
        return PurchaseItem(
            item_name=orm_item.item_name,
            unit_price=float(orm_item.unit_price),
            quantity=orm_item.quantity,
            item_id=orm_item.item_id,
        )

    @staticmethod
    def to_orm(item: PurchaseItem) -> OrderItemORM:
        """Преобразует доменный PurchaseItem в ORM-модель OrderItemORM."""
        return OrderItemORM(
            item_id=item.item_id,
            item_name=item.item_name,
            unit_price=_to_decimal(item.unit_price),
            quantity=item.quantity,
        )


class OrderMapper:
    """Маппер между OrderORM и датаклассом Order."""

    @staticmethod
    def to_domain(orm_order: OrderORM) -> Order:
        """Преобразует ORM-заказ с позициями в доменный Order."""
        return Order(
            id=orm_order.id,
            username=orm_order.user.username,
            items=[OrderItemMapper.to_domain(item) for item in orm_order.items],
            subtotal=float(orm_order.subtotal),
            discount_percent=float(orm_order.discount_percent),
            total=float(orm_order.total),
            promo_code=(
                orm_order.promo_code.code if orm_order.promo_code is not None else None
            ),
            status=OrderStatus(orm_order.status),
            track_number=orm_order.track_number,
            created_at=orm_order.created_at,
        )

    @staticmethod
    def to_orm(
        order: Order,
        user_id: int,
        promo_code_id: int | None = None,
    ) -> OrderORM:
        """Преобразует доменный Order в ORM-модель OrderORM с позициями."""
        return OrderORM(
            user_id=user_id,
            promo_code_id=promo_code_id,
            track_number=order.track_number,
            status=order.status.value,
            subtotal=_to_decimal(order.subtotal),
            discount_percent=_to_decimal(order.discount_percent),
            total=_to_decimal(order.total),
            items=[OrderItemMapper.to_orm(item) for item in order.items],
        )


class UserMapper:
    """Маппер между UserORM и датаклассом User с корзиной и инвентарём."""

    @staticmethod
    def to_domain(orm_user: UserORM) -> User:
        """Преобразует ORM-пользователя в доменный датакласс User."""
        cart_items = {
            cart_item.item_id: cart_item.quantity for cart_item in orm_user.cart_items
        }
        promo_code = (
            orm_user.cart_promo_code.code
            if orm_user.cart_promo_code is not None
            else None
        )
        inventory = [ItemMapper.to_domain(item) for item in orm_user.inventory]
        return User(
            id=orm_user.id,
            username=orm_user.username,
            password=orm_user.password,
            role=UserRole(orm_user.role),
            balance=float(orm_user.balance),
            cart=Cart(items=cart_items, promo_code=promo_code),
            inventory=inventory,
        )

    @staticmethod
    def to_orm(user: User) -> UserORM:
        """Преобразует доменный датакласс User в ORM-модель UserORM."""
        return UserORM(
            username=user.username,
            password=user.password,
            role=user.role.value,
            balance=_to_decimal(user.balance),
        )


class NotificationLogMapper:
    """Маппер для форматирования записей NotificationLogORM в текст."""

    @staticmethod
    def to_log_string(orm_log: NotificationLogORM) -> str:
        """Преобразует запись журнала уведомлений в строку лога."""
        timestamp = orm_log.created_at.strftime("%d.%m.%Y %H:%M:%S")
        return f"[{timestamp}] [Telegram] {orm_log.message}"
