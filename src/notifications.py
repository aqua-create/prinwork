"""Подсистема логирования и уведомлений администратора."""

from abc import ABC, abstractmethod
from datetime import datetime


class Notifier(ABC):
    """Абстрактный интерфейс отправки системных уведомлений."""

    @abstractmethod
    def notify(self, message: str) -> None:
        """Отправляет или фиксирует новое текстовое уведомление."""

    @abstractmethod
    def get_logs(self) -> list[str]:
        """Возвращает список всех зафиксированных уведомлений."""


class TelegramLogNotifier(Notifier):
    """Имитация отправки уведомлений администратору в Telegram."""

    def __init__(self) -> None:
        """Инициализирует внутреннее хранилище текстовых логов."""
        self._logs: list[str] = []

    def notify(self, message: str) -> None:
        """Сохраняет сообщение с отметкой времени в журнал уведомлений."""
        timestamp = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
        self._logs.append(f"[{timestamp}] [Telegram] {message}")

    def get_logs(self) -> list[str]:
        """Возвращает копию списка всех уведомлений."""
        return list(self._logs)
