"""Pydantic-схемы ответов REST API Dota Shop."""

from datetime import datetime

from pydantic import BaseModel, Field

from facade import CartSummary
from models import Item, Order, PaymentResult, PromoCode, PurchaseItem, User


class MessageResponse(BaseModel):
    """Универсальный ответ с текстовым статусом операции."""

    success: bool = Field(..., description="Признак успешности операции")
    message: str = Field(..., description="Текстовое пояснение результата")


class ItemResponse(BaseModel):
    """DTO-представление товара каталога."""

    id: int
    name: str
    hero: str
    rarity: str
    price: float
    image_url: str = ""

    @classmethod
    def from_domain(cls, item: Item) -> "ItemResponse":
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

    id: int | None
    username: str
    role: str
    balance: float
    cart_count: int
    inventory: list[ItemResponse]

    @classmethod
    def from_domain(cls, user: User) -> "UserProfileResponse":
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
    """DTO ответа при регистрации или входе."""

    success: bool
    message: str
    user: UserProfileResponse | None = None


class BalanceResponse(BaseModel):
    """DTO ответа после операции с балансом."""

    success: bool
    message: str
    balance: float


class CartLineResponse(BaseModel):
    """DTO одной строки в корзине пользователя."""

    item: ItemResponse
    quantity: int
    line_total: float


class CartResponse(BaseModel):
    """DTO полного состояния корзины со скидкой и итоговой суммой."""

    items: list[CartLineResponse]
    total_count: int
    subtotal: float
    promo_code: str | None = None
    discount_percent: float = 0.0
    total: float

    @classmethod
    def from_summary(cls, summary: CartSummary) -> "CartResponse":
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

    item_id: int | None = None
    item_name: str
    unit_price: float
    quantity: int
    subtotal: float

    @classmethod
    def from_domain(cls, item: PurchaseItem) -> "OrderItemResponse":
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

    id: int
    username: str
    track_number: str
    status: str
    subtotal: float
    discount_percent: float
    total: float
    promo_code: str | None = None
    created_at: datetime
    items: list[OrderItemResponse]

    @classmethod
    def from_domain(cls, order: Order) -> "OrderResponse":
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
    """DTO результата оплаты корзины."""

    success: bool
    message: str
    total: float
    remaining_balance: float
    order: OrderResponse | None = None

    @classmethod
    def from_domain(cls, result: PaymentResult) -> "PaymentResponse":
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

    id: int | None = None
    code: str
    discount_percent: float
    is_active: bool

    @classmethod
    def from_domain(cls, promo: PromoCode) -> "PromoCodeResponse":
        """Преобразует доменный PromoCode в DTO ответа."""
        return cls(
            id=promo.id,
            code=promo.code,
            discount_percent=promo.discount_percent,
            is_active=promo.is_active,
        )


class NotificationLogsResponse(BaseModel):
    """DTO списка записей журнала уведомлений администратора."""

    logs: list[str]
