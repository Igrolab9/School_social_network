# messaging/services.py
"""
Бизнес-логика сообщений (SOLID, принцип S).

View занимается только HTTP (принять запрос, показать страницу),
а ВСЕ правила «кому можно писать», «что можно отправлять» и работа
с вложениями живут здесь. Так логику легко тестировать и переиспользовать.
"""

from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404

from accounts.models import CustomUser
from communities.models import Membership
from content_moderation.models import ModerationLog
from content_moderation.validators import (
    AttachmentValidationService,
    safe_original_name,
)
from content_moderation.moderators.base import BaseTextModerator, ModerationStatus
from content_moderation.moderators.dictionary import DictionaryModerator
from .models import Conversation, Message


class ConversationService:
    """Всё про диалоги: найти, создать, проверить доступ."""

    @staticmethod
    def get_dialog(user, conv_id):
        """
        Диалог по id, но ТОЛЬКО если user — его участник.
        Чужой диалог = PermissionDenied (403), а не «ой, показался чужой чат».
        """
        conversation = get_object_or_404(Conversation, id=conv_id)
        if not conversation.participants.filter(id=user.id).exists():
            raise PermissionDenied('Доступ к этому диалогу запрещён.')
        return conversation

    @staticmethod
    def find_or_create_dialog(user, recipient):
        """Существующий диалог пары или новый. Один запрос вместо цикла."""
        existing = (
            Conversation.objects
            .filter(participants=user)
            .filter(participants=recipient)
            .first()
        )
        if existing:
            return existing
        conversation = Conversation.objects.create()
        conversation.participants.add(user, recipient)
        return conversation

    @staticmethod
    def allowed_recipients(user):
        """Списки «Педагоги» и «Одноклассники» для страницы нового сообщения."""
        teachers = CustomUser.objects.filter(role='teacher').exclude(id=user.id)

        user_community_ids = user.memberships.values_list('community_id', flat=True)
        classmates_ids = Membership.objects.filter(
            community_id__in=user_community_ids
        ).values_list('user_id', flat=True)
        classmates = (
            CustomUser.objects
            .filter(id__in=classmates_ids)
            .exclude(id=user.id)
            .distinct()
        )
        return teachers, classmates

    @staticmethod
    def can_message(user, recipient):
        """
        Кому разрешено писать: педагоги/модераторы/админы — всем,
        ученики и родители — одноклассникам (общая группа класса).
        Проверка на сервере, а не только «кого показали в списке».
        """
        if recipient.id == user.id:
            return False
        if recipient.role in ('teacher', 'moderator', 'admin'):
            return True
        return Membership.objects.filter(
            user=recipient,
            community_id__in=user.memberships.values_list('community_id', flat=True),
        ).exists()


class MessageService:
    """
    Отправка сообщений с фильтрацией текста и вложений.

    Принцип D (Dependency Inversion): сервис зависит от абстракции —
    любого объекта с методом validate(file) -> CleanedAttachment
    и check(text) -> ModerationResult.
    """

    MAX_TEXT_LENGTH = 4000

    def __init__(self, attachment_validator=None, text_moderator: BaseTextModerator = None):
        self.attachment_validator = attachment_validator or AttachmentValidationService()
        # По умолчанию используем словарный фильтр, но можно подменить на ML
        self.text_moderator = text_moderator or DictionaryModerator()

    def send_message(self, *, sender, conversation, text='', uploaded_file=None, ip_address=None):
        """
        Создаёт сообщение. Бросает:
          * PermissionDenied — отправитель не участник диалога;
          * ValidationError — пустое сообщение, длинный текст, запрещенные слова
            или файл не прошёл фильтрацию (отказ пишется в журнал модерации).
        """
        # Защита в глубину: проверяем участника ещё раз, даже если view проверила.
        if not conversation.participants.filter(id=sender.id).exists():
            raise PermissionDenied('Нельзя писать в чужой диалог.')

        text = (text or '').strip()

        # === ПРОВЕРКА ДЛИНЫ ТЕКСТА ===
        if len(text) > self.MAX_TEXT_LENGTH:
            raise ValidationError(
                f'Сообщение слишком длинное (максимум {self.MAX_TEXT_LENGTH} символов).'
            )

        # === ПРОВЕРКА ТЕКСТА НА ЗАПРЕЩЕННЫЕ СЛОВА (п. 4.2-4.5) ===
        if text:
            moderation_result = self.text_moderator.check(text)

            if moderation_result.status == ModerationStatus.BLOCK:
                # Логируем попытку обхода правил (п. 4.5 Служебной записки)
                ModerationLog.objects.create(
                    moderator=None,  # автоматическая проверка
                    action='Сообщение заблокировано автофильтром',
                    details=(
                        f'Пользователь {sender.username} (id={sender.id}, роль={sender.role}) '
                        f'пытался отправить: "{text[:200]}{"..." if len(text) > 200 else ""}"\n'
                        f'Обнаружены слова: {", ".join(moderation_result.matched_words)}\n'
                        f'Причина: {moderation_result.reason}'
                    ),
                    ip_address=ip_address,
                )
                raise ValidationError(
                    '⚠️ Сообщение содержит запрещенные слова и не может быть отправлено.\n'
                    'Пожалуйста, переформулируйте текст без оскорблений и нецензурной лексики.'
                )

            # Если статус REVIEW - сообщение отправляется, но помечается
            # для ручной проверки (реализуется на следующем этапе с ML-моделью)
        # ================================================

        # === ПРОВЕРКА НА ПУСТОЕ СООБЩЕНИЕ ===
        if not text and not uploaded_file:
            raise ValidationError('Напишите текст или прикрепите файл.')

        # === ОБРАБОТКА ВЛОЖЕНИЙ (уже реализовано ранее) ===
        cleaned = None
        if uploaded_file:
            try:
                cleaned = self.attachment_validator.validate(uploaded_file)
            except ValidationError as exc:
                self._log_rejection(sender, uploaded_file, exc, ip_address)
                raise

        # === СОЗДАНИЕ СООБЩЕНИЯ ===
        message = Message(
            conversation=conversation,
            sender=sender,
            content=text,
        )
        if cleaned:
            # Имя на диске сгенерирует attachment_upload_to (uuid),
            # исходное имя храним отдельно — только для показа.
            message.attachment.save(f'upload.{cleaned.extension}', cleaned.file, save=False)
            message.attachment_original_name = cleaned.original_name
            message.attachment_kind = cleaned.kind
            message.attachment_size = cleaned.size
        message.save()

        return message

    @staticmethod
    def _log_rejection(sender, uploaded_file, exc, ip_address):
        """Все отказы фильтрации вложений — в журнал модерации (п. 4.5)."""
        ModerationLog.objects.create(
            moderator=None,  # автоматическая проверка, не человек
            action='Вложение отклонено автофильтром',
            details=(
                    f'Пользователь {sender.username} (id={sender.id}) '
                    f'пытался отправить «{safe_original_name(uploaded_file.name)}»: '
                    + ' '.join(exc.messages)
            ),
            ip_address=ip_address,
        )