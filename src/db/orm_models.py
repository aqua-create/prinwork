"""ORM-модели базы данных Dota Shop на базе SQLAlchemy 2.0."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Table,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.database import Base

user_inventory = Table(
    "user_inventory",
    Base.metadata,
    Column(
        "user_id",
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "item_id",
        ForeignKey("items.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class UserORM(Base):
    """Таблица зарегистрированных пользователей магазина."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "balance >= 0",
            name="ck_users_balance_non_negative",
        ),
        CheckConstraint(
            "role IN ('buyer', 'admin')",
            name="ck_users_role_valid",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
    )
    password: Mapped[str] = mapped_column(String(128), nullable=False)
    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="buyer",
    )
    balance: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        default=Decimal("1000.00"),
    )
    cart_promo_code_id: Mapped[int | None] = mapped_column(
        ForeignKey("promo_codes.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    cart_promo_code: Mapped["PromoCodeORM | None"] = relationship(
        back_populates="cart_users",
    )
    cart_items: Mapped[list["CartItemORM"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    orders: Mapped[list["OrderORM"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    inventory: Mapped[list["ItemORM"]] = relationship(
        secondary=user_inventory,
        back_populates="owners",
    )
    notifications: Mapped[list["NotificationLogORM"]] = relationship(
        back_populates="user",
        passive_deletes=True,
    )


class ItemORM(Base):
    """Таблица товаров каталога Dota 2."""

    __tablename__ = "items"
    __table_args__ = (CheckConstraint("price > 0", name="ck_items_price_positive"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    hero: Mapped[str] = mapped_column(String(80), nullable=False)
    rarity: Mapped[str] = mapped_column(String(40), nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    image_url: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        default="",
    )

    cart_items: Mapped[list["CartItemORM"]] = relationship(
        back_populates="item",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    order_items: Mapped[list["OrderItemORM"]] = relationship(
        back_populates="item",
        passive_deletes=True,
    )
    owners: Mapped[list["UserORM"]] = relationship(
        secondary=user_inventory,
        back_populates="inventory",
    )


class PromoCodeORM(Base):
    """Таблица скидочных промокодов."""

    __tablename__ = "promo_codes"
    __table_args__ = (
        CheckConstraint(
            "discount_percent > 0 AND discount_percent <= 90",
            name="ck_promo_discount_range",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    discount_percent: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )

    cart_users: Mapped[list["UserORM"]] = relationship(
        back_populates="cart_promo_code",
        passive_deletes=True,
    )
    orders: Mapped[list["OrderORM"]] = relationship(
        back_populates="promo_code",
        passive_deletes=True,
    )


class CartItemORM(Base):
    """Таблица позиций в корзине пользователя."""

    __tablename__ = "cart_items"
    __table_args__ = (
        UniqueConstraint("user_id", "item_id", name="uq_cart_user_item"),
        CheckConstraint("quantity > 0", name="ck_cart_items_quantity_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    item_id: Mapped[int] = mapped_column(
        ForeignKey("items.id", ondelete="CASCADE"),
        nullable=False,
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    user: Mapped["UserORM"] = relationship(back_populates="cart_items")
    item: Mapped["ItemORM"] = relationship(back_populates="cart_items")


class OrderORM(Base):
    """Таблица оформленных и оплаченных заказов."""

    __tablename__ = "orders"
    __table_args__ = (
        CheckConstraint(
            "subtotal >= 0",
            name="ck_orders_subtotal_non_negative",
        ),
        CheckConstraint("total >= 0", name="ck_orders_total_non_negative"),
        CheckConstraint(
            "status IN ('Оплачен', 'Собран', 'Передан в инвентарь')",
            name="ck_orders_status_valid",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    promo_code_id: Mapped[int | None] = mapped_column(
        ForeignKey("promo_codes.id", ondelete="SET NULL"),
        nullable=True,
    )
    track_number: Mapped[str] = mapped_column(
        String(32),
        unique=True,
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="Оплачен",
    )
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    discount_percent: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        nullable=False,
        default=Decimal("0.00"),
    )
    total: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    user: Mapped["UserORM"] = relationship(back_populates="orders")
    promo_code: Mapped["PromoCodeORM | None"] = relationship(
        back_populates="orders",
    )
    items: Mapped[list["OrderItemORM"]] = relationship(
        back_populates="order",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class OrderItemORM(Base):
    """Таблица отдельных позиций внутри заказа."""

    __tablename__ = "order_items"
    __table_args__ = (
        CheckConstraint(
            "unit_price >= 0",
            name="ck_order_items_price_non_negative",
        ),
        CheckConstraint(
            "quantity > 0",
            name="ck_order_items_quantity_positive",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
    )
    item_id: Mapped[int | None] = mapped_column(
        ForeignKey("items.id", ondelete="SET NULL"),
        nullable=True,
    )
    item_name: Mapped[str] = mapped_column(String(120), nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)

    order: Mapped["OrderORM"] = relationship(back_populates="items")
    item: Mapped["ItemORM | None"] = relationship(back_populates="order_items")


class NotificationLogORM(Base):
    """Таблица журнала системных уведомлений."""

    __tablename__ = "notification_logs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    event_type: Mapped[str] = mapped_column(String(50), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    user: Mapped["UserORM | None"] = relationship(
        back_populates="notifications",
    )
