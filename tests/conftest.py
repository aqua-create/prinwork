"""Общие pytest-фикстуры для изолированных unit-тестов Dota Shop."""

from datetime import UTC, datetime

import pytest

from models import Cart, Item, PromoCode, User, UserRole


@pytest.fixture
def sample_item() -> Item:
    """Возвращает один тестовый предмет каталога."""
    return Item(
        id=1,
        name="Blink Dagger",
        hero="Anti-Mage",
        rarity="Immortal",
        price=500.0,
        image_url="",
    )


@pytest.fixture
def sample_items(sample_item: Item) -> list[Item]:
    """Возвращает небольшой набор предметов разных редкостей и цен."""
    return [
        sample_item,
        Item(
            id=2,
            name="Manifold Paradox",
            hero="Phantom Assassin",
            rarity="Arcana",
            price=1600.0,
            image_url="",
        ),
        Item(
            id=3,
            name="Dragonclaw Hook",
            hero="Pudge",
            rarity="Immortal",
            price=2000.0,
            image_url="",
        ),
    ]


@pytest.fixture
def buyer_user() -> User:
    """Возвращает нового покупателя с пустой корзиной и инвентарём."""
    return User(
        id=1,
        username="gamer",
        password="1234",
        role=UserRole.BUYER,
        balance=2000.0,
        cart=Cart(),
        inventory=[],
    )


@pytest.fixture
def admin_user() -> User:
    """Возвращает администратора без средств на балансе."""
    return User(
        id=2,
        username="admin",
        password="admin",
        role=UserRole.ADMIN,
        balance=0.0,
        cart=Cart(),
        inventory=[],
    )


@pytest.fixture
def active_promo() -> PromoCode:
    """Возвращает активный промокод на 10%."""
    return PromoCode(
        id=1,
        code="DOTA10",
        discount_percent=10.0,
        is_active=True,
    )


@pytest.fixture
def inactive_promo() -> PromoCode:
    """Возвращает отключённый промокод."""
    return PromoCode(
        id=2,
        code="OLD50",
        discount_percent=50.0,
        is_active=False,
    )


@pytest.fixture
def fixed_time() -> datetime:
    """Возвращает фиксированную метку времени для детерминированных тестов."""
    return datetime(2026, 12, 6, 14, 30, 5, tzinfo=UTC)
