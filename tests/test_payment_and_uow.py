"""Unit-тесты BalancePaymentProcessor и SqlAlchemyUnitOfWork с моками БД."""

from datetime import datetime
from unittest.mock import MagicMock

import pytest

from auth import UserRepository
from cart import CartService
from catalog import CatalogRepository
from db.uow import SqlAlchemyUnitOfWork
from events import EventPublisher, TelegramLogObserver
from models import (
    Item,
    Order,
    OrderStatus,
    PromoCode,
    PurchaseItem,
    User,
)
from notifications import Notifier
from orders import OrderRepository
from payment import BalancePaymentProcessor
from promo import PromoRepository, PromoService


def _make_processor(
    items: list[Item],
    promo: PromoCode | None = None,
    fixed_time: datetime | None = None,
) -> tuple[
    BalancePaymentProcessor,
    MagicMock,
    MagicMock,
    MagicMock,
]:
    """Собирает BalancePaymentProcessor с реальными сервисами и моками БД."""
    items_by_id = {item.id: item for item in items}
    mock_catalog = MagicMock(spec=CatalogRepository)
    mock_catalog.find_by_id.side_effect = items_by_id.get

    mock_promo_repo = MagicMock(spec=PromoRepository)
    mock_promo_repo.get_by_code.return_value = promo

    mock_orders = MagicMock(spec=OrderRepository)
    mock_orders.create.side_effect = lambda **kwargs: Order(
        id=1,
        username=kwargs["username"],
        items=kwargs["items"],
        subtotal=kwargs["subtotal"],
        discount_percent=kwargs["discount_percent"],
        total=kwargs["total"],
        promo_code=kwargs["promo_code"],
        status=OrderStatus.PAID,
        track_number="DOTA-0001",
        created_at=fixed_time or datetime.now(),
    )

    mock_users = MagicMock(spec=UserRepository)
    mock_notifier = MagicMock(spec=Notifier)
    publisher = EventPublisher()
    publisher.subscribe(TelegramLogObserver(mock_notifier))

    processor = BalancePaymentProcessor(
        cart_service=CartService(mock_catalog),
        promo_service=PromoService(mock_promo_repo),
        order_repository=mock_orders,
        user_repository=mock_users,
        event_publisher=publisher,
    )
    return processor, mock_orders, mock_users, mock_notifier


def test_payment_empty_cart_fails(
    buyer_user: User,
    sample_items: list[Item],
) -> None:
    """Оплата пустой корзины завершается отказом без обращения к заказам."""
    processor, mock_orders, mock_users, mock_notifier = _make_processor(sample_items)

    result = processor.process_payment(buyer_user)

    assert result.success is False
    assert result.message == "Корзина пуста."
    mock_orders.create.assert_not_called()
    mock_users.save.assert_not_called()
    mock_notifier.notify.assert_not_called()


def test_payment_insufficient_balance_publishes_failure_event(
    buyer_user: User,
    sample_items: list[Item],
) -> None:
    """При нехватке 1 копейки баланс не списывается и уходит событие ошибки."""
    buyer_user.balance = 499.99
    buyer_user.cart.add(1, 1)
    processor, mock_orders, mock_users, mock_notifier = _make_processor(sample_items)

    result = processor.process_payment(buyer_user)

    assert result.success is False
    assert buyer_user.balance == 499.99
    assert buyer_user.cart.items == {1: 1}
    mock_orders.create.assert_not_called()
    mock_users.save.assert_not_called()
    mock_notifier.notify.assert_called_once()
    assert mock_notifier.notify.call_args.kwargs["event_type"] == ("payment_failed")


def test_payment_success_with_promo_and_no_duplicate_inventory(
    buyer_user: User,
    sample_items: list[Item],
    active_promo: PromoCode,
    fixed_time: datetime,
) -> None:
    """Успешная оплата применяет промокод, чистит корзину и не дублит скины."""
    buyer_user.balance = 900.0
    buyer_user.inventory = [sample_items[0]]
    buyer_user.cart.add(1, 2)
    buyer_user.cart.promo_code = "DOTA10"

    processor, mock_orders, mock_users, mock_notifier = _make_processor(
        sample_items,
        promo=active_promo,
        fixed_time=fixed_time,
    )

    result = processor.process_payment(buyer_user)

    assert result.success is True
    assert result.total == 900.0
    assert buyer_user.balance == 0.0
    assert buyer_user.cart.is_empty() is True
    assert len(buyer_user.inventory) == 1
    assert result.order is not None
    assert result.order.promo_code == "DOTA10"
    assert result.order.items == [
        PurchaseItem(
            item_name="Blink Dagger",
            unit_price=500.0,
            quantity=2,
            item_id=1,
        )
    ]
    mock_orders.create.assert_called_once()
    mock_users.save.assert_called_once_with(buyer_user)
    mock_notifier.notify.assert_called_once()
    assert mock_notifier.notify.call_args.kwargs["event_type"] == "order_paid"


def test_payment_ignores_inactive_promo(
    buyer_user: User,
    sample_items: list[Item],
    inactive_promo: PromoCode,
    fixed_time: datetime,
) -> None:
    """Отключённый промокод не даёт скидку при оплате."""
    buyer_user.balance = 500.0
    buyer_user.cart.add(1, 1)
    buyer_user.cart.promo_code = "OLD50"

    processor, _, _, _ = _make_processor(
        sample_items,
        promo=inactive_promo,
        fixed_time=fixed_time,
    )

    result = processor.process_payment(buyer_user)

    assert result.success is True
    assert result.total == 500.0
    assert result.order is not None
    assert result.order.promo_code is None
    assert result.order.discount_percent == 0.0


def test_uow_commits_and_closes_session() -> None:
    """Unit of Work при явном commit фиксирует транзакцию и закрывает сессию."""
    mock_session = MagicMock()
    uow = SqlAlchemyUnitOfWork(MagicMock(return_value=mock_session))

    with uow:
        uow.commit()

    mock_session.commit.assert_called_once()
    mock_session.rollback.assert_not_called()
    mock_session.close.assert_called_once()


def test_uow_rolls_back_without_commit_and_on_exception() -> None:
    """Без commit и при исключении Unit of Work автоматически делает rollback."""
    mock_session_no_commit = MagicMock()
    uow_no_commit = SqlAlchemyUnitOfWork(MagicMock(return_value=mock_session_no_commit))
    with uow_no_commit:
        pass

    mock_session_no_commit.rollback.assert_called_once()
    mock_session_no_commit.close.assert_called_once()

    mock_session_err = MagicMock()
    uow_err = SqlAlchemyUnitOfWork(MagicMock(return_value=mock_session_err))

    with pytest.raises(RuntimeError, match="DB failure"), uow_err:
        raise RuntimeError("DB failure")

    mock_session_err.rollback.assert_called_once()
    mock_session_err.close.assert_called_once()
