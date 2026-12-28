import os
import uuid

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import models
from django.db.models.signals import post_delete
from django.dispatch import receiver
from django.utils import timezone


class PrivateAttachmentStorage(FileSystemStorage):
    """
    Приватное хранилище ВНЕ MEDIA_ROOT.
    Файлы из private_media/ не раздаются по прямым ссылкам /media/... —
    скачать вложение можно только через MessageAttachmentView,
    которая проверяет, что скачивающий — участник диалога (или модератор).

    Путь читается из настроек динамически (property вместо кэша),
    поэтому в тестах работает override_settings(PRIVATE_MEDIA_ROOT=...).
    base_url = None: публичного URL у этих файлов НЕТ вообще —
    любая попытка взять .url упадёт с ошибкой, а не отдаст файл миру.
    """

    @property
    def base_location(self):
        return str(settings.PRIVATE_MEDIA_ROOT)

    @property
    def location(self):
        return os.path.abspath(self.base_location)

    @property
    def base_url(self):
        return None


def attachment_upload_to(instance, filename):
    """
    Случайное имя файла: uuid4 + дата.
    Защищает от подбора чужих файлов, конфликтов имён и path traversal
    (../../settings.py и т.п.). Исходное имя храним отдельно — для показа.
    """
    ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else 'bin'
    return f'messages/{timezone.now():%Y/%m}/{uuid.uuid4().hex}.{ext}'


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
    """Сообщение в диалоге: текст, вложение (картинка/файл) или и то и другое."""

    class MessageStatus(models.TextChoices):
        SENT = 'sent', 'Отправлено'
        DELIVERED = 'delivered', 'Доставлено'
        READ = 'read', 'Прочитано'
        BLOCKED = 'blocked', 'Заблокировано модерацией'

    class AttachmentKind(models.TextChoices):
        IMAGE = 'image', 'Картинка'
        FILE = 'file', 'Документ'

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

    # --- Вложения (фото, файлы) ---
    # Файл лежит в ПРИВАТНОМ хранилище со случайным именем.
    attachment = models.FileField(
        upload_to=attachment_upload_to,
        storage=PrivateAttachmentStorage,
        blank=True,
        null=True,
        verbose_name='Вложение (файл/фото)'
    )
    attachment_original_name = models.CharField(
        max_length=255,
        blank=True,
        verbose_name='Исходное имя файла'
    )
    attachment_kind = models.CharField(
        max_length=10,
        choices=AttachmentKind.choices,
        blank=True,
        verbose_name='Тип вложения'
    )
    attachment_size = models.PositiveIntegerField(
        default=0,
        verbose_name='Размер вложения (байт)'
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

    # --- Удобные свойства для шаблонов ---

    @property
    def has_attachment(self):
        return bool(self.attachment)

    @property
    def is_image_attachment(self):
        return self.has_attachment and self.attachment_kind == self.AttachmentKind.IMAGE

    @property
    def attachment_size_display(self):
        """Размер вложения для показа: '2.4 МБ' / '150 КБ'."""
        size = self.attachment_size
        if size >= 1024 * 1024:
            return f'{size / (1024 * 1024):.1f} МБ'
        return f'{max(1, size // 1024)} КБ'

    def save(self, *args, **kwargs):
        is_new = self._state.adding
        super().save(*args, **kwargs)
        if is_new:
            # Обновляем время последнего сообщения точечным UPDATE,
            # без лишнего полного сохранения диалога.
            Conversation.objects.filter(pk=self.conversation_id).update(
                last_message_at=self.created_at
            )
            self.conversation.last_message_at = self.created_at


@receiver(post_delete, sender=Message)
def delete_attachment_file(sender, instance, **kwargs):
    """Гигиена: удалили сообщение (модерация) — удаляем и файл с диска."""
    if instance.attachment:
        instance.attachment.storage.delete(instance.attachment.name)
