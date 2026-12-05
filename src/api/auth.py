"""REST API эндпоинты авторизации, профиля и управления балансом."""

from fastapi import APIRouter, HTTPException, Response, status

from api.dependencies import CurrentUserDep, ShopFacadeDep
from dtos.requests import (
    BalanceDepositRequest,
    LoginRequest,
    RegisterRequest,
)
from dtos.responses import (
    AuthResponse,
    BalanceResponse,
    MessageResponse,
    UserProfileResponse,
)

router = APIRouter(prefix="/auth", tags=["Auth & Profile"])


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Регистрация нового покупателя",
)
def register_user(
    payload: RegisterRequest,
    response: Response,
    facade: ShopFacadeDep,
) -> AuthResponse:
    """Регистрирует нового покупателя и сохраняет сессию в cookie."""
    result = facade.register(
        username=payload.username,
        password=payload.password,
        initial_balance=payload.initial_balance,
    )
    if not result.success or result.user is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result.message,
        )

    response.set_cookie(key="dota_user", value=result.user.username)
    return AuthResponse(
        success=True,
        message=result.message,
        user=UserProfileResponse.from_domain(result.user),
    )


@router.post(
    "/login",
    response_model=AuthResponse,
    summary="Вход в учётную запись",
)
def login_user(
    payload: LoginRequest,
    response: Response,
    facade: ShopFacadeDep,
) -> AuthResponse:
    """Проверяет логин и пароль и устанавливает cookie dota_user."""
    result = facade.login(
        username=payload.username,
        password=payload.password,
    )
    if not result.success or result.user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=result.message,
        )

    response.set_cookie(key="dota_user", value=result.user.username)
    return AuthResponse(
        success=True,
        message=result.message,
        user=UserProfileResponse.from_domain(result.user),
    )


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Выход из учётной записи",
)
def logout_user(response: Response) -> MessageResponse:
    """Удаляет cookie текущей пользовательской сессии."""
    response.delete_cookie(key="dota_user")
    return MessageResponse(success=True, message="Вы вышли из аккаунта.")


@router.get(
    "/me",
    response_model=UserProfileResponse,
    summary="Профиль и инвентарь текущего пользователя",
)
def get_profile(current_user: CurrentUserDep) -> UserProfileResponse:
    """Возвращает профиль, баланс и инвентарь авторизованного пользователя."""
    return UserProfileResponse.from_domain(current_user)


@router.post(
    "/balance/deposit",
    response_model=BalanceResponse,
    summary="Пополнение виртуального баланса",
)
def deposit_balance(
    payload: BalanceDepositRequest,
    current_user: CurrentUserDep,
    facade: ShopFacadeDep,
) -> BalanceResponse:
    """Пополняет баланс текущего пользователя на указанную сумму."""
    success, message, balance = facade.deposit_balance(
        username=current_user.username,
        amount=payload.amount,
    )
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=message,
        )
    return BalanceResponse(success=True, message=message, balance=balance)


@router.post(
    "/balance/reset",
    response_model=BalanceResponse,
    summary="Обнуление виртуального баланса",
)
def reset_balance(
    current_user: CurrentUserDep,
    facade: ShopFacadeDep,
) -> BalanceResponse:
    """Обнуляет баланс текущего пользователя."""
    success, message, balance = facade.reset_balance(current_user.username)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=message,
        )
    return BalanceResponse(success=True, message=message, balance=balance)
