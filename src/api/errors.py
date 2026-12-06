"""Глобальные обработчики ошибок и шаблоны OpenAPI-ответов Dota Shop."""

from collections.abc import Sequence
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException

from dtos.responses import ErrorResponse

_DEFAULT_HTTP_MESSAGES: dict[int, str] = {
    status.HTTP_400_BAD_REQUEST: "Некорректный запрос.",
    status.HTTP_401_UNAUTHORIZED: "Требуется авторизация.",
    status.HTTP_403_FORBIDDEN: "Недостаточно прав для выполнения операции.",
    status.HTTP_404_NOT_FOUND: "Запрошенный ресурс не найден.",
    status.HTTP_405_METHOD_NOT_ALLOWED: (
        "HTTP-метод не поддерживается для данного маршрута."
    ),
    status.HTTP_409_CONFLICT: "Конфликт данных при выполнении операции.",
    status.HTTP_422_UNPROCESSABLE_CONTENT: "Ошибка валидации входных данных.",
}


def success_doc(model: Any, description: str) -> dict[str, Any]:
    """Формирует описание успешного ответа для параметра responses."""
    return {
        "model": model,
        "description": description,
    }


def error_doc(description: str, example: str) -> dict[str, Any]:
    """Формирует описание ошибочного ответа со схемой ErrorResponse."""
    return {
        "model": ErrorResponse,
        "description": description,
        "content": {
            "application/json": {
                "example": {"detail": example},
            },
        },
    }


def _format_validation_errors(errors: Sequence[Any]) -> str:
    """Преобразует список ошибок Pydantic в человекочитаемую строку."""
    parts: list[str] = []
    ignored_roots = {"body", "query", "path", "header", "cookie"}
    for err in errors:
        raw_loc = err.get("loc", ())
        loc_items = [str(part) for part in raw_loc if str(part) not in ignored_roots]
        field_name = ".".join(loc_items)
        message = str(err.get("msg", "Некорректное значение"))
        if message.startswith("Value error, "):
            message = message.removeprefix("Value error, ")
        if field_name:
            parts.append(f"{field_name}: {message}")
        else:
            parts.append(message)

    if not parts:
        return "Переданы некорректные входные данные."
    return "Ошибка валидации данных: " + "; ".join(parts)


async def request_validation_handler(
    _request: Request,
    exc: Exception,
) -> JSONResponse:
    """Обрабатывает ошибки валидации FastAPI и возвращает 422."""
    if isinstance(exc, RequestValidationError):
        detail = _format_validation_errors(exc.errors())
    else:
        detail = "Ошибка валидации входных данных."
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={"detail": detail},
    )


async def pydantic_validation_handler(
    _request: Request,
    exc: Exception,
) -> JSONResponse:
    """Обрабатывает ошибки валидации моделей Pydantic и возвращает 422."""
    if isinstance(exc, ValidationError):
        detail = _format_validation_errors(exc.errors())
    else:
        detail = "Ошибка валидации данных."
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={"detail": detail},
    )


async def http_exception_handler(
    _request: Request,
    exc: Exception,
) -> JSONResponse:
    """Форматирует HTTP-исключения в единый JSON {"detail": "..."}."""
    if not isinstance(exc, StarletteHTTPException):
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"detail": "Не удалось обработать запрос."},
        )

    code = exc.status_code
    if code >= status.HTTP_500_INTERNAL_SERVER_ERROR:
        code = status.HTTP_400_BAD_REQUEST

    raw_detail = exc.detail
    if isinstance(raw_detail, str) and raw_detail.strip():
        english_defaults = {"Not Found", "Method Not Allowed", "Bad Request"}
        if raw_detail in english_defaults:
            detail = _DEFAULT_HTTP_MESSAGES.get(code, raw_detail)
        else:
            detail = raw_detail
    else:
        detail = _DEFAULT_HTTP_MESSAGES.get(code, "Ошибка обработки запроса.")

    return JSONResponse(
        status_code=code,
        content={"detail": detail},
        headers=exc.headers,
    )


async def integrity_error_handler(
    _request: Request,
    _exc: Exception,
) -> JSONResponse:
    """Преобразует конфликты уникальности/ограничений БД в 409 Conflict."""
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={
            "detail": (
                "Конфликт данных: запись с такими параметрами уже существует "
                "или нарушает ограничения целостности."
            ),
        },
    )


async def sqlalchemy_error_handler(
    _request: Request,
    _exc: Exception,
) -> JSONResponse:
    """Преобразует прочие ошибки БД в человекочитаемый 400 Bad Request."""
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "detail": (
                "Не удалось выполнить операцию с данными. "
                "Проверьте корректность запроса."
            ),
        },
    )


async def value_error_handler(
    _request: Request,
    exc: Exception,
) -> JSONResponse:
    """Преобразует ошибки доменных значений ValueError в 400 Bad Request."""
    detail = str(exc).strip() or "Передано некорректное значение."
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": detail},
    )


async def lookup_error_handler(
    _request: Request,
    _exc: Exception,
) -> JSONResponse:
    """Преобразует ошибки отсутствия элемента LookupError в 404 Not Found."""
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"detail": "Запрошенный ресурс не найден."},
    )


async def unhandled_exception_handler(
    _request: Request,
    _exc: Exception,
) -> JSONResponse:
    """Перехватывает любые непредвиденные исключения без выдачи 500."""
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "detail": (
                "Не удалось обработать запрос. Проверьте переданные "
                "параметры и повторите попытку."
            ),
        },
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Регистрирует все глобальные обработчики ошибок в приложении FastAPI."""
    app.add_exception_handler(
        RequestValidationError,
        request_validation_handler,
    )
    app.add_exception_handler(ValidationError, pydantic_validation_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(IntegrityError, integrity_error_handler)
    app.add_exception_handler(SQLAlchemyError, sqlalchemy_error_handler)
    app.add_exception_handler(ValueError, value_error_handler)
    app.add_exception_handler(LookupError, lookup_error_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)
