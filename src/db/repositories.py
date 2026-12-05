"""SQLAlchemy-репозитории для работы с базой данных Dota Shop."""

from decimal import Decimal
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload, sessionmaker

from auth import UserRepository
from catalog import CatalogRepository, ItemFilter
from db.mappers import (
    ItemMapper,
    NotificationLogMapper,
    OrderMapper,
    PromoCodeMapper,
    UserMapper,
)
from db.orm_models import (
    CartItemORM,
    ItemORM,
    NotificationLogORM,
    OrderORM,
    PromoCodeORM,
    UserORM,
)
from models import (
    Item,
    Order,
    OrderStatus,
    PromoCode,
    PurchaseItem,
    User,
)
from notifications import Notifier
from orders import OrderRepository
from promo import PromoRepository


class SqlAlchemyCatalogRepository(CatalogRepository):
    """Репозиторий каталога товаров на базе PostgreSQL и SQLAlchemy."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        """Инициализирует репозиторий фабрикой сессий БД."""
        self._session_factory = session_factory

    def get_all(self) -> list[Item]:
        """Возвращает все товары каталога из базы данных."""
        with self._session_factory() as session:
            stmt = select(ItemORM).order_by(ItemORM.id)
            rows = session.scalars(stmt).all()
            return [ItemMapper.to_domain(row) for row in rows]

    def find_by_id(self, item_id: int) -> Item | None:
        """Находит товар по первичному ключу или возвращает None."""
        with self._session_factory() as session:
            orm_item = session.get(ItemORM, item_id)
            if orm_item is None:
                return None
            return ItemMapper.to_domain(orm_item)

    def filter(self, item_filter: ItemFilter) -> list[Item]:
        """Отбирает товары с помощью переданного объекта фильтра."""
        return [item for item in self.get_all() if item_filter.matches(item)]

    def sort_by_price(self, descending: bool = False) -> list[Item]:
        """Возвращает товары, отсортированные по цене на стороне БД."""
        order_clause = ItemORM.price.desc() if descending else ItemORM.price.asc()
        with self._session_factory() as session:
            stmt = select(ItemORM).order_by(order_clause, ItemORM.id)
            rows = session.scalars(stmt).all()
            return [ItemMapper.to_domain(row) for row in rows]


class SqlAlchemyUserRepository(UserRepository):
    """Репозиторий пользователей, корзин и инвентаря на базе SQLAlchemy."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        """Инициализирует репозиторий фабрикой сессий БД."""
        self._session_factory = session_factory

    def get_by_username(self, username: str) -> User | None:
        """Ищет пользователя по логину без учёта регистра."""
        clean_name = username.strip().lower()
        with self._session_factory() as session:
            stmt = (
                select(UserORM)
                .options(
                    selectinload(UserORM.cart_items),
                    selectinload(UserORM.cart_promo_code),
                    selectinload(UserORM.inventory),
                )
                .where(func.lower(UserORM.username) == clean_name)
            )
            orm_user = session.scalar(stmt)
            if orm_user is None:
                return None
            return UserMapper.to_domain(orm_user)

    def add(self, user: User) -> None:
        """Сохраняет нового пользователя в таблице users."""
        with self._session_factory() as session:
            orm_user = UserMapper.to_orm(user)
            session.add(orm_user)
            session.commit()
            user.id = orm_user.id

    def exists(self, username: str) -> bool:
        """Проверяет наличие логина в таблице users."""
        clean_name = username.strip().lower()
        with self._session_factory() as session:
            stmt = select(UserORM.id).where(func.lower(UserORM.username) == clean_name)
            return session.scalar(stmt) is not None

    def save(self, user: User) -> None:
        """Синхронизирует баланс, корзину, промокод и инвентарь в БД."""
        clean_name = user.username.strip().lower()
        with self._session_factory() as session:
            stmt = (
                select(UserORM)
                .options(
                    selectinload(UserORM.cart_items),
                    selectinload(UserORM.inventory),
                )
                .where(func.lower(UserORM.username) == clean_name)
            )
            orm_user = session.scalar(stmt)
            if orm_user is None:
                return

            orm_user.balance = Decimal(f"{user.balance:.2f}")

            if user.cart.promo_code is None:
                orm_user.cart_promo_code_id = None
            else:
                promo_stmt = select(PromoCodeORM.id).where(
                    func.upper(PromoCodeORM.code)
                    == user.cart.promo_code.strip().upper()
                )
                orm_user.cart_promo_code_id = session.scalar(promo_stmt)

            existing_cart = {
                cart_item.item_id: cart_item for cart_item in orm_user.cart_items
            }
            for item_id, cart_item in list(existing_cart.items()):
                if item_id not in user.cart.items:
                    orm_user.cart_items.remove(cart_item)

            for item_id, quantity in user.cart.items.items():
                if item_id in existing_cart:
                    existing_cart[item_id].quantity = quantity
                else:
                    orm_user.cart_items.append(
                        CartItemORM(item_id=item_id, quantity=quantity)
                    )

            existing_inventory_ids = {item.id for item in orm_user.inventory}
            for domain_item in user.inventory:
                if domain_item.id not in existing_inventory_ids:
                    orm_item = session.get(ItemORM, domain_item.id)
                    if orm_item is not None:
                        orm_user.inventory.append(orm_item)
                        existing_inventory_ids.add(domain_item.id)

            session.commit()


class SqlAlchemyPromoRepository(PromoRepository):
    """Репозиторий скидочных промокодов на базе PostgreSQL и SQLAlchemy."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        """Инициализирует репозиторий фабрикой сессий БД."""
        self._session_factory = session_factory

    def get_by_code(self, code: str) -> PromoCode | None:
        """Ищет промокод по тексту без учёта регистра."""
        clean_code = code.strip().upper()
        with self._session_factory() as session:
            stmt = select(PromoCodeORM).where(
                func.upper(PromoCodeORM.code) == clean_code
            )
            orm_promo = session.scalar(stmt)
            if orm_promo is None:
                return None
            return PromoCodeMapper.to_domain(orm_promo)

    def get_all(self) -> list[PromoCode]:
        """Возвращает список всех промокодов из базы данных."""
        with self._session_factory() as session:
            stmt = select(PromoCodeORM).order_by(PromoCodeORM.id)
            rows = session.scalars(stmt).all()
            return [PromoCodeMapper.to_domain(row) for row in rows]

    def add(self, promo: PromoCode) -> None:
        """Добавляет новый промокод в таблицу promo_codes."""
        with self._session_factory() as session:
            orm_promo = PromoCodeMapper.to_orm(promo)
            session.add(orm_promo)
            session.commit()
            promo.id = orm_promo.id

    def deactivate(self, code: str) -> bool:
        """Отключает активный промокод по его коду."""
        clean_code = code.strip().upper()
        with self._session_factory() as session:
            stmt = select(PromoCodeORM).where(
                func.upper(PromoCodeORM.code) == clean_code
            )
            orm_promo = session.scalar(stmt)
            if orm_promo is None or not orm_promo.is_active:
                return False
            orm_promo.is_active = False
            session.commit()
            return True


class SqlAlchemyOrderRepository(OrderRepository):
    """Репозиторий заказов и их позиций на базе PostgreSQL и SQLAlchemy."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        """Инициализирует репозиторий фабрикой сессий БД."""
        self._session_factory = session_factory

    def create(
        self,
        username: str,
        items: list[PurchaseItem],
        subtotal: float,
        discount_percent: float,
        total: float,
        promo_code: str | None = None,
    ) -> Order:
        """Создаёт новый заказ с позициями и трек-номером в БД."""
        clean_name = username.strip().lower()
        with self._session_factory() as session:
            user_orm = session.scalar(
                select(UserORM).where(func.lower(UserORM.username) == clean_name)
            )
            if user_orm is None:
                msg = f"Пользователь {username} не найден в БД."
                raise ValueError(msg)

            promo_id: int | None = None
            if promo_code is not None:
                promo_id = session.scalar(
                    select(PromoCodeORM.id).where(
                        func.upper(PromoCodeORM.code) == promo_code.strip().upper()
                    )
                )

            draft_order = Order(
                id=0,
                username=user_orm.username,
                items=items,
                subtotal=subtotal,
                discount_percent=discount_percent,
                total=total,
                promo_code=promo_code,
                status=OrderStatus.PAID,
                track_number=f"TMP-{uuid4().hex[:12]}",
            )
            orm_order = OrderMapper.to_orm(
                draft_order,
                user_id=user_orm.id,
                promo_code_id=promo_id,
            )
            session.add(orm_order)
            session.flush()
            orm_order.track_number = f"DOTA-{orm_order.id:04d}"
            session.commit()

            created_stmt = (
                select(OrderORM)
                .options(
                    selectinload(OrderORM.user),
                    selectinload(OrderORM.promo_code),
                    selectinload(OrderORM.items),
                )
                .where(OrderORM.id == orm_order.id)
            )
            saved_order = session.scalar(created_stmt)
            if saved_order is None:
                msg = "Не удалось загрузить сохранённый заказ."
                raise RuntimeError(msg)
            return OrderMapper.to_domain(saved_order)

    def get_by_username(self, username: str) -> list[Order]:
        """Возвращает заказы конкретного покупателя."""
        clean_name = username.strip().lower()
        with self._session_factory() as session:
            stmt = (
                select(OrderORM)
                .join(OrderORM.user)
                .options(
                    selectinload(OrderORM.user),
                    selectinload(OrderORM.promo_code),
                    selectinload(OrderORM.items),
                )
                .where(func.lower(UserORM.username) == clean_name)
                .order_by(OrderORM.id.desc())
            )
            rows = session.scalars(stmt).all()
            return [OrderMapper.to_domain(row) for row in rows]

    def get_all(self) -> list[Order]:
        """Возвращает все заказы всех покупателей."""
        with self._session_factory() as session:
            stmt = (
                select(OrderORM)
                .options(
                    selectinload(OrderORM.user),
                    selectinload(OrderORM.promo_code),
                    selectinload(OrderORM.items),
                )
                .order_by(OrderORM.id.desc())
            )
            rows = session.scalars(stmt).all()
            return [OrderMapper.to_domain(row) for row in rows]

    def update_status(
        self,
        order_id: int,
        status: OrderStatus,
    ) -> Order | None:
        """Обновляет статус заказа по ID и возвращает обновлённый заказ."""
        with self._session_factory() as session:
            stmt = (
                select(OrderORM)
                .options(
                    selectinload(OrderORM.user),
                    selectinload(OrderORM.promo_code),
                    selectinload(OrderORM.items),
                )
                .where(OrderORM.id == order_id)
            )
            orm_order = session.scalar(stmt)
            if orm_order is None:
                return None
            orm_order.status = status.value
            session.commit()
            return OrderMapper.to_domain(orm_order)


class SqlAlchemyNotificationRepository(Notifier):
    """Репозиторий журнала уведомлений администратора в PostgreSQL."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        """Инициализирует репозиторий фабрикой сессий БД."""
        self._session_factory = session_factory

    def notify(
        self,
        message: str,
        event_type: str = "system",
        user_id: int | None = None,
    ) -> None:
        """Сохраняет новое событие в таблице notification_logs."""
        with self._session_factory() as session:
            log = NotificationLogORM(
                user_id=user_id,
                event_type=event_type,
                message=message,
            )
            session.add(log)
            session.commit()

    def get_logs(self) -> list[str]:
        """Возвращает отформатированный список всех записей журнала."""
        with self._session_factory() as session:
            stmt = select(NotificationLogORM).order_by(NotificationLogORM.id)
            rows = session.scalars(stmt).all()
            return [NotificationLogMapper.to_log_string(row) for row in rows]
