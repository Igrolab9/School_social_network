from django.db import models
from django.conf import settings


class Conversation(models.Model):
    """Диалог между двумя пользователями."""

    participants = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='conversations',
        verbose_name='Участники диалога'
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата начала диалога'
    )

    # Для быстрого отображения в списке диалогов
    last_message_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Время последнего сообщения'
    )

    class Meta:
        verbose_name = 'Диалог'
        verbose_name_plural = 'Диалоги'
        ordering = ['-last_message_at']

    def __str__(self):
        names = [u.username for u in self.participants.all()]
        return f"Диалог: {', '.join(names)}"


class Message(models.Model):
    """Сообщение в диалоге."""

    class MessageStatus(models.TextChoices):
        SENT = 'sent', 'Отправлено'
        DELIVERED = 'delivered', 'Доставлено'
        READ = 'read', 'Прочитано'
        BLOCKED = 'blocked', 'Заблокировано модерацией'

    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name='messages',
        verbose_name='Диалог'
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sent_messages',
        verbose_name='Отправитель'
    )
    content = models.TextField(
        blank=True,
        verbose_name='Текст сообщения'
    )

    # Вложения (фото, файлы)
    attachment = models.FileField(
        upload_to='messages/attachments/',
        blank=True,
        null=True,
        verbose_name='Вложение (файл/фото)'
    )

    status = models.CharField(
        max_length=20,
        choices=MessageStatus.choices,
        default=MessageStatus.SENT,
        verbose_name='Статус'
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата отправки'
    )

    class Meta:
        verbose_name = 'Сообщение'
        verbose_name_plural = 'Сообщения'
        ordering = ['created_at']

    def __str__(self):
        return f"Сообщение от {self.sender.username} в {self.conversation.id}"

    def save(self, *args, **kwargs):
        # Обновляем время последнего сообщения в диалоге при сохранении
        super().save(*args, **kwargs)
        self.conversation.last_message_at = self.created_at
        self.conversation.save()