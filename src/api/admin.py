"""REST API эндпоинты панели администратора Dota Shop."""

from fastapi import APIRouter, Depends, HTTPException, status

from api.dependencies import ShopFacadeDep, require_admin
from dtos.requests import OrderStatusUpdateRequest, PromoCreateRequest
from dtos.responses import (
    MessageResponse,
    NotificationLogsResponse,
    OrderResponse,
    PromoCodeResponse,
)

router = APIRouter(
    prefix="/admin",
    tags=["Admin"],
    dependencies=[Depends(require_admin)],
)


@router.get(
    "/promos",
    response_model=list[PromoCodeResponse],
    summary="Список всех промокодов",
)
def list_all_promos(facade: ShopFacadeDep) -> list[PromoCodeResponse]:
    """Возвращает список всех созданных промокодов магазина."""
    promos = facade.list_promos()
    return [PromoCodeResponse.from_domain(promo) for promo in promos]


@router.post(
    "/promos",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Создать новый промокод",
)
def create_promo_code(
    payload: PromoCreateRequest,
    facade: ShopFacadeDep,
) -> MessageResponse:
    """Создаёт новый активный промокод с заданной скидкой."""
    success, message = facade.create_promo(
        code=payload.code,
        discount_percent=payload.discount_percent,
    )
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=message,
        )
    return MessageResponse(success=True, message=message)


@router.delete(
    "/promos/{code}",
    response_model=MessageResponse,
    summary="Отключить промокод",
)
def deactivate_promo_code(
    code: str,
    facade: ShopFacadeDep,
) -> MessageResponse:
    """Деактивирует существующий активный промокод."""
    if not facade.deactivate_promo(code):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Активный промокод с таким кодом не найден.",
        )
    return MessageResponse(
        success=True,
        message=f"Промокод {code.strip().upper()} отключён.",
    )


@router.get(
    "/orders",
    response_model=list[OrderResponse],
    summary="Все заказы покупателей",
)
def list_all_orders(facade: ShopFacadeDep) -> list[OrderResponse]:
    """Возвращает заказы всех покупателей магазина."""
    orders = facade.get_all_orders()
    return [OrderResponse.from_domain(order) for order in orders]


@router.patch(
    "/orders/{order_id}/status",
    response_model=OrderResponse,
    summary="Изменить статус заказа",
)
def update_order_status(
    order_id: int,
    payload: OrderStatusUpdateRequest,
    facade: ShopFacadeDep,
) -> OrderResponse:
    """Обновляет статус выбранного заказа и фиксирует событие в логе."""
    updated = facade.update_order_status(
        order_id=order_id,
        status=payload.status,
    )
    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Заказ #{order_id} не найден.",
        )
    return OrderResponse.from_domain(updated)


@router.get(
    "/logs",
    response_model=NotificationLogsResponse,
    summary="Журнал системных уведомлений (Telegram-лог)",
)
def list_notification_logs(facade: ShopFacadeDep) -> NotificationLogsResponse:
    """Возвращает ленту событий магазина из таблицы notification_logs."""
    return NotificationLogsResponse(logs=facade.get_notification_logs())
