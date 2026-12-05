"""REST API эндпоинты управления корзиной и промокодами покупателя."""

from fastapi import APIRouter, HTTPException, status

from api.dependencies import CurrentUserDep, ShopFacadeDep
from dtos.requests import (
    ApplyPromoRequest,
    CartItemAddRequest,
    CartItemUpdateRequest,
)
from dtos.responses import CartResponse

router = APIRouter(prefix="/cart", tags=["Cart"])


def _require_cart_response(
    facade: ShopFacadeDep,
    username: str,
) -> CartResponse:
    """Загружает сводку корзины пользователя и преобразует её в DTO."""
    summary = facade.get_cart_summary(username)
    if summary is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Корзина пользователя не найдена.",
        )
    return CartResponse.from_summary(summary)


@router.get(
    "",
    response_model=CartResponse,
    summary="Получить текущую корзину",
)
def get_cart(
    current_user: CurrentUserDep,
    facade: ShopFacadeDep,
) -> CartResponse:
    """Возвращает состав корзины и итоговую сумму с учётом скидки."""
    return _require_cart_response(facade, current_user.username)


@router.post(
    "/items",
    response_model=CartResponse,
    summary="Добавить товар в корзину",
)
def add_cart_item(
    payload: CartItemAddRequest,
    current_user: CurrentUserDep,
    facade: ShopFacadeDep,
) -> CartResponse:
    """Добавляет товар в корзину и возвращает обновлённое состояние."""
    success, message = facade.add_to_cart(
        username=current_user.username,
        item_id=payload.item_id,
        quantity=payload.quantity,
    )
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=message,
        )
    return _require_cart_response(facade, current_user.username)


@router.patch(
    "/items/{item_id}",
    response_model=CartResponse,
    summary="Изменить количество товара в корзине",
)
def update_cart_item(
    item_id: int,
    payload: CartItemUpdateRequest,
    current_user: CurrentUserDep,
    facade: ShopFacadeDep,
) -> CartResponse:
    """Обновляет количество товара (0 удаляет позицию из корзины)."""
    success, message = facade.update_cart_item(
        username=current_user.username,
        item_id=item_id,
        quantity=payload.quantity,
    )
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=message,
        )
    return _require_cart_response(facade, current_user.username)


@router.delete(
    "/items/{item_id}",
    response_model=CartResponse,
    summary="Удалить товар из корзины",
)
def remove_cart_item(
    item_id: int,
    current_user: CurrentUserDep,
    facade: ShopFacadeDep,
) -> CartResponse:
    """Удаляет позицию из корзины пользователя."""
    success, message = facade.remove_from_cart(
        username=current_user.username,
        item_id=item_id,
    )
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=message,
        )
    return _require_cart_response(facade, current_user.username)


@router.post(
    "/promo",
    response_model=CartResponse,
    summary="Применить скидочный промокод к корзине",
)
def apply_promo_code(
    payload: ApplyPromoRequest,
    current_user: CurrentUserDep,
    facade: ShopFacadeDep,
) -> CartResponse:
    """Активирует действующий промокод для текущей корзины."""
    success, message = facade.apply_promo(
        username=current_user.username,
        code=payload.code,
    )
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=message,
        )
    return _require_cart_response(facade, current_user.username)


@router.delete(
    "/promo",
    response_model=CartResponse,
    summary="Сбросить применённый промокод",
)
def clear_promo_code(
    current_user: CurrentUserDep,
    facade: ShopFacadeDep,
) -> CartResponse:
    """Удаляет привязку промокода от корзины."""
    facade.clear_promo(current_user.username)
    return _require_cart_response(facade, current_user.username)
