"""REST API эндпоинты панели администратора Dota Shop."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, status

from api.dependencies import ShopFacadeDep, require_admin
from api.errors import error_doc, success_doc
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

_ADMIN_AUTH_ERRORS = {
    status.HTTP_401_UNAUTHORIZED: error_doc(
        "Пользователь не авторизован.",
        "Требуется авторизация (передайте заголовок X-Username).",
    ),
    status.HTTP_403_FORBIDDEN: error_doc(
        "Текущий пользователь не обладает правами администратора.",
        "Доступ разрешён только администраторам.",
    ),
}


@router.get(
    "/promos",
    response_model=list[PromoCodeResponse],
    summary="Список всех промокодов",
    description=(
        "Возвращает полный перечень активных и отключённых промокодов "
        "магазина. Доступно только администраторам."
    ),
    responses={
        status.HTTP_200_OK: success_doc(
            list[PromoCodeResponse],
            "Список всех промокодов магазина.",
        ),
        **_ADMIN_AUTH_ERRORS,
    },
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
    description=(
        "Создаёт новый активный скидочный промокод со скидкой от 0.01% "
        "до 90% и фиксирует событие в журнале уведомлений."
    ),
    responses={
        status.HTTP_201_CREATED: success_doc(
            MessageResponse,
            "Промокод успешно создан.",
        ),
        status.HTTP_400_BAD_REQUEST: error_doc(
            "Некорректные параметры создаваемого промокода.",
            "Некорректный процент скидки.",
        ),
        **_ADMIN_AUTH_ERRORS,
        status.HTTP_409_CONFLICT: error_doc(
            "Промокод с таким кодом уже существует.",
            "Промокод WINTER20 уже существует.",
        ),
        status.HTTP_422_UNPROCESSABLE_CONTENT: error_doc(
            "Ошибка валидации кода или процента скидки.",
            "Ошибка валидации данных: discount_percent: Input should be less than or equal to 90",
        ),
    },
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
        lower_msg = message.lower()
        error_status = (
            status.HTTP_409_CONFLICT
            if "уже" in lower_msg or "существует" in lower_msg
            else status.HTTP_400_BAD_REQUEST
        )
        raise HTTPException(
            status_code=error_status,
            detail=message,
        )
    return MessageResponse(success=True, message=message)


@router.delete(
    "/promos/{code}",
    response_model=MessageResponse,
    summary="Отключить промокод",
    description=(
        "Деактивирует существующий активный промокод по его коду без "
        "удаления истории прошлых заказов."
    ),
    responses={
        status.HTTP_200_OK: success_doc(
            MessageResponse,
            "Промокод успешно отключён.",
        ),
        **_ADMIN_AUTH_ERRORS,
        status.HTTP_404_NOT_FOUND: error_doc(
            "Активный промокод с таким кодом не найден.",
            "Активный промокод с таким кодом не найден.",
        ),
        status.HTTP_422_UNPROCESSABLE_CONTENT: error_doc(
            "Некорректный формат кода промокода.",
            "Ошибка валидации данных: code: String should have at least 1 character",
        ),
    },
)
def deactivate_promo_code(
    code: Annotated[
        str,
        Path(
            min_length=1,
            max_length=32,
            description="Код отключаемого промокода",
            examples=["DOTA10"],
        ),
    ],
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
    description=(
        "Возвращает список заказов всех покупателей магазина в обратном "
        "хронологическом порядке."
    ),
    responses={
        status.HTTP_200_OK: success_doc(
            list[OrderResponse],
            "Список всех заказов магазина.",
        ),
        **_ADMIN_AUTH_ERRORS,
    },
)
def list_all_orders(facade: ShopFacadeDep) -> list[OrderResponse]:
    """Возвращает заказы всех покупателей магазина."""
    orders = facade.get_all_orders()
    return [OrderResponse.from_domain(order) for order in orders]


@router.patch(
    "/orders/{order_id}/status",
    response_model=OrderResponse,
    summary="Изменить статус заказа",
    description=(
        "Переводит выбранный заказ в новый статус обработки (Оплачен, "
        "Собран, Передан в инвентарь) и записывает событие в лог."
    ),
    responses={
        status.HTTP_200_OK: success_doc(
            OrderResponse,
            "Обновлённая карточка заказа.",
        ),
        **_ADMIN_AUTH_ERRORS,
        status.HTTP_404_NOT_FOUND: error_doc(
            "Заказ с указанным идентификатором не найден.",
            "Заказ #999 не найден.",
        ),
        status.HTTP_422_UNPROCESSABLE_CONTENT: error_doc(
            "Некорректный ID заказа или недопустимое значение статуса.",
            "Ошибка валидации данных: order_id: Input should be greater than or equal to 1",
        ),
    },
)
def update_order_status(
    order_id: Annotated[
        int,
        Path(
            ge=1,
            description="Идентификатор изменяемого заказа",
            examples=[1],
        ),
    ],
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
    description=(
        "Возвращает ленту системных уведомлений о заказах, смене статусов "
        "и операциях с промокодами."
    ),
    responses={
        status.HTTP_200_OK: success_doc(
            NotificationLogsResponse,
            "Список записей журнала уведомлений.",
        ),
        **_ADMIN_AUTH_ERRORS,
    },
)
def list_notification_logs(facade: ShopFacadeDep) -> NotificationLogsResponse:
    """Возвращает ленту событий магазина из таблицы notification_logs."""
    return NotificationLogsResponse(logs=facade.get_notification_logs())
