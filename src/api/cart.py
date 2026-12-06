"""REST API эндпоинты управления корзиной и промокодами покупателя."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, status

from api.dependencies import CurrentUserDep, ShopFacadeDep
from api.errors import error_doc, success_doc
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
    description=(
        "Возвращает все товарные позиции корзины, активный промокод, "
        "сумму до скидки и итоговую сумму к оплате."
    ),
    responses={
        status.HTTP_200_OK: success_doc(
            CartResponse,
            "Актуальное состояние корзины покупателя.",
        ),
        status.HTTP_401_UNAUTHORIZED: error_doc(
            "Пользователь не авторизован.",
            "Требуется авторизация (передайте заголовок X-Username).",
        ),
        status.HTTP_404_NOT_FOUND: error_doc(
            "Корзина пользователя не найдена.",
            "Корзина пользователя не найдена.",
        ),
    },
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
    description=(
        "Добавляет указанное количество единиц существующего товара "
        "в корзину текущего пользователя и возвращает обновлённую сводку."
    ),
    responses={
        status.HTTP_200_OK: success_doc(
            CartResponse,
            "Товар добавлен, возвращена обновлённая корзина.",
        ),
        status.HTTP_400_BAD_REQUEST: error_doc(
            "Не удалось добавить товар в корзину.",
            "Некорректное количество товара.",
        ),
        status.HTTP_401_UNAUTHORIZED: error_doc(
            "Пользователь не авторизован.",
            "Требуется авторизация (передайте заголовок X-Username).",
        ),
        status.HTTP_404_NOT_FOUND: error_doc(
            "Товар с указанным ID не найден в каталоге.",
            "Товар не найден.",
        ),
        status.HTTP_422_UNPROCESSABLE_CONTENT: error_doc(
            "Некорректный ID товара или количество вне диапазона 1..99.",
            "Ошибка валидации данных: quantity: Input should be greater than or equal to 1",
        ),
    },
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
        error_status = (
            status.HTTP_404_NOT_FOUND
            if "не найден" in message.lower()
            else status.HTTP_400_BAD_REQUEST
        )
        raise HTTPException(
            status_code=error_status,
            detail=message,
        )
    return _require_cart_response(facade, current_user.username)


@router.patch(
    "/items/{item_id}",
    response_model=CartResponse,
    summary="Изменить количество товара в корзине",
    description=(
        "Устанавливает новое количество товара в корзине. При передаче "
        "значения 0 позиция автоматически удаляется из корзины."
    ),
    responses={
        status.HTTP_200_OK: success_doc(
            CartResponse,
            "Количество товара обновлено.",
        ),
        status.HTTP_401_UNAUTHORIZED: error_doc(
            "Пользователь не авторизован.",
            "Требуется авторизация (передайте заголовок X-Username).",
        ),
        status.HTTP_404_NOT_FOUND: error_doc(
            "Товар отсутствует в корзине пользователя.",
            "Товара нет в корзине.",
        ),
        status.HTTP_422_UNPROCESSABLE_CONTENT: error_doc(
            "Некорректный ID товара или отрицательное количество.",
            "Ошибка валидации данных: quantity: Input should be greater than or equal to 0",
        ),
    },
)
def update_cart_item(
    item_id: Annotated[
        int,
        Path(
            ge=1,
            description="Идентификатор товара в корзине",
            examples=[1],
        ),
    ],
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
    description="Полностью удаляет выбранный товар из корзины пользователя.",
    responses={
        status.HTTP_200_OK: success_doc(
            CartResponse,
            "Товар удалён из корзины.",
        ),
        status.HTTP_401_UNAUTHORIZED: error_doc(
            "Пользователь не авторизован.",
            "Требуется авторизация (передайте заголовок X-Username).",
        ),
        status.HTTP_404_NOT_FOUND: error_doc(
            "Товар отсутствует в корзине пользователя.",
            "Товара нет в корзине.",
        ),
        status.HTTP_422_UNPROCESSABLE_CONTENT: error_doc(
            "Некорректный идентификатор товара.",
            "Ошибка валидации данных: item_id: Input should be greater than or equal to 1",
        ),
    },
)
def remove_cart_item(
    item_id: Annotated[
        int,
        Path(
            ge=1,
            description="Идентификатор удаляемого товара",
            examples=[1],
        ),
    ],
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
    description=(
        "Проверяет активность промокода и привязывает его к корзине "
        "покупателя с пересчётом итоговой суммы."
    ),
    responses={
        status.HTTP_200_OK: success_doc(
            CartResponse,
            "Промокод успешно применён к корзине.",
        ),
        status.HTTP_400_BAD_REQUEST: error_doc(
            "Промокод не существует или отключён.",
            "Промокод не найден или отключён.",
        ),
        status.HTTP_401_UNAUTHORIZED: error_doc(
            "Пользователь не авторизован.",
            "Требуется авторизация (передайте заголовок X-Username).",
        ),
        status.HTTP_422_UNPROCESSABLE_CONTENT: error_doc(
            "Пустой или некорректный формат промокода.",
            "Ошибка валидации данных: code: Промокод не может быть пустым.",
        ),
    },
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
    description=(
        "Отвязывает применённый промокод от корзины и пересчитывает сумму без скидки."
    ),
    responses={
        status.HTTP_200_OK: success_doc(
            CartResponse,
            "Промокод снят с корзины.",
        ),
        status.HTTP_401_UNAUTHORIZED: error_doc(
            "Пользователь не авторизован.",
            "Требуется авторизация (передайте заголовок X-Username).",
        ),
        status.HTTP_404_NOT_FOUND: error_doc(
            "Корзина пользователя не найдена.",
            "Корзина пользователя не найдена.",
        ),
    },
)
def clear_promo_code(
    current_user: CurrentUserDep,
    facade: ShopFacadeDep,
) -> CartResponse:
    """Удаляет привязку промокода от корзины."""
    facade.clear_promo(current_user.username)
    return _require_cart_response(facade, current_user.username)
