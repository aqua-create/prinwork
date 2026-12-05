"""Управление скидочными промокодами Dota Shop."""

from abc import ABC, abstractmethod

from models import PromoCode


class PromoRepository(ABC):
    """Абстрактный интерфейс репозитория промокодов."""

    @abstractmethod
    def get_by_code(self, code: str) -> PromoCode | None:
        """Возвращает промокод по тексту или None."""

    @abstractmethod
    def get_all(self) -> list[PromoCode]:
        """Возвращает список всех промокодов."""

    @abstractmethod
    def add(self, promo: PromoCode) -> None:
        """Сохраняет новый промокод в хранилище."""

    @abstractmethod
    def deactivate(self, code: str) -> bool:
        """Отключает активный промокод и возвращает True при успехе."""


class PromoService:
    """Сервис создания, проверки и отключения промокодов."""

    def __init__(self, repository: PromoRepository) -> None:
        """Инициализирует сервис репозиторием промокодов."""
        self._repository = repository

    def create_promo(
        self,
        code: str,
        discount_percent: float,
    ) -> tuple[bool, str]:
        """Создаёт новый активный промокод после валидации."""
        clean_code = code.strip().upper()
        if not clean_code:
            return False, "Код промокода не может быть пустым."
        if discount_percent <= 0 or discount_percent > 90:
            return False, "Скидка должна быть в диапазоне от 1 до 90%."
        if self._repository.get_by_code(clean_code) is not None:
            return False, f"Промокод {clean_code} уже существует."

        promo = PromoCode(
            code=clean_code,
            discount_percent=round(discount_percent, 2),
            is_active=True,
        )
        self._repository.add(promo)
        return (
            True,
            f"Промокод {promo.code} (-{promo.discount_percent}%) создан.",
        )

    def get_active_promo(self, code: str) -> PromoCode | None:
        """Возвращает промокод, если он существует и активен."""
        promo = self._repository.get_by_code(code)
        if promo is None or not promo.is_active:
            return None
        return promo

    def deactivate_promo(self, code: str) -> bool:
        """Отключает указанный промокод."""
        return self._repository.deactivate(code)

    def get_all(self) -> list[PromoCode]:
        """Возвращает список всех промокодов."""
        return self._repository.get_all()
