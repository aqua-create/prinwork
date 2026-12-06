"""REST API эндпоинты авторизации, профиля и управления балансом."""

from fastapi import APIRouter, HTTPException, Response, status

from api.dependencies import CurrentUserDep, ShopFacadeDep
from api.errors import error_doc, success_doc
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
    description=(
        "Создаёт нового пользователя с ролью покупателя, начисляет "
        "начальный виртуальный баланс и устанавливает cookie dota_user."
    ),
    responses={
        status.HTTP_201_CREATED: success_doc(
            AuthResponse,
            "Покупатель успешно зарегистрирован.",
        ),
        status.HTTP_400_BAD_REQUEST: error_doc(
            "Ошибка бизнес-логики при регистрации.",
            "Не удалось зарегистрировать пользователя.",
        ),
        status.HTTP_409_CONFLICT: error_doc(
            "Пользователь с таким логином уже существует.",
            "Пользователь с логином 'gamer' уже существует.",
        ),
        status.HTTP_422_UNPROCESSABLE_CONTENT: error_doc(
            "Ошибка валидации полей логина, пароля или баланса.",
            "Ошибка валидации данных: username: Логин не должен содержать пробелы.",
        ),
    },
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
        lower_msg = result.message.lower()
        error_status = (
            status.HTTP_409_CONFLICT
            if "уже" in lower_msg or "занят" in lower_msg
            else status.HTTP_400_BAD_REQUEST
        )
        raise HTTPException(
            status_code=error_status,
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
    description=(
        "Проверяет логин и пароль учётной записи и сохраняет имя "
        "пользователя в cookie dota_user для последующих запросов."
    ),
    responses={
        status.HTTP_200_OK: success_doc(
            AuthResponse,
            "Успешный вход в учётную запись.",
        ),
        status.HTTP_401_UNAUTHORIZED: error_doc(
            "Неверный логин или пароль.",
            "Неверный логин или пароль.",
        ),
        status.HTTP_422_UNPROCESSABLE_CONTENT: error_doc(
            "Ошибка валидации данных входа.",
            "Ошибка валидации данных: username: Логин не может быть пустым.",
        ),
    },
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
    description="Очищает cookie пользовательской сессии dota_user.",
    responses={
        status.HTTP_200_OK: success_doc(
            MessageResponse,
            "Сессия пользователя завершена.",
        ),
    },
)
def logout_user(response: Response) -> MessageResponse:
    """Удаляет cookie текущей пользовательской сессии."""
    response.delete_cookie(key="dota_user")
    return MessageResponse(success=True, message="Вы вышли из аккаунта.")


@router.get(
    "/me",
    response_model=UserProfileResponse,
    summary="Профиль и инвентарь текущего пользователя",
    description=(
        "Возвращает данные учётной записи, текущий виртуальный баланс, "
        "количество позиций в корзине и список купленных предметов."
    ),
    responses={
        status.HTTP_200_OK: success_doc(
            UserProfileResponse,
            "Профиль авторизованного пользователя.",
        ),
        status.HTTP_401_UNAUTHORIZED: error_doc(
            "Пользователь не авторизован.",
            "Требуется авторизация (передайте заголовок X-Username).",
        ),
    },
)
def get_profile(current_user: CurrentUserDep) -> UserProfileResponse:
    """Возвращает профиль, баланс и инвентарь авторизованного пользователя."""
    return UserProfileResponse.from_domain(current_user)


@router.post(
    "/balance/deposit",
    response_model=BalanceResponse,
    summary="Пополнение виртуального баланса",
    description=(
        "Увеличивает виртуальный баланс текущего авторизованного "
        "пользователя на положительную сумму."
    ),
    responses={
        status.HTTP_200_OK: success_doc(
            BalanceResponse,
            "Баланс успешно пополнен.",
        ),
        status.HTTP_400_BAD_REQUEST: error_doc(
            "Невозможно выполнить пополнение баланса.",
            "Сумма пополнения должна быть положительной.",
        ),
        status.HTTP_401_UNAUTHORIZED: error_doc(
            "Пользователь не авторизован.",
            "Требуется авторизация (передайте заголовок X-Username).",
        ),
        status.HTTP_422_UNPROCESSABLE_CONTENT: error_doc(
            "Передана неположительная или некорректная сумма пополнения.",
            "Ошибка валидации данных: amount: Input should be greater than 0",
        ),
    },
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
    description="Сбрасывает текущий виртуальный баланс пользователя до 0.0.",
    responses={
        status.HTTP_200_OK: success_doc(
            BalanceResponse,
            "Баланс успешно обнулён.",
        ),
        status.HTTP_400_BAD_REQUEST: error_doc(
            "Не удалось обнулить баланс пользователя.",
            "Пользователь не найден.",
        ),
        status.HTTP_401_UNAUTHORIZED: error_doc(
            "Пользователь не авторизован.",
            "Требуется авторизация (передайте заголовок X-Username).",
        ),
    },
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
