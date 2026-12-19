from django.db import models
from django.conf import settings


class ContentReport(models.Model):
    """Жалоба на контент (пост, комментарий, сообщение)."""

    class ContentType(models.TextChoices):
        POST = 'post', 'Пост в группе'
        COMMENT = 'comment', 'Комментарий'
        MESSAGE = 'message', 'Личное сообщение'
        USER = 'user', 'Профиль пользователя'

    class ReportStatus(models.TextChoices):
        PENDING = 'pending', 'На рассмотрении'
        RESOLVED = 'resolved', 'Решено (контент оставлен)'
        REMOVED = 'removed', 'Контент удален'
        USER_BANNED = 'banned', 'Пользователь заблокирован'

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sent_reports',
        verbose_name='Кто пожаловался'
    )
    content_type = models.CharField(
        max_length=20,
        choices=ContentType.choices,
        verbose_name='Тип контента'
    )
    # Храним ID объекта как строку, чтобы не делать сложную GenericForeignKey связь на этом этапе
    object_id = models.PositiveIntegerField(
        verbose_name='ID объекта'
    )
    reason = models.TextField(
        verbose_name='Причина жалобы'
    )
    status = models.CharField(
        max_length=20,
        choices=ReportStatus.choices,
        default=ReportStatus.PENDING,
        verbose_name='Статус'
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата жалобы'
    )
    resolved_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Дата решения'
    )
    moderator_comment = models.TextField(
        blank=True,
        verbose_name='Комментарий модератора'
    )

    class Meta:
        verbose_name = 'Жалоба на контент'
        verbose_name_plural = 'Жалобы на контент'
        ordering = ['-created_at']

    def __str__(self):
        return f"Жалоба #{self.id} от {self.reporter.username} ({self.get_status_display()})"


class ModerationLog(models.Model):
    """Лог действий модераторов (для аудита и безопасности)."""

    moderator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='moderation_actions',
        verbose_name='Модератор'
    )
    action = models.CharField(
        max_length=100,
        verbose_name='Действие'
    )
    details = models.TextField(
        blank=True,
        verbose_name='Подробности'
    )
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        verbose_name='IP адрес'
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата действия'
    )

    class Meta:
        verbose_name = 'Лог модерации'
        verbose_name_plural = 'Логи модерации'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.moderator} - {self.action} at {self.created_at}"