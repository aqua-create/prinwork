"""Зависимости FastAPI (Depends) для внедрения Unit of Work, фасада и ролей."""

from typing import Annotated

from fastapi import Cookie, Depends, Header, HTTPException, status

from db.database import SessionLocal
from db.uow import AbstractUnitOfWork, SqlAlchemyUnitOfWork
from facade import ShopFacade
from models import User, UserRole


def get_uow() -> AbstractUnitOfWork:
    """Создаёт экземпляр SQLAlchemy Unit of Work на время обработки запроса."""
    return SqlAlchemyUnitOfWork(SessionLocal)


def get_shop_facade(
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)],
) -> ShopFacade:
    """Создаёт фасад магазина поверх внедрённого Unit of Work."""
    return ShopFacade(uow)


ShopFacadeDep = Annotated[ShopFacade, Depends(get_shop_facade)]


def get_current_user(
    facade: ShopFacadeDep,
    x_username: Annotated[
        str | None,
        Header(
            alias="X-Username",
            description="Логин пользователя (например, gamer или admin)",
            examples=["gamer"],
        ),
    ] = None,
    dota_user: Annotated[
        str | None,
        Cookie(
            description="Cookie-сессия авторизованного пользователя",
            examples=["gamer"],
        ),
    ] = None,
) -> User:
    """Возвращает текущего пользователя по заголовку X-Username или cookie."""
    raw_username = x_username if x_username is not None else dota_user
    username = raw_username.strip() if raw_username else ""
    if not username:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Требуется авторизация (передайте заголовок X-Username).",
        )

    user = facade.get_user(username)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Пользователь не найден.",
        )
    return user


CurrentUserDep = Annotated[User, Depends(get_current_user)]


def require_admin(current_user: CurrentUserDep) -> User:
    """Проверяет, что текущий пользователь обладает ролью администратора."""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Доступ разрешён только администраторам.",
        )
    return current_user
