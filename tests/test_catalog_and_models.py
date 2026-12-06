"""Unit-тесты доменных моделей, стратегий фильтрации и FilterFactory."""

import pytest

from catalog import (
    CompositeFilter,
    FilterFactory,
    HeroFilter,
    MaxPriceFilter,
    MinPriceFilter,
    NameSearchFilter,
    RarityFilter,
)
from models import Cart, Item, User


@pytest.mark.parametrize(
    ("amount", "expected_ok", "expected_balance"),
    [
        (0.0, False, 2000.0),
        (-100.0, False, 2000.0),
        (0.01, True, 2000.01),
        (500.0, True, 2500.0),
    ],
)
def test_user_deposit_boundaries(
    buyer_user: User,
    amount: float,
    expected_ok: bool,
    expected_balance: float,
) -> None:
    """Проверяет пополнение на нулевую, отрицательную и граничную суммы."""
    assert buyer_user.deposit(amount) is expected_ok
    assert buyer_user.balance == expected_balance


@pytest.mark.parametrize(
    ("amount", "expected_ok", "expected_balance"),
    [
        (0.0, False, 2000.0),
        (-50.0, False, 2000.0),
        (2000.0, True, 0.0),
        (2000.01, False, 2000.0),
    ],
)
def test_user_withdraw_boundaries(
    buyer_user: User,
    amount: float,
    expected_ok: bool,
    expected_balance: float,
) -> None:
    """Проверяет списание на границе баланса и превышение на 1 копейку."""
    assert buyer_user.withdraw(amount) is expected_ok
    assert buyer_user.balance == expected_balance


def test_user_reset_balance_sets_zero(buyer_user: User) -> None:
    """Обнуление баланса выставляет ровно 0.0."""
    buyer_user.reset_balance()
    assert buyer_user.balance == 0.0


def test_cart_operations_and_empty_state() -> None:
    """Проверяет пустую корзину, накопление количества и удаление при <= 0."""
    cart = Cart()
    assert cart.is_empty() is True
    assert cart.total_count() == 0

    cart.add(1, 0)
    cart.add(1, -2)
    assert cart.is_empty() is True

    cart.add(1, 2)
    cart.add(1, 3)
    assert cart.items == {1: 5}
    assert cart.total_count() == 5

    cart.set_quantity(1, 0)
    assert cart.is_empty() is True

    cart.add(2, 1)
    cart.promo_code = "DOTA10"
    cart.clear()
    assert cart.is_empty() is True
    assert cart.promo_code is None


@pytest.mark.parametrize(
    ("min_price", "max_price", "expected_ids"),
    [
        (500.0, 500.0, [1]),
        (500.01, 1599.99, []),
        (1600.0, 2000.0, [2, 3]),
        (0.0, 5000.0, [1, 2, 3]),
    ],
)
def test_price_filters_boundaries(
    sample_items: list[Item],
    min_price: float,
    max_price: float,
    expected_ids: list[int],
) -> None:
    """MinPriceFilter и MaxPriceFilter включают граничные значения цены."""
    combined = CompositeFilter([MinPriceFilter(min_price), MaxPriceFilter(max_price)])
    matched = [item.id for item in sample_items if combined.matches(item)]
    assert matched == expected_ids


def test_filter_factory_combinations_and_empty_criteria(
    sample_items: list[Item],
) -> None:
    """FilterFactory без фильтров пропускает всё, а с критериями сужает."""
    empty_filter = FilterFactory.create(hero="   ", rarity="", query=" ")
    assert [i.id for i in sample_items if empty_filter.matches(i)] == [1, 2, 3]

    complex_filter = FilterFactory.create(
        hero="pudge",
        rarity="immortal",
        min_price=1500.0,
        max_price=2000.0,
        query="hook",
    )
    matched = [item for item in sample_items if complex_filter.matches(item)]
    assert len(matched) == 1
    assert matched[0].name == "Dragonclaw Hook"


def test_individual_text_filters_case_insensitive(sample_item: Item) -> None:
    """Текстовые фильтры не зависят от регистра и лишних пробелов."""
    assert HeroFilter("  anti-mage ").matches(sample_item) is True
    assert RarityFilter(" IMMORTAL ").matches(sample_item) is True
    assert NameSearchFilter("DAGGER").matches(sample_item) is True
    assert NameSearchFilter("Arcana").matches(sample_item) is False
