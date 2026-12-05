"""Точка входа в консольное приложение Dota Shop."""

from auth import AuthService, InMemoryUserRepository
from cart import CartService
from catalog import InMemoryCatalog
from cli import ShopCLI
from models import PromoCode, User, UserRole
from notifications import TelegramLogNotifier
from orders import InMemoryOrderRepository
from payment import BalancePaymentProcessor
from promo import InMemoryPromoRepository, PromoService


def main() -> None:
    """Инициализирует зависимости и запускает CLI магазина."""
    catalog = InMemoryCatalog()
    notifier = TelegramLogNotifier()
    order_repository = InMemoryOrderRepository()
    promo_repository = InMemoryPromoRepository(
        initial_promos=[PromoCode(code="DOTA10", discount_percent=10.0)]
    )
    user_repository = InMemoryUserRepository(
        initial_users=[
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
    )

    auth_service = AuthService(user_repository, notifier)
    cart_service = CartService(catalog)
    promo_service = PromoService(promo_repository)
    payment_processor = BalancePaymentProcessor(
        cart_service=cart_service,
        order_repository=order_repository,
        promo_service=promo_service,
        notifier=notifier,
    )

    cli = ShopCLI(
        catalog=catalog,
        auth_service=auth_service,
        cart_service=cart_service,
        payment_processor=payment_processor,
        promo_service=promo_service,
        order_repository=order_repository,
        notifier=notifier,
    )
    cli.run()


if __name__ == "__main__":
    main()
