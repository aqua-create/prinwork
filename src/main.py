"""Единая точка входа веб-приложения Dota Shop на базе FastAPI."""

import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from api import api_router
from api.errors import register_exception_handlers
from db.database import SessionLocal
from db.seed import seed_initial_data
from web.router import web_router

OPENAPI_TAGS = [
    {
        "name": "Auth & Profile",
        "description": (
            "Регистрация, вход/выход, профиль, инвентарь и управление "
            "виртуальным балансом пользователя."
        ),
    },
    {
        "name": "Catalog",
        "description": (
            "Просмотр каталога предметов Dota 2, фильтрация по герою, "
            "редкости, цене, поиск и сортировка."
        ),
    },
    {
        "name": "Cart",
        "description": (
            "Управление позициями корзины покупателя и применение скидочных промокодов."
        ),
    },
    {
        "name": "Orders",
        "description": (
            "Оплата корзины с виртуального баланса и просмотр истории "
            "собственных заказов."
        ),
    },
    {
        "name": "Admin",
        "description": (
            "Панель администратора: управление промокодами, заказами "
            "всех покупателей и журналом уведомлений."
        ),
    },
]


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Инициализирует стартовые данные в PostgreSQL при старте сервера."""
    seed_initial_data(SessionLocal)
    yield


def create_app() -> FastAPI:
    """Создаёт и настраивает экземпляр FastAPI-приложения Dota Shop."""
    application = FastAPI(
        title="Dota Shop API",
        description=(
            "REST API интернет-магазина внутриигровых предметов Dota 2 "
            "с валидацией Pydantic DTO, архитектурой Repository / Service "
            "Layer / Unit of Work и глобальной обработкой ошибок."
        ),
        version="1.0.0",
        openapi_tags=OPENAPI_TAGS,
        lifespan=lifespan,
    )
    register_exception_handlers(application)
    application.include_router(api_router)
    application.include_router(web_router, include_in_schema=False)
    return application


app = create_app()


def main() -> None:
    """Запускает встроенный ASGI-сервер Uvicorn."""
    uvicorn.run(app, host="127.0.0.1", port=8000)


if __name__ == "__main__":
    main()
