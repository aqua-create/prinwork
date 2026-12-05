"""REST API эндпоинты каталога товаров Dota Shop."""

from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query, status

from api.dependencies import ShopFacadeDep
from dtos.responses import ItemResponse

router = APIRouter(prefix="/catalog", tags=["Catalog"])


@router.get(
    "/items",
    response_model=list[ItemResponse],
    summary="Список товаров с фильтрацией и сортировкой",
)
def list_catalog_items(
    facade: ShopFacadeDep,
    hero: Annotated[
        str | None,
        Query(description="Фильтр по имени героя"),
    ] = None,
    rarity: Annotated[
        str | None,
        Query(description="Фильтр по редкости (Arcana, Immortal и др.)"),
    ] = None,
    min_price: Annotated[
        float | None,
        Query(ge=0.0, description="Минимальная цена предмета"),
    ] = None,
    max_price: Annotated[
        float | None,
        Query(ge=0.0, description="Максимальная цена предмета"),
    ] = None,
    q: Annotated[
        str | None,
        Query(description="Поиск по подстроке в названии предмета"),
    ] = None,
    sort: Annotated[
        Literal["price_asc", "price_desc"] | None,
        Query(description="Сортировка по цене: price_asc или price_desc"),
    ] = None,
) -> list[ItemResponse]:
    """Возвращает каталог предметов после применения фабрики фильтров."""
    items = facade.list_items(
        hero=hero,
        rarity=rarity,
        min_price=min_price,
        max_price=max_price,
        query=q,
        sort=sort,
    )
    return [ItemResponse.from_domain(item) for item in items]


@router.get(
    "/items/{item_id}",
    response_model=ItemResponse,
    summary="Подробная информация о товаре",
)
def get_catalog_item(
    item_id: int,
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
