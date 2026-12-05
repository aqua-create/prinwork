"""Хранение пользователей, регистрация и аутентификация Dota Shop."""

from abc import ABC, abstractmethod

from models import AuthResult, User, UserRole
from notifications import Notifier


class UserRepository(ABC):
    """Абстрактный интерфейс репозитория пользователей."""

    @abstractmethod
    def get_by_username(self, username: str) -> User | None:
        """Возвращает пользователя по логину или None, если он не найден."""

    @abstractmethod
    def add(self, user: User) -> None:
        """Сохраняет нового пользователя в хранилище."""

    @abstractmethod
    def exists(self, username: str) -> bool:
        """Проверяет, занят ли указанный логин."""


class InMemoryUserRepository(UserRepository):
    """Реализация хранилища пользователей в оперативной памяти."""

    def __init__(self, initial_users: list[User] | None = None) -> None:
        """Инициализирует хранилище необязательным списком пользователей."""
        self._users: dict[str, User] = {}
        if initial_users is not None:
            for user in initial_users:
                self.add(user)

    def get_by_username(self, username: str) -> User | None:
        """Ищет пользователя по логину без учёта регистра."""
        return self._users.get(username.strip().lower())

    def add(self, user: User) -> None:
        """Добавляет пользователя в словарь по нормализованному логину."""
        self._users[user.username.strip().lower()] = user

    def exists(self, username: str) -> bool:
        """Возвращает True, если логин уже зарегистрирован."""
        return username.strip().lower() in self._users


class AuthService:
    """Сервис регистрации и входа пользователей по логину и паролю."""

    def __init__(
        self,
        user_repository: UserRepository,
        notifier: Notifier,
    ) -> None:
        """Инициализирует сервис хранилищем пользователей и уведомителем."""
        self._users = user_repository
        self._notifier = notifier

    def register(
        self,
        username: str,
        password: str,
        initial_balance: float = 1000.0,
    ) -> AuthResult:
        """Регистрирует нового покупателя со стартовым балансом."""
        clean_username = username.strip()
        if not clean_username:
            return AuthResult(
                success=False,
                message="Логин не может быть пустым.",
            )
        if not password.strip():
            return AuthResult(
                success=False,
                message="Пароль не может быть пустым.",
            )
        if self._users.exists(clean_username):
            return AuthResult(
                success=False,
                message="Пользователь с таким логином уже существует.",
            )

        user = User(
            username=clean_username,
            password=password,
            role=UserRole.BUYER,
            balance=initial_balance,
        )
        self._users.add(user)
        self._notifier.notify(f"Зарегистрирован новый покупатель: {user.username}.")
        return AuthResult(
            success=True,
            message=f"Регистрация успешна! Добро пожаловать, {user.username}.",
            user=user,
        )

    def login(self, username: str, password: str) -> AuthResult:
        """Проверяет логин и пароль и возвращает результат входа."""
        user = self._users.get_by_username(username)
        if user is None or user.password != password:
            return AuthResult(
                success=False,
                message="Неверный логин или пароль.",
            )
        return AuthResult(
            success=True,
            message=f"Вход выполнен! Добро пожаловать, {user.username}.",
            user=user,
        )
