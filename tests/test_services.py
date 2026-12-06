"""Unit-тесты сервисов корзины, промокодов, авторизации и Observer."""

from unittest.mock import MagicMock

import pytest

from auth import AuthService, UserRepository
from cart import CartService
from catalog import CatalogRepository
from events import EventObserver, EventPublisher, ShopEvent, TelegramLogObserver
from models import Cart, Item, PromoCode, User
from notifications import Notifier
from promo import PromoRepository, PromoService


def test_cart_service_add_update_remove_with_mock_catalog(
    sample_item: Item,
) -> None:
    """CartService работает с реальной логикой поверх мока каталога."""
    mock_catalog = MagicMock(spec=CatalogRepository)
    mock_catalog.find_by_id.side_effect = lambda item_id: (
        sample_item if item_id == 1 else None
    )
    service = CartService(mock_catalog)
    cart = Cart()

    assert service.add_item(cart, item_id=1, quantity=0) is False
    assert service.add_item(cart, item_id=999, quantity=1) is False
    assert service.add_item(cart, item_id=1, quantity=2) is True
    assert cart.items == {1: 2}

    assert service.change_quantity(cart, item_id=999, quantity=3) is False
    assert service.change_quantity(cart, item_id=1, quantity=3) is True
    assert cart.items == {1: 3}

    assert service.remove_item(cart, item_id=999) is False
    assert service.remove_item(cart, item_id=1) is True
    assert cart.is_empty() is True


@pytest.mark.parametrize(
    ("discount_percent", "expected_total"),
    [
        (0.0, 1000.0),
        (10.0, 900.0),
        (50.0, 500.0),
        (90.0, 100.0),
    ],
)
def test_cart_service_calculate_total_boundaries(
    sample_item: Item,
    discount_percent: float,
    expected_total: float,
) -> None:
    """Проверяет расчёт стоимости со скидкой на границах 0% и 90%."""
    mock_catalog = MagicMock(spec=CatalogRepository)
    mock_catalog.find_by_id.return_value = sample_item
    service = CartService(mock_catalog)
    cart = Cart(items={1: 2})

    assert service.calculate_subtotal(cart) == 1000.0
    assert service.calculate_total(cart, discount_percent) == expected_total


def test_cart_service_empty_cart_totals_zero() -> None:
    """Пустая корзина даёт 0 позиций и нулевую сумму."""
    mock_catalog = MagicMock(spec=CatalogRepository)
    service = CartService(mock_catalog)
    empty_cart = Cart()

    assert service.get_items(empty_cart) == []
    assert service.calculate_subtotal(empty_cart) == 0.0
    assert service.calculate_total(empty_cart, 15.0) == 0.0


@pytest.mark.parametrize(
    ("code", "discount", "expected_ok"),
    [
        ("", 10.0, False),
        ("   ", 10.0, False),
        ("ZERO", 0.0, False),
        ("NEG", -1.0, False),
        ("OVER", 90.01, False),
        ("MIN1", 0.01, True),
        ("MAX90", 90.0, True),
    ],
)
def test_promo_service_create_boundaries(
    code: str,
    discount: float,
    expected_ok: bool,
) -> None:
    """PromoService валидирует пустой код и диапазон скидки (0, 90]."""
    mock_repo = MagicMock(spec=PromoRepository)
    mock_repo.get_by_code.return_value = None
    service = PromoService(mock_repo)

    success, _ = service.create_promo(code, discount)

    assert success is expected_ok
    if expected_ok:
        mock_repo.add.assert_called_once()
    else:
        mock_repo.add.assert_not_called()


def test_promo_service_duplicate_and_active_check(
    active_promo: PromoCode,
    inactive_promo: PromoCode,
) -> None:
    """Дубликат не создаётся, а неактивный промокод не возвращается."""
    mock_repo = MagicMock(spec=PromoRepository)
    mock_repo.get_by_code.return_value = active_promo
    service = PromoService(mock_repo)

    success, message = service.create_promo("dota10", 20.0)
    assert success is False
    assert "уже существует" in message
    assert service.get_active_promo("DOTA10") == active_promo

    mock_repo.get_by_code.return_value = inactive_promo
    assert service.get_active_promo("OLD50") is None


def test_auth_service_register_and_login_with_mocks(buyer_user: User) -> None:
    """AuthService проверяет границы ввода, дубликаты и уведомляет Notifier."""
    mock_users = MagicMock(spec=UserRepository)
    mock_notifier = MagicMock(spec=Notifier)
    service = AuthService(mock_users, mock_notifier)

    assert service.register("   ", "1234").success is False
    assert service.register("new_user", "").success is False

    mock_users.exists.return_value = True
    assert service.register("gamer", "1234").success is False

    mock_users.exists.return_value = False
    reg_result = service.register("new_player", "pass", initial_balance=500.0)
    assert reg_result.success is True
    assert reg_result.user is not None
    assert reg_result.user.balance == 500.0
    mock_users.add.assert_called_once()
    mock_notifier.notify.assert_called_once()

    mock_users.get_by_username.return_value = buyer_user
    assert service.login("gamer", "wrong").success is False
    assert service.login("gamer", "1234").success is True


def test_event_publisher_subscribe_unsubscribe_and_observer() -> None:
    """Observer рассылает события подписчикам и не вызывает отписанных."""
    mock_notifier = MagicMock(spec=Notifier)
    telegram_observer = TelegramLogObserver(mock_notifier)
    extra_observer = MagicMock(spec=EventObserver)

    publisher = EventPublisher()
    publisher.subscribe(telegram_observer)
    publisher.subscribe(telegram_observer)
    publisher.subscribe(extra_observer)

    event = ShopEvent(event_type="order_paid", message="Оплата #1", user_id=1)
    publisher.publish(event)

    mock_notifier.notify.assert_called_once_with(
        message="Оплата #1",
        event_type="order_paid",
        user_id=1,
    )
    extra_observer.update.assert_called_once_with(event)

    publisher.unsubscribe(extra_observer)
    publisher.publish(event)
    assert extra_observer.update.call_count == 1
