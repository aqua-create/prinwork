"""Событийная шина Dota Shop на основе паттерна Observer (Наблюдатель)."""

from abc import ABC, abstractmethod
from dataclasses import dataclass

from notifications import Notifier


@dataclass(frozen=True)
class ShopEvent:
    """Доменное событие магазина, передаваемое наблюдателям."""

    event_type: str
    message: str
    user_id: int | None = None


class EventObserver(ABC):
    """Абстрактный наблюдатель, реагирующий на доменные события."""

    @abstractmethod
    def update(self, event: ShopEvent) -> None:
        """Обрабатывает поступившее событие магазина."""


class TelegramLogObserver(EventObserver):
    """Наблюдатель, записывающий события в журнал Telegram-уведомлений."""

    def __init__(self, notifier: Notifier) -> None:
        """Инициализирует наблюдателя переданным хранилищем уведомлений."""
        self._notifier = notifier

    def update(self, event: ShopEvent) -> None:
        """Передаёт данные события в подсистему уведомлений."""
        self._notifier.notify(
            message=event.message,
            event_type=event.event_type,
            user_id=event.user_id,
        )


class EventPublisher:
    """Издатель событий, оповещающий всех подписанных наблюдателей."""

    def __init__(self) -> None:
        """Инициализирует пустой список подписчиков."""
        self._observers: list[EventObserver] = []

    def subscribe(self, observer: EventObserver) -> None:
        """Регистрирует нового наблюдателя."""
        if observer not in self._observers:
            self._observers.append(observer)

    def unsubscribe(self, observer: EventObserver) -> None:
        """Удаляет наблюдателя из списка подписчиков."""
        if observer in self._observers:
            self._observers.remove(observer)

    def publish(self, event: ShopEvent) -> None:
        """Рассылает событие всем подписанным наблюдателям."""
        for observer in self._observers:
            observer.update(event)
