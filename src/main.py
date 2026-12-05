"""Точка входа в консольное приложение Dota Shop с PostgreSQL."""

from auth import AuthService
from cart import CartService
from cli import ShopCLI
from db.database import SessionLocal
from db.repositories import (
    SqlAlchemyCatalogRepository,
    SqlAlchemyNotificationRepository,
    SqlAlchemyOrderRepository,
    SqlAlchemyPromoRepository,
    SqlAlchemyUserRepository,
)
from db.seed import seed_initial_data
from payment import BalancePaymentProcessor
from promo import PromoService


def main() -> None:
    """Наполняет пустую БД, собирает зависимости и запускает CLI магазина."""
    seed_initial_data(SessionLocal)

    notifier = SqlAlchemyNotificationRepository(SessionLocal)
    catalog = SqlAlchemyCatalogRepository(SessionLocal)
    user_repository = SqlAlchemyUserRepository(SessionLocal)
    promo_repository = SqlAlchemyPromoRepository(SessionLocal)
    order_repository = SqlAlchemyOrderRepository(SessionLocal)

    auth_service = AuthService(user_repository, notifier)
    cart_service = CartService(catalog)
    promo_service = PromoService(promo_repository)
    payment_processor = BalancePaymentProcessor(
        cart_service=cart_service,
        promo_service=promo_service,
        order_repository=order_repository,
        user_repository=user_repository,
        notifier=notifier,
    )

    cli = ShopCLI(
        catalog=catalog,
        auth_service=auth_service,
        user_repository=user_repository,
        cart_service=cart_service,
        payment_processor=payment_processor,
        promo_service=promo_service,
        order_repository=order_repository,
        notifier=notifier,
    )
    cli.run()


if __name__ == "__main__":
    main()
