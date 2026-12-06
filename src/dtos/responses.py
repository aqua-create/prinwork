"""Pydantic-схемы ответов REST API Dota Shop."""

from datetime import datetime
from typing import Self

from pydantic import BaseModel, Field, model_validator

from facade import CartSummary
from models import Item, Order, PaymentResult, PromoCode, PurchaseItem, User


class ErrorResponse(BaseModel):
    """Единая схема человекочитаемого ответа при ошибке API."""

    detail: str = Field(
        ...,
        description="Человекочитаемое описание причины ошибки",
        examples=["Товар с ID 999 не найден."],
    )


class MessageResponse(BaseModel):
    """Универсальный ответ с текстовым статусом операции."""

    success: bool = Field(
        ...,
        description="Признак успешности операции",
        examples=[True],
    )
    message: str = Field(
        ...,
        description="Текстовое пояснение результата операции",
        examples=["Операция выполнена успешно."],
    )


class ItemResponse(BaseModel):
    """DTO-представление товара каталога Dota 2."""

    id: int = Field(
        ...,
        ge=1,
        description="Уникальный идентификатор товара",
        examples=[1],
    )
    name: str = Field(
        ...,
        min_length=1,
        description="Официальное внутриигровое название предмета",
        examples=["Dragonclaw Hook"],
    )
    hero: str = Field(
        ...,
        min_length=1,
        description="Имя героя, которому принадлежит предмет",
        examples=["Pudge"],
    )
    rarity: str = Field(
        ...,
        min_length=1,
        description="Категория редкости предмета",
        examples=["Immortal"],
    )
    price: float = Field(
        ...,
        gt=0.0,
        description="Стоимость предмета в виртуальной валюте",
        examples=[2000.0],
    )
    image_url: str = Field(
        default="",
        description="URL изображения предмета (если задан)",
        examples=["https://cdn.example.com/items/dragonclaw-hook.png"],
    )

    @classmethod
    def from_domain(cls, item: Item) -> Self:
        """Преобразует доменный объект Item в DTO ответа."""
        return cls(
            id=item.id,
            name=item.name,
            hero=item.hero,
            rarity=item.rarity,
            price=item.price,
            image_url=item.image_url,
        )


class UserProfileResponse(BaseModel):
    """DTO-представление профиля пользователя, баланса и инвентаря."""

    id: int | None = Field(
        default=None,
        ge=1,
        description="Уникальный идентификатор пользователя",
        examples=[1],
    )
    username: str = Field(
        ...,
        min_length=1,
        description="Логин пользователя",
        examples=["gamer"],
    )
    role: str = Field(
        ...,
        description="Роль пользователя (buyer или admin)",
        examples=["buyer"],
    )
    balance: float = Field(
        ...,
        ge=0.0,
        description="Текущий виртуальный баланс пользователя",
        examples=[2000.0],
    )
    cart_count: int = Field(
        ...,
        ge=0,
        description="Суммарное количество единиц товаров в корзине",
        examples=[2],
    )
    inventory: list[ItemResponse] = Field(
        default_factory=list,
        description="Список купленных предметов в инвентаре пользователя",
        examples=[
            [
                {
                    "id": 1,
                    "name": "Blink Dagger",
                    "hero": "Anti-Mage",
                    "rarity": "Immortal",
                    "price": 500.0,
                    "image_url": "",
                }
            ]
        ],
    )

    @classmethod
    def from_domain(cls, user: User) -> Self:
        """Преобразует доменный объект User в DTO ответа."""
        return cls(
            id=user.id,
            username=user.username,
            role=user.role.value,
            balance=user.balance,
            cart_count=user.cart.total_count(),
            inventory=[ItemResponse.from_domain(item) for item in user.inventory],
        )


class AuthResponse(BaseModel):
    """DTO ответа при регистрации или входе в учётную запись."""

    success: bool = Field(
        ...,
        description="Признак успешной аутентификации",
        examples=[True],
    )
    message: str = Field(
        ...,
        description="Поясняющее сообщение о результате авторизации",
        examples=["Вход выполнен! Добро пожаловать, gamer."],
    )
    user: UserProfileResponse | None = Field(
        default=None,
        description="Профиль авторизованного пользователя",
    )


class BalanceResponse(BaseModel):
    """DTO ответа после операции пополнения или обнуления баланса."""

    success: bool = Field(
        ...,
        description="Признак успешного изменения баланса",
        examples=[True],
    )
    message: str = Field(
        ...,
        description="Поясняющее сообщение о результате операции",
        examples=["Баланс успешно пополнен."],
    )
    balance: float = Field(
        ...,
        ge=0.0,
        description="Актуальный баланс пользователя после операции",
        examples=[2500.0],
    )


class CartLineResponse(BaseModel):
    """DTO одной товарной позиции в корзине пользователя."""

    item: ItemResponse = Field(
        ...,
        description="Информация о товаре из каталога",
    )
    quantity: int = Field(
        ...,
        ge=1,
        description="Количество единиц данного товара в корзине",
        examples=[2],
    )
    line_total: float = Field(
        ...,
        ge=0.0,
        description="Стоимость позиции (цена × количество)",
        examples=[1000.0],
    )


class CartResponse(BaseModel):
    """DTO полного состояния корзины со скидкой и итоговой суммой."""

    items: list[CartLineResponse] = Field(
        default_factory=list,
        description="Позиции товаров в корзине",
    )
    total_count: int = Field(
        ...,
        ge=0,
        description="Общее количество единиц товаров в корзине",
        examples=[2],
    )
    subtotal: float = Field(
        ...,
        ge=0.0,
        description="Сумма товаров в корзине без учёта скидки",
        examples=[1000.0],
    )
    promo_code: str | None = Field(
        default=None,
        description="Активный промокод, применённый к корзине",
        examples=["DOTA10"],
    )
    discount_percent: float = Field(
        default=0.0,
        ge=0.0,
        le=90.0,
        description="Применённый процент скидки",
        examples=[10.0],
    )
    total: float = Field(
        ...,
        ge=0.0,
        description="Итоговая сумма к оплате с учётом скидки",
        examples=[900.0],
    )

    @model_validator(mode="after")
    def validate_totals(self) -> Self:
        """Проверяет, что итоговая сумма со скидкой не превышает subtotal."""
        if self.total > round(self.subtotal + 0.01, 2):
            raise ValueError(
                "Итоговая сумма корзины не может превышать сумму без скидки."
            )
        return self

    @classmethod
    def from_summary(cls, summary: CartSummary) -> Self:
        """Преобразует CartSummary фасада в DTO ответа."""
        return cls(
            items=[
                CartLineResponse(
                    item=ItemResponse.from_domain(line.item),
                    quantity=line.quantity,
                    line_total=line.line_total,
                )
                for line in summary.lines
            ],
            total_count=summary.total_count,
            subtotal=summary.subtotal,
            promo_code=summary.promo_code,
            discount_percent=summary.discount_percent,
            total=summary.total,
        )


class OrderItemResponse(BaseModel):
    """DTO отдельной позиции внутри оформленного заказа."""

    item_id: int | None = Field(
        default=None,
        ge=1,
        description="Идентификатор товара (или null, если удалён из каталога)",
        examples=[1],
    )
    item_name: str = Field(
        ...,
        min_length=1,
        description="Название товара на момент покупки",
        examples=["Blink Dagger"],
    )
    unit_price: float = Field(
        ...,
        ge=0.0,
        description="Цена за одну единицу на момент покупки",
        examples=[500.0],
    )
    quantity: int = Field(
        ...,
        ge=1,
        description="Купленное количество единиц товара",
        examples=[2],
    )
    subtotal: float = Field(
        ...,
        ge=0.0,
        description="Стоимость позиции внутри заказа",
        examples=[1000.0],
    )

    @classmethod
    def from_domain(cls, item: PurchaseItem) -> Self:
        """Преобразует PurchaseItem в DTO ответа."""
        return cls(
            item_id=item.item_id,
            item_name=item.item_name,
            unit_price=item.unit_price,
            quantity=item.quantity,
            subtotal=item.subtotal(),
        )


class OrderResponse(BaseModel):
    """DTO оформленного и оплаченного заказа."""

    id: int = Field(
        ...,
        ge=1,
        description="Уникальный идентификатор заказа",
        examples=[1],
    )
    username: str = Field(
        ...,
        min_length=1,
        description="Логин покупателя, оформившего заказ",
        examples=["gamer"],
    )
    track_number: str = Field(
        ...,
        min_length=1,
        description="Уникальный трек-номер заказа",
        examples=["DOTA-0001"],
    )
    status: str = Field(
        ...,
        description="Текущий статус обработки заказа",
        examples=["Оплачен"],
    )
    subtotal: float = Field(
        ...,
        ge=0.0,
        description="Сумма заказа до применения промокода",
        examples=[1000.0],
    )
    discount_percent: float = Field(
        ...,
        ge=0.0,
        le=90.0,
        description="Процент применённой скидки",
        examples=[10.0],
    )
    total: float = Field(
        ...,
        ge=0.0,
        description="Итоговая оплаченная сумма заказа",
        examples=[900.0],
    )
    promo_code: str | None = Field(
        default=None,
        description="Код применённого промокода",
        examples=["DOTA10"],
    )
    created_at: datetime = Field(
        ...,
        description="Дата и время оформления заказа в формате ISO 8601",
        examples=["2026-12-06T14:30:05Z"],
    )
    items: list[OrderItemResponse] = Field(
        default_factory=list,
        description="Список позиций, входящих в заказ",
    )

    @model_validator(mode="after")
    def validate_order_totals(self) -> Self:
        """Проверяет, что итоговая сумма заказа не превышает subtotal."""
        if self.total > round(self.subtotal + 0.01, 2):
            raise ValueError(
                "Итоговая сумма заказа не может превышать сумму без скидки."
            )
        return self

    @classmethod
    def from_domain(cls, order: Order) -> Self:
        """Преобразует доменный объект Order в DTO ответа."""
        return cls(
            id=order.id,
            username=order.username,
            track_number=order.track_number,
            status=order.status.value,
            subtotal=order.subtotal,
            discount_percent=order.discount_percent,
            total=order.total,
            promo_code=order.promo_code,
            created_at=order.created_at,
            items=[OrderItemResponse.from_domain(i) for i in order.items],
        )


class PaymentResponse(BaseModel):
    """DTO результата оплаты корзины с баланса."""

    success: bool = Field(
        ...,
        description="Признак успешного проведения оплаты",
        examples=[True],
    )
    message: str = Field(
        ...,
        description="Итоговое сообщение об оплате",
        examples=["Успешная оплата! Предметы отправлены в ваш инвентарь."],
    )
    total: float = Field(
        ...,
        ge=0.0,
        description="Списанная сумма заказа",
        examples=[900.0],
    )
    remaining_balance: float = Field(
        ...,
        ge=0.0,
        description="Остаток на балансе покупателя после оплаты",
        examples=[1100.0],
    )
    order: OrderResponse | None = Field(
        default=None,
        description="Созданный заказ при успешной оплате",
    )

    @classmethod
    def from_domain(cls, result: PaymentResult) -> Self:
        """Преобразует PaymentResult в DTO ответа."""
        return cls(
            success=result.success,
            message=result.message,
            total=result.total,
            remaining_balance=result.remaining_balance,
            order=(
                OrderResponse.from_domain(result.order)
                if result.order is not None
                else None
            ),
        )


class PromoCodeResponse(BaseModel):
    """DTO скидочного промокода."""

    id: int | None = Field(
        default=None,
        ge=1,
        description="Уникальный идентификатор промокода",
        examples=[1],
    )
    code: str = Field(
        ...,
        min_length=1,
        max_length=32,
        description="Текстовый код купона",
        examples=["DOTA10"],
    )
    discount_percent: float = Field(
        ...,
        gt=0.0,
        le=90.0,
        description="Размер скидки в процентах",
        examples=[10.0],
    )
    is_active: bool = Field(
        ...,
        description="Флаг активности промокода",
        examples=[True],
    )

    @classmethod
    def from_domain(cls, promo: PromoCode) -> Self:
        """Преобразует доменный PromoCode в DTO ответа."""
        return cls(
            id=promo.id,
            code=promo.code,
            discount_percent=promo.discount_percent,
            is_active=promo.is_active,
        )


class NotificationLogsResponse(BaseModel):
    """DTO списка записей журнала уведомлений администратора."""

    logs: list[str] = Field(
        default_factory=list,
        description="Хронологическая лента системных событий (Telegram-лог)",
        examples=[
            [
                (
                    "[06.12.2026 14:30:05] [Telegram] Новый оплаченный заказ "
                    "#1 (DOTA-0001) от gamer на сумму 900.0."
                ),
            ],
        ],
    )
