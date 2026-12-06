"""Unit-тесты валидации Pydantic DTO и граничных значений запросов."""

import pytest
from pydantic import ValidationError

from dtos.requests import (
    ApplyPromoRequest,
    BalanceDepositRequest,
    CartItemAddRequest,
    CartItemUpdateRequest,
    OrderStatusUpdateRequest,
    PromoCreateRequest,
    RegisterRequest,
)
from models import OrderStatus


@pytest.mark.parametrize(
    ("username", "password", "balance"),
    [
        ("a", "p", 0.0),
        ("u" * 50, "p" * 128, 1000.0),
    ],
)
def test_register_request_valid_boundaries(
    username: str,
    password: str,
    balance: float,
) -> None:
    """Граничные валидные логин, пароль и нулевой баланс проходят проверку."""
    dto = RegisterRequest(
        username=username,
        password=password,
        initial_balance=balance,
    )
    assert dto.username == username
    assert dto.initial_balance == balance


@pytest.mark.parametrize(
    ("username", "password", "balance"),
    [
        ("", "1234", 100.0),
        ("u" * 51, "1234", 100.0),
        ("gamer", "", 100.0),
        ("gamer", "p" * 129, 100.0),
        ("gamer", "1234", -0.01),
    ],
)
def test_register_request_invalid_boundaries(
    username: str,
    password: str,
    balance: float,
) -> None:
    """Выход за границы длины или отрицательный баланс вызывают ошибку."""
    with pytest.raises(ValidationError):
        RegisterRequest(
            username=username,
            password=password,
            initial_balance=balance,
        )


@pytest.mark.parametrize("amount", [0.01, 100.0, 999999.99])
def test_balance_deposit_valid(amount: float) -> None:
    """Положительная сумма пополнения проходит валидацию."""
    dto = BalanceDepositRequest(amount=amount)
    assert dto.amount == amount


@pytest.mark.parametrize("amount", [0.0, -0.01, -500.0])
def test_balance_deposit_non_positive_raises(amount: float) -> None:
    """Нулевая и отрицательная суммы пополнения запрещены."""
    with pytest.raises(ValidationError):
        BalanceDepositRequest(amount=amount)


@pytest.mark.parametrize(
    ("code", "discount"),
    [
        ("A", 0.01),
        ("DOTA10", 10.0),
        ("X" * 32, 90.0),
    ],
)
def test_promo_create_valid_boundaries(code: str, discount: float) -> None:
    """Допустимые границы кода (1..32) и скидки (0..90] проходят проверку."""
    dto = PromoCreateRequest(code=code, discount_percent=discount)
    assert dto.code == code
    assert dto.discount_percent == discount


@pytest.mark.parametrize(
    ("code", "discount"),
    [
        ("", 10.0),
        ("X" * 33, 10.0),
        ("ZERO", 0.0),
        ("NEG", -5.0),
        ("OVER", 90.01),
    ],
)
def test_promo_create_invalid_boundaries(code: str, discount: float) -> None:
    """Пустой/слишком длинный код и скидка вне (0, 90] вызывают ошибку."""
    with pytest.raises(ValidationError):
        PromoCreateRequest(code=code, discount_percent=discount)


def test_cart_item_add_and_update_boundaries() -> None:
    """Проверяет минимумы item_id=1, quantity=1 при добавлении и 0 при смене."""
    add_dto = CartItemAddRequest(item_id=1, quantity=1)
    assert add_dto.item_id == 1
    assert add_dto.quantity == 1

    update_zero = CartItemUpdateRequest(quantity=0)
    assert update_zero.quantity == 0

    with pytest.raises(ValidationError):
        CartItemAddRequest(item_id=0, quantity=1)

    with pytest.raises(ValidationError):
        CartItemAddRequest(item_id=1, quantity=0)

    with pytest.raises(ValidationError):
        CartItemUpdateRequest(quantity=-1)


def test_apply_promo_and_order_status_validation() -> None:
    """Проверяет пустой промокод и недопустимый статус заказа."""
    with pytest.raises(ValidationError):
        ApplyPromoRequest(code="")

    valid_status = OrderStatusUpdateRequest(status=OrderStatus.PAID)
    assert valid_status.status == OrderStatus.PAID

    with pytest.raises(ValidationError):
        OrderStatusUpdateRequest(status="Несуществующий статус")
