"""Pydantic-схемы входящих запросов REST API Dota Shop."""

import math
import re
from typing import Literal, Self

from pydantic import BaseModel, Field, field_validator, model_validator

from models import OrderStatus

PROMO_CODE_PATTERN = re.compile(r"^[A-Z0-9_-]+$")


class RegisterRequest(BaseModel):
    """Запрос на регистрацию нового покупателя."""

    username: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Уникальный логин покупателя без пробелов",
        examples=["dota_player"],
    )
    password: str = Field(
        ...,
        min_length=1,
        max_length=128,
        description="Пароль учётной записи",
        examples=["SecretPass123"],
    )
    initial_balance: float = Field(
        default=1000.0,
        ge=0.0,
        le=1_000_000.0,
        description="Начальный виртуальный баланс покупателя",
        examples=[1500.0],
    )

    @field_validator("username")
    @classmethod
    def validate_username(cls, value: str) -> str:
        """Обрезает крайние пробелы и запрещает пробелы внутри логина."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Логин не может состоять только из пробелов.")
        if any(ch.isspace() for ch in cleaned):
            raise ValueError("Логин не должен содержать пробелы.")
        return cleaned

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        """Проверяет, что пароль не состоит только из пробелов."""
        if not value.strip():
            raise ValueError("Пароль не может состоять только из пробелов.")
        return value

    @field_validator("initial_balance")
    @classmethod
    def validate_initial_balance(cls, value: float) -> float:
        """Проверяет конечность суммы и округляет её до 2 знаков."""
        if not math.isfinite(value):
            raise ValueError("Начальный баланс должен быть конечным числом.")
        return round(value, 2)


class LoginRequest(BaseModel):
    """Запрос на авторизацию пользователя."""

    username: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Логин пользователя",
        examples=["gamer"],
    )
    password: str = Field(
        ...,
        min_length=1,
        max_length=128,
        description="Пароль пользователя",
        examples=["1234"],
    )

    @field_validator("username")
    @classmethod
    def validate_username(cls, value: str) -> str:
        """Нормализует логин и отклоняет строку из одних пробелов."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Логин не может быть пустым.")
        return cleaned


class BalanceDepositRequest(BaseModel):
    """Запрос на пополнение баланса покупателя."""

    amount: float = Field(
        ...,
        gt=0.0,
        le=1_000_000.0,
        description="Сумма пополнения баланса (строго больше нуля)",
        examples=[500.0],
    )

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, value: float) -> float:
        """Проверяет конечность числа и округляет сумму до 2 знаков."""
        if not math.isfinite(value):
            raise ValueError("Сумма пополнения должна быть конечным числом.")
        return round(value, 2)


class CartItemAddRequest(BaseModel):
    """Запрос на добавление товара в корзину."""

    item_id: int = Field(
        ...,
        ge=1,
        description="Идентификатор товара из каталога",
        examples=[1],
    )
    quantity: int = Field(
        default=1,
        ge=1,
        le=99,
        description="Количество добавляемых единиц товара (от 1 до 99)",
        examples=[2],
    )


class CartItemUpdateRequest(BaseModel):
    """Запрос на изменение количества товара в корзине."""

    quantity: int = Field(
        ...,
        ge=0,
        le=99,
        description="Новое количество (0 удаляет позицию из корзины)",
        examples=[3],
    )


class ApplyPromoRequest(BaseModel):
    """Запрос на применение скидочного промокода к корзине."""

    code: str = Field(
        ...,
        min_length=1,
        max_length=32,
        description="Текстовый код купона",
        examples=["DOTA10"],
    )

    @field_validator("code")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        """Приводит код к верхнему регистру и запрещает пробелы."""
        cleaned = value.strip().upper()
        if not cleaned:
            raise ValueError("Промокод не может быть пустым.")
        if any(ch.isspace() for ch in cleaned):
            raise ValueError("Промокод не должен содержать пробелы.")
        return cleaned


class PromoCreateRequest(BaseModel):
    """Запрос администратора на создание нового промокода."""

    code: str = Field(
        ...,
        min_length=1,
        max_length=32,
        description="Код нового промокода (латиница, цифры, '_' или '-')",
        examples=["WINTER20"],
    )
    discount_percent: float = Field(
        ...,
        gt=0.0,
        le=90.0,
        description="Размер скидки в процентах (строго больше 0 и до 90)",
        examples=[20.0],
    )

    @field_validator("code")
    @classmethod
    def validate_code(cls, value: str) -> str:
        """Нормализует промокод в верхний регистр и проверяет формат."""
        cleaned = value.strip().upper()
        if not cleaned:
            raise ValueError("Код промокода не может быть пустым.")
        if not PROMO_CODE_PATTERN.fullmatch(cleaned):
            raise ValueError(
                "Код промокода может содержать только латинские буквы, "
                "цифры, символы '_' и '-'."
            )
        return cleaned

    @field_validator("discount_percent")
    @classmethod
    def validate_discount(cls, value: float) -> float:
        """Проверяет конечность процента скидки и округляет до 2 знаков."""
        if not math.isfinite(value):
            raise ValueError("Процент скидки должен быть конечным числом.")
        return round(value, 2)


class OrderStatusUpdateRequest(BaseModel):
    """Запрос администратора на смену статуса заказа."""

    status: OrderStatus = Field(
        ...,
        description="Новый статус обработки заказа",
        examples=[OrderStatus.PACKED],
    )


class CatalogFilterParams(BaseModel):
    """Параметры фильтрации и сортировки каталога предметов."""

    hero: str | None = Field(
        default=None,
        max_length=80,
        description="Фильтр по имени героя Dota 2",
        examples=["Pudge"],
    )
    rarity: str | None = Field(
        default=None,
        max_length=40,
        description="Фильтр по категории редкости (Arcana, Immortal и др.)",
        examples=["Immortal"],
    )
    min_price: float | None = Field(
        default=None,
        ge=0.0,
        description="Минимальная цена предмета",
        examples=[500.0],
    )
    max_price: float | None = Field(
        default=None,
        ge=0.0,
        description="Максимальная цена предмета",
        examples=[2500.0],
    )
    q: str | None = Field(
        default=None,
        max_length=120,
        description="Поиск по подстроке в названии предмета",
        examples=["Hook"],
    )
    sort: Literal["price_asc", "price_desc"] | None = Field(
        default=None,
        description="Сортировка по цене: price_asc или price_desc",
        examples=["price_desc"],
    )

    @field_validator("hero", "rarity", "q")
    @classmethod
    def strip_optional_text(cls, value: str | None) -> str | None:
        """Очищает пробелы и преобразует пустую строку в None."""
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @model_validator(mode="after")
    def validate_price_range(self) -> Self:
        """Проверяет, что минимальная цена не превышает максимальную."""
        if (
            self.min_price is not None
            and self.max_price is not None
            and self.min_price > self.max_price
        ):
            raise ValueError(
                "Минимальная цена (min_price) не может превышать "
                "максимальную цену (max_price)."
            )
        return self
