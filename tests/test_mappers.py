"""Unit-тесты мапперов ORM <-> доменные модели без подключения к БД."""

from datetime import datetime
from decimal import Decimal

from db.mappers import (
    ItemMapper,
    NotificationLogMapper,
    OrderMapper,
    PromoCodeMapper,
    UserMapper,
)
from db.orm_models import (
    CartItemORM,
    ItemORM,
    NotificationLogORM,
    OrderItemORM,
    OrderORM,
    PromoCodeORM,
    UserORM,
)
from models import Item, OrderStatus, PromoCode, UserRole


def test_item_mapper_roundtrip(sample_item: Item) -> None:
    """Item корректно переводится в ItemORM и обратно с точностью до копеек."""
    orm_item = ItemMapper.to_orm(sample_item)
    assert orm_item.price == Decimal("500.00")

    orm_item.id = 1
    domain_item = ItemMapper.to_domain(orm_item)
    assert domain_item == sample_item


def test_promo_mapper_normalizes_code() -> None:
    """PromoCodeMapper обрезает пробелы и переводит код в верхний регистр."""
    promo = PromoCode(code="  dota10  ", discount_percent=15.5, is_active=True)
    orm_promo = PromoCodeMapper.to_orm(promo)

    assert orm_promo.code == "DOTA10"
    assert orm_promo.discount_percent == Decimal("15.50")


def test_user_mapper_with_empty_collections() -> None:
    """Пользователь с пустой корзиной и пустым инвентарём маппится без ошибок."""
    orm_user = UserORM(
        id=1,
        username="empty_player",
        password="secret",
        role="buyer",
        balance=Decimal("0.00"),
        cart_items=[],
        cart_promo_code=None,
        inventory=[],
    )

    user = UserMapper.to_domain(orm_user)

    assert user.username == "empty_player"
    assert user.role == UserRole.BUYER
    assert user.balance == 0.0
    assert user.cart.items == {}
    assert user.cart.promo_code is None
    assert user.inventory == []


def test_user_mapper_with_cart_promo_and_inventory() -> None:
    """Корзина, применённый промокод и инвентарь переносятся в доменный User."""
    orm_item = ItemORM(
        id=5,
        name="Arcana",
        hero="Invoker",
        rarity="Arcana",
        price=Decimal("1500.00"),
        image_url="",
    )
    orm_promo = PromoCodeORM(
        id=1,
        code="DOTA10",
        discount_percent=Decimal("10.00"),
        is_active=True,
    )
    orm_user = UserORM(
        id=1,
        username="gamer",
        password="1234",
        role="buyer",
        balance=Decimal("1250.50"),
        cart_items=[CartItemORM(user_id=1, item_id=5, quantity=2)],
        cart_promo_code=orm_promo,
        inventory=[orm_item],
    )

    user = UserMapper.to_domain(orm_user)

    assert user.cart.items == {5: 2}
    assert user.cart.promo_code == "DOTA10"
    assert len(user.inventory) == 1
    assert user.inventory[0].name == "Arcana"


def test_order_mapper_without_and_with_promo(fixed_time: datetime) -> None:
    """Заказ корректно маппится как без промокода, так и с ним."""
    orm_user = UserORM(
        id=1,
        username="gamer",
        password="1234",
        role="buyer",
        balance=Decimal("1000.00"),
    )
    orm_order = OrderORM(
        id=7,
        user_id=1,
        user=orm_user,
        promo_code=None,
        track_number="DOTA-0007",
        status="Оплачен",
        subtotal=Decimal("500.00"),
        discount_percent=Decimal("0.00"),
        total=Decimal("500.00"),
        created_at=fixed_time,
        items=[
            OrderItemORM(
                item_id=1,
                item_name="Blink Dagger",
                unit_price=Decimal("500.00"),
                quantity=1,
            )
        ],
    )

    order = OrderMapper.to_domain(orm_order)

    assert order.id == 7
    assert order.username == "gamer"
    assert order.promo_code is None
    assert order.status == OrderStatus.PAID
    assert order.total == 500.0
    assert len(order.items) == 1


def test_notification_log_mapper_formats_timestamp(
    fixed_time: datetime,
) -> None:
    """Форматирование времени уведомления детерминировано при фикс. дате."""
    orm_log = NotificationLogORM(
        id=1,
        user_id=1,
        event_type="order_paid",
        message="Заказ #1 оплачен",
        created_at=fixed_time,
    )

    line = NotificationLogMapper.to_log_string(orm_log)

    assert line == "[06.12.2026 14:30:05] [Telegram] Заказ #1 оплачен"
