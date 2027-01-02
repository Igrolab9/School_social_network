# content_moderation/moderators/base.py
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional


class ModerationStatus(Enum):
    """Статусы проверки контента согласно регламенту школы."""
    PASS = "pass"               # Разрешено
    BLOCK = "block"             # Автоматическая блокировка (явный мат)
    REVIEW = "review"           # Требуется ручная проверка педагога (спорное)


@dataclass(frozen=True)
class ModerationResult:
    """
    Неизменяемый результат проверки.
    frozen=True защищает от случайного изменения статуса в рантайме.
    """
    status: ModerationStatus
    reason: str = ""
    matched_words: tuple[str, ...] = ()
    confidence: float = 1.0  # Для ML-моделей: 0.0 - 1.0

    @property
    def is_safe(self) -> bool:
        return self.status == ModerationStatus.PASS

    @property
    def needs_manual_review(self) -> bool:
        return self.status == ModerationStatus.REVIEW


class BaseTextModerator(ABC):
    """
    Контракт для всех проверок текста.
    MessageService зависит только от этого абстрактного класса.
    """

    @abstractmethod
    def check(self, text: str) -> ModerationResult:
        """
        Проверяет текст и возвращает стандартизированный результат.
        Не должен выбрасывать исключения при штатной работе.
        """
        raise NotImplementedError