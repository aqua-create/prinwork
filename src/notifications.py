"""Подсистема логирования и уведомлений администратора."""

from abc import ABC, abstractmethod


class Notifier(ABC):
    """Абстрактный интерфейс отправки системных уведомлений."""

    @abstractmethod
    def notify(
        self,
        message: str,
        event_type: str = "system",
        user_id: int | None = None,
    ) -> None:
        """Отправляет или фиксирует новое текстовое уведомление."""

    @abstractmethod
    def get_logs(self) -> list[str]:
        """Возвращает список всех зафиксированных уведомлений."""
