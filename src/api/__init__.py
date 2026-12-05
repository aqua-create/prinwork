"""Пакет REST API роутеров FastAPI для Dota Shop."""

from fastapi import APIRouter

from api.admin import router as admin_router
from api.auth import router as auth_router
from api.cart import router as cart_router
from api.catalog import router as catalog_router
from api.orders import router as orders_router

api_router = APIRouter(prefix="/api")
api_router.include_router(auth_router)
api_router.include_router(catalog_router)
api_router.include_router(cart_router)
api_router.include_router(orders_router)
api_router.include_router(admin_router)
