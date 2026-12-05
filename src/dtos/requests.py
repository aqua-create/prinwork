"""Pydantic-схемы входящих запросов REST API Dota Shop."""

from pydantic import BaseModel, Field

from models import OrderStatus


class RegisterRequest(BaseModel):
    """Запрос на регистрацию нового покупателя."""

    username: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Уникальный логин покупателя",
    )
    password: str = Field(
        ...,
        min_length=1,
        max_length=128,
        description="Пароль учётной записи",
    )
    initial_balance: float = Field(
        default=1000.0,
        ge=0.0,
        description="Начальный баланс покупателя",
    )


class LoginRequest(BaseModel):
    """Запрос на авторизацию пользователя."""

    username: str = Field(..., min_length=1, description="Логин пользователя")
    password: str = Field(..., min_length=1, description="Пароль пользователя")


class BalanceDepositRequest(BaseModel):
    """Запрос на пополнение баланса покупателя."""

    amount: float = Field(
        ...,
        gt=0.0,
        description="Сумма пополнения баланса (строго больше нуля)",
    )


class CartItemAddRequest(BaseModel):
    """Запрос на добавление товара в корзину."""

    item_id: int = Field(..., ge=1, description="Идентификатор товара")
    quantity: int = Field(
        default=1,
        ge=1,
        description="Количество добавляемых единиц товара",
    )


class CartItemUpdateRequest(BaseModel):
    """Запрос на изменение количества товара в корзине."""

    quantity: int = Field(
        ...,
        ge=0,
        description="Новое количество (0 удаляет позицию из корзины)",
    )


class ApplyPromoRequest(BaseModel):
    """Запрос на применение скидочного промокода к корзине."""

    code: str = Field(..., min_length=1, max_length=32, description="Код купона")


class PromoCreateRequest(BaseModel):
    """Запрос администратора на создание нового промокода."""

    code: str = Field(
        ...,
        min_length=1,
        max_length=32,
        description="Текст нового промокода",
    )
    discount_percent: float = Field(
        ...,
        gt=0.0,
        le=90.0,
        description="Размер скидки в процентах (от 1 до 90)",
    )


class OrderStatusUpdateRequest(BaseModel):
    """Запрос администратора на смену статуса заказа."""

    status: OrderStatus = Field(..., description="Новый статус обработки заказа")
