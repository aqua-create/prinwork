"""Начальное наполнение базы данных тестовыми сущностями Dota Shop."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from catalog import DEFAULT_ITEMS
from db.database import SessionLocal
from db.mappers import ItemMapper, PromoCodeMapper, UserMapper
from db.orm_models import ItemORM, PromoCodeORM, UserORM
from models import PromoCode, User, UserRole


def seed_initial_data(session_factory: sessionmaker[Session]) -> None:
    """Заполняет пустые таблицы каталогом, пользователями и промокодом."""
    with session_factory() as session:
        items_count = session.scalar(select(func.count(ItemORM.id))) or 0
        if items_count == 0:
            for item in DEFAULT_ITEMS:
                session.add(ItemMapper.to_orm(item))

        users_count = session.scalar(select(func.count(UserORM.id))) or 0
        if users_count == 0:
            default_users = [
                User(
                    username="gamer",
                    password="1234",
                    role=UserRole.BUYER,
                    balance=2000.0,
                ),
                User(
                    username="admin",
                    password="admin",
                    role=UserRole.ADMIN,
                    balance=0.0,
                ),
            ]
            for user in default_users:
                session.add(UserMapper.to_orm(user))

        promos_count = session.scalar(select(func.count(PromoCodeORM.id))) or 0
        if promos_count == 0:
            session.add(
                PromoCodeMapper.to_orm(PromoCode(code="DOTA10", discount_percent=10.0))
            )

        session.commit()


if __name__ == "__main__":
    seed_initial_data(SessionLocal)
    print("Начальные данные успешно загружены в PostgreSQL.")
