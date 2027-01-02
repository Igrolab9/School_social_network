# content_moderation/models.py
from django.db import models
from django.core.validators import MinLengthValidator
from django.conf import settings


class ModerationLog(models.Model):
    """
    Журнал всех действий модерации (автоматических и ручных).
    Требование п. 4.5 Служебной записки: фиксировать все блокировки.
    """
    moderator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Модератор (null = автофильтр)"
    )
    action = models.CharField(
        max_length=255,
        verbose_name="Действие"
    )
    details = models.TextField(
        verbose_name="Подробности"
    )
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        verbose_name="IP адрес"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Дата события"
    )

    class Meta:
        verbose_name = "Журнал модерации"
        verbose_name_plural = "Журналы модерации"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.action} ({self.created_at:%Y-%m-%d %H:%M})"


class BannedWord(models.Model):
    """
    Черный список слов для автоматической блокировки.
    Храним в нижнем регистре для быстрого поиска.
    """
    word = models.CharField(
        max_length=100,
        unique=True,
        verbose_name="Запрещенное слово",
        validators=[MinLengthValidator(2)],
        db_index=True
    )
    added_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата добавления")
    added_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Добавил модератор"
    )

    class Meta:
        verbose_name = "Запрещенное слово"
        verbose_name_plural = "Черный список слов"
        ordering = ['word']

    def __str__(self):
        return self.word

    def save(self, *args, **kwargs):
        # Нормализация: всегда храним в lower case без пробелов
        self.word = self.word.strip().lower()
        super().save(*args, **kwargs)


class AllowedWord(models.Model):
    """
    Белый список. Слова, которые могут выглядеть как нарушения,
    но являются нормой в школьном контексте (термины, названия игр).
    Имеет приоритет над черным списком.
    """
    word = models.CharField(
        max_length=100,
        unique=True,
        verbose_name="Разрешенное слово",
        db_index=True
    )
    category = models.CharField(
        max_length=50,
        blank=True,
        verbose_name="Категория (учеба/игры/прочее)"
    )

    class Meta:
        verbose_name = "Разрешенное слово"
        verbose_name_plural = "Белый список слов"
        ordering = ['word']

    def __str__(self):
        return f"{self.word} ({self.category})" if self.category else self.word

    def save(self, *args, **kwargs):
        self.word = self.word.strip().lower()
        super().save(*args, **kwargs)