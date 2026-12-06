"""Тесты спецификации OpenAPI, валидаторов DTO и глобальных обработчиков."""

from collections.abc import Iterator
from datetime import datetime
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

import main as main_module
from api.dependencies import get_uow
from dtos.requests import (
    ApplyPromoRequest,
    CatalogFilterParams,
    PromoCreateRequest,
    RegisterRequest,
)
from dtos.responses import CartResponse, OrderResponse


@pytest.fixture
def docs_client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    """Поднимает TestClient без обращения к PostgreSQL."""
    mock_seed = MagicMock()
    monkeypatch.setattr(main_module, "seed_initial_data", mock_seed)
    main_module.app.dependency_overrides.clear()

    with TestClient(
        main_module.app,
        raise_server_exceptions=False,
    ) as client:
        yield client

    main_module.app.dependency_overrides.clear()


def test_dto_field_and_model_validators() -> None:
    """Проверяет @field_validator и @model_validator в схемах запросов и ответов."""
    reg = RegisterRequest(
        username="  player_1  ",
        password="secret",
        initial_balance=100.556,
    )
    assert reg.username == "player_1"
    assert reg.initial_balance == 100.56

    with pytest.raises(ValidationError):
        RegisterRequest(username="bad user", password="secret")

    with pytest.raises(ValidationError):
        RegisterRequest(username="   ", password="secret")

    promo = PromoCreateRequest(code="  winter_20  ", discount_percent=15.556)
    assert promo.code == "WINTER_20"
    assert promo.discount_percent == 15.56

    with pytest.raises(ValidationError):
        PromoCreateRequest(code="BAD CODE!", discount_percent=10.0)

    applied = ApplyPromoRequest(code="  dota10 ")
    assert applied.code == "DOTA10"

    filters = CatalogFilterParams(
        hero="  Pudge ",
        min_price=500.0,
        max_price=2000.0,
    )
    assert filters.hero == "Pudge"

    with pytest.raises(ValidationError):
        CatalogFilterParams(min_price=2000.0, max_price=500.0)

    with pytest.raises(ValidationError):
        CartResponse(
            items=[],
            total_count=0,
            subtotal=500.0,
            discount_percent=0.0,
            total=600.0,
        )

    with pytest.raises(ValidationError):
        OrderResponse(
            id=1,
            username="gamer",
            track_number="DOTA-0001",
            status="Оплачен",
            subtotal=500.0,
            discount_percent=0.0,
            total=700.0,
            created_at=datetime(2026, 12, 6, 12, 0, 0),
            items=[],
        )


def test_docs_and_openapi_schema_completeness(docs_client: TestClient) -> None:
    """Проверяет доступность /docs, /openapi.json и полноту документации."""
    docs_response = docs_client.get("/docs")
    assert docs_response.status_code == 200
    assert "Swagger UI" in docs_response.text

    schema_response = docs_client.get("/openapi.json")
    assert schema_response.status_code == 200
    schema = schema_response.json()

    expected_tags = {
        "Auth & Profile",
        "Catalog",
        "Cart",
        "Orders",
        "Admin",
    }
    declared_tags = {tag["name"] for tag in schema.get("tags", [])}
    assert expected_tags.issubset(declared_tags)

    paths = schema["paths"]
    assert len(paths) >= 16

    used_tags: set[str] = set()
    for path, methods in paths.items():
        assert path.startswith("/api/")
        for method_spec in methods.values():
            assert method_spec.get("summary")
            assert method_spec.get("description")
            assert method_spec.get("tags")
            used_tags.update(method_spec["tags"])

            responses = method_spec.get("responses", {})
            assert any(code.startswith("2") for code in responses)

    assert used_tags == expected_tags

    components = schema["components"]["schemas"]
    assert "ErrorResponse" in components
    assert "RegisterRequest" in components
    assert "PromoCreateRequest" in components
    assert "ItemResponse" in components

    promo_props = components["PromoCreateRequest"]["properties"]
    assert promo_props["code"]["minLength"] == 1
    assert promo_props["code"]["maxLength"] == 32
    assert promo_props["code"]["examples"] == ["WINTER20"]
    assert promo_props["discount_percent"]["exclusiveMinimum"] == 0.0
    assert promo_props["discount_percent"]["maximum"] == 90.0
    assert promo_props["discount_percent"]["examples"] == [20.0]


def test_global_error_handlers_never_return_500(
    docs_client: TestClient,
) -> None:
    """Проверяет форматы 404/422/409/400 и отсутствие ошибок 500."""
    not_found = docs_client.get("/api/non-existent-route")
    assert not_found.status_code == 404
    assert isinstance(not_found.json().get("detail"), str)

    bad_range = docs_client.get(
        "/api/catalog/items",
        params={"min_price": 2000, "max_price": 500},
    )
    assert bad_range.status_code == 422
    assert "min_price" in bad_range.json()["detail"]

    bad_item_id = docs_client.get("/api/catalog/items/0")
    assert bad_item_id.status_code == 422
    assert isinstance(bad_item_id.json().get("detail"), str)

    def raise_integrity_error() -> None:
        raise IntegrityError("INSERT", {}, Exception("duplicate key"))

    main_module.app.dependency_overrides[get_uow] = raise_integrity_error
    conflict = docs_client.get("/api/catalog/items")
    assert conflict.status_code == 409
    assert isinstance(conflict.json().get("detail"), str)

    def raise_value_error() -> None:
        msg = "Некорректный параметр запроса."
        raise ValueError(msg)

    main_module.app.dependency_overrides[get_uow] = raise_value_error
    bad_request = docs_client.get("/api/catalog/items")
    assert bad_request.status_code == 400
    assert bad_request.json()["detail"] == "Некорректный параметр запроса."

    def raise_unexpected_error() -> None:
        msg = "Непредвиденный сбой"
        raise RuntimeError(msg)

    main_module.app.dependency_overrides[get_uow] = raise_unexpected_error
    handled = docs_client.get("/api/catalog/items")
    assert handled.status_code != 500
    assert handled.status_code == 400
    assert isinstance(handled.json().get("detail"), str)
