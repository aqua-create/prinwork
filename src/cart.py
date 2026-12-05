"""Сервис бизнес-логики для работы с корзиной пользователя."""

from catalog import CatalogRepository
from models import Cart, Item


class CartService:
    """Управляет содержимым корзины и расчётом её стоимости."""

    def __init__(self, catalog: CatalogRepository) -> None:
        """Инициализирует сервис ссылкой на репозиторий каталога."""
        self._catalog = catalog

    def add_item(
        self,
        cart: Cart,
        item_id: int,
        quantity: int = 1,
    ) -> bool:
        """Добавляет товар из каталога в корзину, если он существует."""
        if quantity <= 0:
            return False
        item = self._catalog.find_by_id(item_id)
        if item is None:
            return False
        cart.add(item_id, quantity)
        return True

    def remove_item(self, cart: Cart, item_id: int) -> bool:
        """Удаляет товар из корзины, если он там присутствует."""
        if item_id not in cart.items:
            return False
        cart.remove(item_id)
        return True

    def change_quantity(
        self,
        cart: Cart,
        item_id: int,
        quantity: int,
    ) -> bool:
        """Изменяет количество товара в корзине или удаляет его при <= 0."""
        if item_id not in cart.items:
            return False
        cart.set_quantity(item_id, quantity)
        return True

    def get_items(self, cart: Cart) -> list[tuple[Item, int]]:
        """Возвращает список пар (товар, количество) для отображения."""
        result: list[tuple[Item, int]] = []
        for item_id, quantity in cart.items.items():
            item = self._catalog.find_by_id(item_id)
            if item is not None:
                result.append((item, quantity))
        return result

    def calculate_subtotal(self, cart: Cart) -> float:
        """Подсчитывает стоимость корзины без учёта скидки."""
        total = sum(item.price * quantity for item, quantity in self.get_items(cart))
        return round(total, 2)

    def calculate_total(
        self,
        cart: Cart,
        discount_percent: float = 0.0,
    ) -> float:
        """Подсчитывает итоговую стоимость корзины с учётом скидки."""
        subtotal = self.calculate_subtotal(cart)
        discount = subtotal * (discount_percent / 100.0)
        return round(subtotal - discount, 2)
