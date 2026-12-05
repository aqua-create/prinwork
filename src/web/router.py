"""Маршруты минимального HTML-интерфейса Dota Shop на Jinja2."""

from pathlib import Path
from typing import Annotated
from urllib.parse import urlencode

from fastapi import APIRouter, Cookie, Form, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from api.dependencies import ShopFacadeDep
from models import OrderStatus, User, UserRole

TEMPLATES_DIR = Path(__file__).resolve().parents[2] / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

web_router = APIRouter(include_in_schema=False)


def _redirect(
    path: str,
    msg: str | None = None,
    err: str | None = None,
) -> RedirectResponse:
    """Формирует 303-редирект с опциональным flash-сообщением в URL."""
    params: dict[str, str] = {}
    if msg:
        params["msg"] = msg
    if err:
        params["err"] = err
    target = f"{path}?{urlencode(params)}" if params else path
    return RedirectResponse(
        url=target,
        status_code=status.HTTP_303_SEE_OTHER,
    )


def _resolve_user(
    facade: ShopFacadeDep,
    dota_user: str | None,
) -> User | None:
    """Возвращает текущего пользователя из cookie или None."""
    if not dota_user:
        return None
    return facade.get_user(dota_user)


def _parse_optional_float(raw: str | None) -> float | None:
    """Безопасно преобразует строковый параметр цены в float или None."""
    if raw is None or not raw.strip():
        return None
    try:
        return float(raw.strip().replace(",", "."))
    except ValueError:
        return None


@web_router.get("/", response_class=HTMLResponse)
def catalog_page(
    request: Request,
    facade: ShopFacadeDep,
    dota_user: Annotated[str | None, Cookie()] = None,
    hero: str | None = None,
    rarity: str | None = None,
    min_price: str | None = None,
    max_price: str | None = None,
    q: str | None = None,
    sort: str | None = None,
    msg: str | None = None,
    err: str | None = None,
) -> HTMLResponse:
    """Отображает витрину каталога с фильтрами и сортировкой."""
    user = _resolve_user(facade, dota_user)
    items = facade.list_items(
        hero=hero,
        rarity=rarity,
        min_price=_parse_optional_float(min_price),
        max_price=_parse_optional_float(max_price),
        query=q,
        sort=sort,
    )
    return templates.TemplateResponse(
        request=request,
        name="catalog.html",
        context={
            "user": user,
            "items": items,
            "filters": {
                "hero": hero or "",
                "rarity": rarity or "",
                "min_price": min_price or "",
                "max_price": max_price or "",
                "q": q or "",
                "sort": sort or "",
            },
            "msg": msg,
            "err": err,
        },
    )


@web_router.get("/auth", response_class=HTMLResponse)
def auth_page(
    request: Request,
    facade: ShopFacadeDep,
    dota_user: Annotated[str | None, Cookie()] = None,
    msg: str | None = None,
    err: str | None = None,
) -> HTMLResponse:
    """Отображает страницу входа и регистрации."""
    user = _resolve_user(facade, dota_user)
    return templates.TemplateResponse(
        request=request,
        name="auth.html",
        context={"user": user, "msg": msg, "err": err},
    )


@web_router.post("/auth/login")
def web_login(
    facade: ShopFacadeDep,
    username: Annotated[str, Form()],
    password: Annotated[str, Form()],
) -> RedirectResponse:
    """Обрабатывает форму входа и сохраняет cookie dota_user."""
    result = facade.login(username=username, password=password)
    if not result.success or result.user is None:
        return _redirect("/auth", err=result.message)

    target = "/admin" if result.user.role == UserRole.ADMIN else "/"
    response = _redirect(target, msg=result.message)
    response.set_cookie(key="dota_user", value=result.user.username)
    return response


@web_router.post("/auth/register")
def web_register(
    facade: ShopFacadeDep,
    username: Annotated[str, Form()],
    password: Annotated[str, Form()],
) -> RedirectResponse:
    """Обрабатывает форму регистрации нового покупателя."""
    result = facade.register(username=username, password=password)
    if not result.success or result.user is None:
        return _redirect("/auth", err=result.message)

    response = _redirect("/", msg=result.message)
    response.set_cookie(key="dota_user", value=result.user.username)
    return response


@web_router.post("/auth/logout")
def web_logout() -> RedirectResponse:
    """Выходит из аккаунта и удаляет cookie."""
    response = _redirect("/auth", msg="Вы вышли из аккаунта.")
    response.delete_cookie(key="dota_user")
    return response


@web_router.get("/cart", response_class=HTMLResponse, response_model=None)
def cart_page(
    request: Request,
    facade: ShopFacadeDep,
    dota_user: Annotated[str | None, Cookie()] = None,
    msg: str | None = None,
    err: str | None = None,
) -> HTMLResponse | RedirectResponse:
    """Отображает корзину покупателя со скидкой и формой оплаты."""
    user = _resolve_user(facade, dota_user)
    if user is None:
        return _redirect("/auth", err="Войдите, чтобы открыть корзину.")

    summary = facade.get_cart_summary(user.username)
    return templates.TemplateResponse(
        request=request,
        name="cart.html",
        context={
            "user": user,
            "summary": summary,
            "msg": msg,
            "err": err,
        },
    )


@web_router.post("/cart/add")
def web_cart_add(
    facade: ShopFacadeDep,
    item_id: Annotated[int, Form()],
    quantity: Annotated[int, Form()] = 1,
    dota_user: Annotated[str | None, Cookie()] = None,
) -> RedirectResponse:
    """Добавляет товар в корзину с витрины."""
    user = _resolve_user(facade, dota_user)
    if user is None:
        return _redirect("/auth", err="Войдите, чтобы добавлять товары.")

    success, message = facade.add_to_cart(user.username, item_id, quantity)
    return _redirect(
        "/", msg=message if success else None, err=None if success else message
    )


@web_router.post("/cart/update")
def web_cart_update(
    facade: ShopFacadeDep,
    item_id: Annotated[int, Form()],
    quantity: Annotated[int, Form()],
    dota_user: Annotated[str | None, Cookie()] = None,
) -> RedirectResponse:
    """Изменяет количество товара в корзине."""
    user = _resolve_user(facade, dota_user)
    if user is None:
        return _redirect("/auth", err="Требуется авторизация.")

    success, message = facade.update_cart_item(
        user.username,
        item_id,
        quantity,
    )
    return _redirect(
        "/cart", msg=message if success else None, err=None if success else message
    )


@web_router.post("/cart/remove")
def web_cart_remove(
    facade: ShopFacadeDep,
    item_id: Annotated[int, Form()],
    dota_user: Annotated[str | None, Cookie()] = None,
) -> RedirectResponse:
    """Удаляет позицию из корзины."""
    user = _resolve_user(facade, dota_user)
    if user is None:
        return _redirect("/auth", err="Требуется авторизация.")

    success, message = facade.remove_from_cart(user.username, item_id)
    return _redirect(
        "/cart", msg=message if success else None, err=None if success else message
    )


@web_router.post("/cart/promo")
def web_cart_apply_promo(
    facade: ShopFacadeDep,
    code: Annotated[str, Form()],
    dota_user: Annotated[str | None, Cookie()] = None,
) -> RedirectResponse:
    """Применяет скидочный промокод к корзине."""
    user = _resolve_user(facade, dota_user)
    if user is None:
        return _redirect("/auth", err="Требуется авторизация.")

    success, message = facade.apply_promo(user.username, code)
    return _redirect(
        "/cart", msg=message if success else None, err=None if success else message
    )


@web_router.post("/cart/promo/clear")
def web_cart_clear_promo(
    facade: ShopFacadeDep,
    dota_user: Annotated[str | None, Cookie()] = None,
) -> RedirectResponse:
    """Сбрасывает активный промокод в корзине."""
    user = _resolve_user(facade, dota_user)
    if user is None:
        return _redirect("/auth", err="Требуется авторизация.")

    _, message = facade.clear_promo(user.username)
    return _redirect("/cart", msg=message)


@web_router.post("/cart/checkout")
def web_cart_checkout(
    facade: ShopFacadeDep,
    dota_user: Annotated[str | None, Cookie()] = None,
) -> RedirectResponse:
    """Проводит оплату корзины и перенаправляет в профиль."""
    user = _resolve_user(facade, dota_user)
    if user is None:
        return _redirect("/auth", err="Требуется авторизация.")

    result = facade.checkout(user.username)
    if not result.success:
        return _redirect("/cart", err=result.message)
    return _redirect("/profile", msg=result.message)


@web_router.get("/profile", response_class=HTMLResponse, response_model=None)
def profile_page(
    request: Request,
    facade: ShopFacadeDep,
    dota_user: Annotated[str | None, Cookie()] = None,
    msg: str | None = None,
    err: str | None = None,
) -> HTMLResponse | RedirectResponse:
    """Отображает профиль, управление балансом, инвентарь и историю заказов."""
    user = _resolve_user(facade, dota_user)
    if user is None:
        return _redirect("/auth", err="Войдите, чтобы открыть профиль.")

    orders = facade.get_user_orders(user.username)
    return templates.TemplateResponse(
        request=request,
        name="profile.html",
        context={
            "user": user,
            "orders": orders,
            "msg": msg,
            "err": err,
        },
    )


@web_router.post("/profile/deposit")
def web_deposit(
    facade: ShopFacadeDep,
    amount: Annotated[float, Form()],
    dota_user: Annotated[str | None, Cookie()] = None,
) -> RedirectResponse:
    """Пополняет баланс пользователя из формы профиля."""
    user = _resolve_user(facade, dota_user)
    if user is None:
        return _redirect("/auth", err="Требуется авторизация.")

    success, message, _ = facade.deposit_balance(user.username, amount)
    return _redirect(
        "/profile", msg=message if success else None, err=None if success else message
    )


@web_router.post("/profile/reset")
def web_reset_balance(
    facade: ShopFacadeDep,
    dota_user: Annotated[str | None, Cookie()] = None,
) -> RedirectResponse:
    """Обнуляет баланс пользователя."""
    user = _resolve_user(facade, dota_user)
    if user is None:
        return _redirect("/auth", err="Требуется авторизация.")

    _, message, _ = facade.reset_balance(user.username)
    return _redirect("/profile", msg=message)


@web_router.get("/admin", response_class=HTMLResponse, response_model=None)
def admin_page(
    request: Request,
    facade: ShopFacadeDep,
    dota_user: Annotated[str | None, Cookie()] = None,
    msg: str | None = None,
    err: str | None = None,
) -> HTMLResponse | RedirectResponse:
    """Отображает панель администратора: промокоды, заказы и логи."""
    user = _resolve_user(facade, dota_user)
    if user is None or user.role != UserRole.ADMIN:
        return _redirect("/auth", err="Войдите под учётной записью admin.")

    return templates.TemplateResponse(
        request=request,
        name="admin.html",
        context={
            "user": user,
            "promos": facade.list_promos(),
            "orders": facade.get_all_orders(),
            "statuses": list(OrderStatus),
            "logs": facade.get_notification_logs(),
            "msg": msg,
            "err": err,
        },
    )


@web_router.post("/admin/promos/create")
def web_admin_create_promo(
    facade: ShopFacadeDep,
    code: Annotated[str, Form()],
    discount_percent: Annotated[float, Form()],
    dota_user: Annotated[str | None, Cookie()] = None,
) -> RedirectResponse:
    """Создаёт новый промокод из панели администратора."""
    user = _resolve_user(facade, dota_user)
    if user is None or user.role != UserRole.ADMIN:
        return _redirect("/auth", err="Нет прав администратора.")

    success, message = facade.create_promo(code, discount_percent)
    return _redirect(
        "/admin", msg=message if success else None, err=None if success else message
    )


@web_router.post("/admin/promos/deactivate")
def web_admin_deactivate_promo(
    facade: ShopFacadeDep,
    code: Annotated[str, Form()],
    dota_user: Annotated[str | None, Cookie()] = None,
) -> RedirectResponse:
    """Отключает промокод из панели администратора."""
    user = _resolve_user(facade, dota_user)
    if user is None or user.role != UserRole.ADMIN:
        return _redirect("/auth", err="Нет прав администратора.")

    if facade.deactivate_promo(code):
        return _redirect("/admin", msg=f"Промокод {code.upper()} отключён.")
    return _redirect("/admin", err="Не удалось отключить промокод.")


@web_router.post("/admin/orders/{order_id}/status")
def web_admin_order_status(
    order_id: int,
    facade: ShopFacadeDep,
    new_status: Annotated[str, Form()],
    dota_user: Annotated[str | None, Cookie()] = None,
) -> RedirectResponse:
    """Обновляет статус заказа из панели администратора."""
    user = _resolve_user(facade, dota_user)
    if user is None or user.role != UserRole.ADMIN:
        return _redirect("/auth", err="Нет прав администратора.")

    try:
        parsed_status = OrderStatus(new_status)
    except ValueError:
        return _redirect("/admin", err="Неизвестный статус заказа.")

    updated = facade.update_order_status(order_id, parsed_status)
    if updated is None:
        return _redirect("/admin", err=f"Заказ #{order_id} не найден.")
    return _redirect(
        "/admin",
        msg=f"Статус заказа #{updated.id} изменён на «{updated.status.value}».",
    )
