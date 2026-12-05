"""Реализация паттерна Unit of Work поверх SQLAlchemy Session."""

from abc import ABC, abstractmethod
from types import TracebackType
from typing import Self

from sqlalchemy.orm import Session, sessionmaker

from auth import UserRepository
from catalog import CatalogRepository
from db.repositories import (
    SqlAlchemyCatalogRepository,
    SqlAlchemyNotificationRepository,
    SqlAlchemyOrderRepository,
    SqlAlchemyPromoRepository,
    SqlAlchemyUserRepository,
)
from notifications import Notifier
from orders import OrderRepository
from promo import PromoRepository


class AbstractUnitOfWork(ABC):
    """Абстрактный интерфейс единицы работы для управления транзакциями."""

    catalog: CatalogRepository
    users: UserRepository
    promos: PromoRepository
    orders: OrderRepository
    notifications: Notifier

    @abstractmethod
    def __enter__(self) -> Self:
        """Открывает транзакцию и инициализирует репозитории."""

    @abstractmethod
    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """Завершает транзакцию с откатом при ошибке или отсутствии commit."""

    @abstractmethod
    def commit(self) -> None:
        """Фиксирует все изменения текущей единицы работы."""

    @abstractmethod
    def rollback(self) -> None:
        """Откатывает незафиксированные изменения."""


class SqlAlchemyUnitOfWork(AbstractUnitOfWork):
    """SQLAlchemy-реализация Unit of Work с единой сессией на операцию."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        """Инициализирует Unit of Work фабрикой сессий SQLAlchemy."""
        self._session_factory = session_factory
        self._session: Session | None = None
        self._committed = False

    def __enter__(self) -> Self:
        """Создаёт общую сессию БД и связывает с ней все репозитории."""
        self._session = self._session_factory()
        self._committed = False
        self.catalog = SqlAlchemyCatalogRepository(self._session)
        self.users = SqlAlchemyUserRepository(self._session)
        self.promos = SqlAlchemyPromoRepository(self._session)
        self.orders = SqlAlchemyOrderRepository(self._session)
        self.notifications = SqlAlchemyNotificationRepository(self._session)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """Откатывает незафиксированную транзакцию и закрывает сессию."""
        if exc_type is not None or not self._committed:
            self.rollback()
        if self._session is not None:
            self._session.close()
            self._session = None

    def commit(self) -> None:
        """Фиксирует изменения в PostgreSQL."""
        if self._session is not None:
            self._session.commit()
            self._committed = True

    def rollback(self) -> None:
        """Откатывает текущую транзакцию в PostgreSQL."""
        if self._session is not None:
            self._session.rollback()
