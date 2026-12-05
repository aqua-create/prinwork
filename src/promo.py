"""Хранение и управление скидочными промокодами Dota Shop."""

from abc import ABC, abstractmethod

from models import PromoCode


class PromoRepository(ABC):
    """Абстрактный интерфейс репозитория промокодов."""

    @abstractmethod
    def add(self, promo: PromoCode) -> None:
        """Сохраняет промокод в хранилище."""

    @abstractmethod
    def get_by_code(self, code: str) -> PromoCode | None:
        """Находит промокод по текстовому коду или возвращает None."""

    @abstractmethod
    def get_all(self) -> list[PromoCode]:
        """Возвращает список всех созданных промокодов."""


class InMemoryPromoRepository(PromoRepository):
    """Реализация хранилища промокодов в оперативной памяти."""

    def __init__(self, initial_promos: list[PromoCode] | None = None) -> None:
        """Инициализирует хранилище необязательным списком промокодов."""
        self._promos: dict[str, PromoCode] = {}
        if initial_promos is not None:
            for promo in initial_promos:
                self.add(promo)

    def add(self, promo: PromoCode) -> None:
        """Добавляет промокод в словарь в верхнем регистре."""
        self._promos[promo.code.strip().upper()] = promo

    def get_by_code(self, code: str) -> PromoCode | None:
        """Ищет промокод без учёта регистра."""
        return self._promos.get(code.strip().upper())

    def get_all(self) -> list[PromoCode]:
        """Возвращает список всех промокодов."""
        return list(self._promos.values())


class PromoService:
    """Сервис создания, проверки и деактивации промокодов."""

    def __init__(self, promo_repository: PromoRepository) -> None:
        """Инициализирует сервис репозиторием промокодов."""
        self._repo = promo_repository

    def create_promo(
        self,
        code: str,
        discount_percent: float,
    ) -> tuple[bool, str]:
        """Создаёт новый активный промокод с проверкой корректности данных."""
        clean_code = code.strip().upper()
        if not clean_code:
            return False, "Код промокода не может быть пустым."
        if discount_percent <= 0 or discount_percent > 90:
            return False, "Скидка должна быть от 1 до 90 процентов."
        if self._repo.get_by_code(clean_code) is not None:
            return False, "Такой промокод уже существует."

        promo = PromoCode(
            code=clean_code,
            discount_percent=round(discount_percent, 2),
        )
        self._repo.add(promo)
        return (
            True,
            f"Промокод {promo.code} на {promo.discount_percent}% создан.",
        )

    def get_active_promo(self, code: str) -> PromoCode | None:
        """Возвращает промокод, если он существует и активен."""
        promo = self._repo.get_by_code(code)
        if promo is None or not promo.is_active:
            return None
        return promo

    def deactivate_promo(self, code: str) -> bool:
        """Отключает существующий активный промокод."""
        promo = self._repo.get_by_code(code)
        if promo is None or not promo.is_active:
            return False
        promo.is_active = False
        return True

    def get_all(self) -> list[PromoCode]:
        """Возвращает список всех промокодов для панели администратора."""
        return self._repo.get_all()
