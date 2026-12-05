"""REST API эндпоинты оформления оплаты и просмотра заказов покупателя."""

from fastapi import APIRouter, HTTPException, status

from api.dependencies import CurrentUserDep, ShopFacadeDep
from dtos.responses import OrderResponse, PaymentResponse

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post(
    "/checkout",
    response_model=PaymentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Оплатить корзину с баланса",
)
def checkout_order(
    current_user: CurrentUserDep,
    facade: ShopFacadeDep,
) -> PaymentResponse:
    """Проводит атомарную оплату корзины, создаёт заказ и пополняет инвентарь."""
    result = facade.checkout(current_user.username)
    if not result.success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result.message,
        )
    return PaymentResponse.from_domain(result)


@router.get(
    "/my",
    response_model=list[OrderResponse],
    summary="История заказов текущего покупателя",
)
def list_my_orders(
    current_user: CurrentUserDep,
    facade: ShopFacadeDep,
) -> list[OrderResponse]:
    """Возвращает список оплаченных заказов текущего пользователя."""
    orders = facade.get_user_orders(current_user.username)
    return [OrderResponse.from_domain(order) for order in orders]
