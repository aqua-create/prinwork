"""REST API эндпоинты каталога товаров Dota Shop."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, status

from api.dependencies import ShopFacadeDep
from api.errors import error_doc, success_doc
from dtos.requests import CatalogFilterParams
from dtos.responses import ItemResponse

router = APIRouter(prefix="/catalog", tags=["Catalog"])


@router.get(
    "/items",
    response_model=list[ItemResponse],
    summary="Список товаров с фильтрацией и сортировкой",
    description=(
        "Возвращает список внутриигровых предметов Dota 2 с возможностью "
        "комбинированной фильтрации по герою, редкости, диапазону цен, "
        "подстроке названия и сортировки по цене."
    ),
    responses={
        status.HTTP_200_OK: success_doc(
            list[ItemResponse],
            "Отфильтрованный список предметов каталога.",
        ),
        status.HTTP_422_UNPROCESSABLE_CONTENT: error_doc(
            "Некорректные параметры фильтрации (например, min_price > max_price).",
            (
                "Ошибка валидации данных: Минимальная цена (min_price) "
                "не может превышать максимальную цену (max_price)."
            ),
        ),
    },
)
def list_catalog_items(
    facade: ShopFacadeDep,
    filters: Annotated[CatalogFilterParams, Query()],
) -> list[ItemResponse]:
    """Возвращает каталог предметов после применения фабрики фильтров."""
    items = facade.list_items(
        hero=filters.hero,
        rarity=filters.rarity,
        min_price=filters.min_price,
        max_price=filters.max_price,
        query=filters.q,
        sort=filters.sort,
    )
    return [ItemResponse.from_domain(item) for item in items]


@router.get(
    "/items/{item_id}",
    response_model=ItemResponse,
    summary="Подробная информация о товаре",
    description=(
        "Возвращает карточку конкретного предмета каталога по его "
        "числовому идентификатору."
    ),
    responses={
        status.HTTP_200_OK: success_doc(
            ItemResponse,
            "Подробные сведения о найденном товаре.",
        ),
        status.HTTP_404_NOT_FOUND: error_doc(
            "Товар с указанным идентификатором не найден.",
            "Товар с ID 999 не найден.",
        ),
        status.HTTP_422_UNPROCESSABLE_CONTENT: error_doc(
            "Некорректный формат или неположительный идентификатор товара.",
            "Ошибка валидации данных: item_id: Input should be greater than or equal to 1",
        ),
    },
)
def get_catalog_item(
    item_id: Annotated[
        int,
        Path(
            ge=1,
            description="Уникальный идентификатор товара в каталоге",
            examples=[1],
        ),
    ],
    facade: ShopFacadeDep,
) -> ItemResponse:
    """Возвращает один товар по идентификатору или ошибку 404."""
    item = facade.get_item(item_id)
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Товар с ID {item_id} не найден.",
        )
    return ItemResponse.from_domain(item)
