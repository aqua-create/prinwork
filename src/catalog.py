"""Каталог товаров, стратегии фильтрации и фабрика фильтров Dota Shop."""

from abc import ABC, abstractmethod

from models import Item

DEFAULT_ITEMS: list[Item] = [
    Item(1, "Blink Dagger", "Anti-Mage", "Immortal", 500.0),
    Item(2, "Arcana", "Juggernaut", "Arcana", 1500.0),
    Item(3, "Dragonclaw Hook", "Pudge", "Immortal", 2000.0),
    Item(4, "Golden Baby Roshan", "Все герои", "Immortal", 3000.0),
    Item(5, "Inscribed Demon Eater", "Shadow Fiend", "Arcana", 1800.0),
    Item(6, "Manifold Paradox", "Phantom Assassin", "Arcana", 1600.0),
    Item(7, "Blades of Voth Domosh", "Legion Commander", "Arcana", 1700.0),
    Item(8, "Feast of Abscession", "Pudge", "Arcana", 1900.0),
    Item(9, "Great Sage's Reckoning", "Monkey King", "Arcana", 1400.0),
    Item(10, "Fractal Horns of Inner Abysm", "Terrorblade", "Arcana", 2200.0),
]


class ItemFilter(ABC):
    """Абстрактная стратегия фильтрации товаров в каталоге."""

    @abstractmethod
    def matches(self, item: Item) -> bool:
        """Проверяет, соответствует ли товар условию фильтра."""


class HeroFilter(ItemFilter):
    """Фильтр товаров по имени героя."""

    def __init__(self, hero: str) -> None:
        """Инициализирует фильтр целевым именем героя."""
        self._hero = hero.strip().lower()

    def matches(self, item: Item) -> bool:
        """Возвращает True, если имя героя содержит искомую подстроку."""
        return self._hero in item.hero.lower()


class RarityFilter(ItemFilter):
    """Фильтр товаров по редкости."""

    def __init__(self, rarity: str) -> None:
        """Инициализирует фильтр целевой редкостью."""
        self._rarity = rarity.strip().lower()

    def matches(self, item: Item) -> bool:
        """Возвращает True, если редкость товара совпадает с заданной."""
        return item.rarity.lower() == self._rarity


class MaxPriceFilter(ItemFilter):
    """Фильтр товаров с ценой не выше указанного порога."""

    def __init__(self, max_price: float) -> None:
        """Инициализирует фильтр максимальной ценой."""
        self._max_price = max_price

    def matches(self, item: Item) -> bool:
        """Возвращает True, если цена товара не превышает максимум."""
        return item.price <= self._max_price


class MinPriceFilter(ItemFilter):
    """Фильтр товаров с ценой не ниже указанного порога."""

    def __init__(self, min_price: float) -> None:
        """Инициализирует фильтр минимальной ценой."""
        self._min_price = min_price

    def matches(self, item: Item) -> bool:
        """Возвращает True, если цена товара не ниже минимума."""
        return item.price >= self._min_price


class NameSearchFilter(ItemFilter):
    """Фильтр поиска товаров по подстроке в названии."""

    def __init__(self, query: str) -> None:
        """Инициализирует фильтр строкой поиска."""
        self._query = query.strip().lower()

    def matches(self, item: Item) -> bool:
        """Возвращает True, если название предмета содержит запрос."""
        return self._query in item.name.lower()


class CompositeFilter(ItemFilter):
    """Составной фильтр, объединяющий несколько стратегий через И."""

    def __init__(self, filters: list[ItemFilter]) -> None:
        """Инициализирует составной фильтр списком дочерних фильтров."""
        self._filters = filters

    def matches(self, item: Item) -> bool:
        """Возвращает True, если товар проходит все активные фильтры."""
        return all(item_filter.matches(item) for item_filter in self._filters)


class FilterFactory:
    """Фабрика создания фильтров каталога по параметрам запроса."""

    @staticmethod
    def create(
        hero: str | None = None,
        rarity: str | None = None,
        min_price: float | None = None,
        max_price: float | None = None,
        query: str | None = None,
    ) -> ItemFilter:
        """Собирает единый объект ItemFilter из переданных критериев."""
        active_filters: list[ItemFilter] = []
        if hero and hero.strip():
            active_filters.append(HeroFilter(hero))
        if rarity and rarity.strip():
            active_filters.append(RarityFilter(rarity))
        if min_price is not None:
            active_filters.append(MinPriceFilter(min_price))
        if max_price is not None:
            active_filters.append(MaxPriceFilter(max_price))
        if query and query.strip():
            active_filters.append(NameSearchFilter(query))
        return CompositeFilter(active_filters)


class CatalogRepository(ABC):
    """Абстрактный интерфейс репозитория каталога товаров."""

    @abstractmethod
    def get_all(self) -> list[Item]:
        """Возвращает список всех товаров каталога."""

    @abstractmethod
    def find_by_id(self, item_id: int) -> Item | None:
        """Находит товар по идентификатору или возвращает None."""

    @abstractmethod
    def filter(self, item_filter: ItemFilter) -> list[Item]:
        """Возвращает список товаров, удовлетворяющих переданному фильтру."""

    @abstractmethod
    def sort_by_price(self, descending: bool = False) -> list[Item]:
        """Возвращает список товаров, отсортированных по цене."""
