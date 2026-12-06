"""REST API эндпоинты оформления оплаты и просмотра заказов покупателя."""

from fastapi import APIRouter, HTTPException, status

from api.dependencies import CurrentUserDep, ShopFacadeDep
from api.errors import error_doc, success_doc
from dtos.responses import OrderResponse, PaymentResponse

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post(
    "/checkout",
    response_model=PaymentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Оплатить корзину с баланса",
    description=(
        "Атомарно списывает итоговую сумму заказа с виртуального баланса "
        "покупателя, создаёт заказ с трек-номером, переносит предметы в "
        "инвентарь, очищает корзину и записывает уведомление в журнал."
    ),
    responses={
        status.HTTP_201_CREATED: success_doc(
            PaymentResponse,
            "Заказ успешно оплачен и создан.",
        ),
        status.HTTP_400_BAD_REQUEST: error_doc(
            "Корзина пуста либо на балансе недостаточно средств.",
            "Корзина пуста. Добавьте товары перед оплатой.",
        ),
        status.HTTP_401_UNAUTHORIZED: error_doc(
            "Пользователь не авторизован.",
            "Требуется авторизация (передайте заголовок X-Username).",
        ),
    },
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
    description=(
        "Возвращает список всех оформленных и оплаченных заказов текущего "
        "авторизованного покупателя."
    ),
    responses={
        status.HTTP_200_OK: success_doc(
            list[OrderResponse],
            "Список заказов покупателя.",
        ),
        status.HTTP_401_UNAUTHORIZED: error_doc(
            "Пользователь не авторизован.",
            "Требуется авторизация (передайте заголовок X-Username).",
        ),
    },
)
def list_my_orders(
    current_user: CurrentUserDep,
    facade: ShopFacadeDep,
) -> list[OrderResponse]:
    """Возвращает список оплаченных заказов текущего пользователя."""
    orders = facade.get_user_orders(current_user.username)
    return [OrderResponse.from_domain(order) for order in orders]
