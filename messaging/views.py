import mimetypes
import os

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import FileResponse, Http404
from django.shortcuts import redirect, render
from django.views import View

from accounts.models import CustomUser
from .forms import MessageForm
from .models import Conversation, Message
from .services import ConversationService, MessageService


class InboxView(LoginRequiredMixin, View):
    """Список диалогов (Входящие)."""

    def get(self, request):
        conversations = (
            Conversation.objects
            .filter(participants=request.user)
            .prefetch_related('participants', 'messages')
            .order_by('-last_message_at')
        )
        return render(request, 'messaging/inbox.html', {'conversations': conversations})


class NewMessageView(LoginRequiredMixin, View):
    """Страница создания нового сообщения (получатель + текст + вложение)."""

    def get(self, request):
        teachers, classmates = ConversationService.allowed_recipients(request.user)
        return render(request, 'messaging/new_message.html', {
            'teachers': teachers,
            'classmates': classmates,
            'form': MessageForm(),
        })

    def post(self, request):
        recipient_id = request.POST.get('recipient_id')
        if not recipient_id:
            messages.error(request, 'Выберите получателя.')
            return redirect('new_message')

        try:
            recipient = CustomUser.objects.get(id=recipient_id)
        except (CustomUser.DoesNotExist, ValueError):
            messages.error(request, 'Получатель не найден.')
            return redirect('new_message')

        # SECURITY: проверяем на сервере, что этому человеку вообще можно писать
        # (раньше можно было подставить любой recipient_id вручную).
        if not ConversationService.can_message(request.user, recipient):
            messages.error(request, 'Писать можно только одноклассникам и педагогам школы.')
            return redirect('new_message')

        form = MessageForm(request.POST, request.FILES)
        if not form.is_valid():
            for error in form.non_field_errors():
                messages.error(request, error)
            return redirect('new_message')

        try:
            conversation = ConversationService.find_or_create_dialog(request.user, recipient)
            MessageService().send_message(
                sender=request.user,
                conversation=conversation,
                text=form.cleaned_data['content'],
                uploaded_file=form.cleaned_data.get('attachment'),
                ip_address=request.META.get('REMOTE_ADDR'),
            )
        except ValidationError as exc:
            for error in exc.messages:
                messages.error(request, error)
            return redirect('new_message')

        messages.success(request, f'Сообщение для {recipient.username} отправлено!')
        return redirect('chat_room', conv_id=conversation.id)


class ChatRoomView(LoginRequiredMixin, View):
    """Страница диалога (переписка) и отправка сообщений в него."""

    def get(self, request, conv_id):
        try:
            conversation = ConversationService.get_dialog(request.user, conv_id)
        except PermissionDenied:
            messages.error(request, 'Доступ к этому диалогу запрещён.')
            return redirect('inbox')

        messages_list = conversation.messages.select_related('sender').order_by('created_at')
        other_user = conversation.participants.exclude(id=request.user.id).first()

        return render(request, 'messaging/chat_room.html', {
            'conversation': conversation,
            'messages_list': messages_list,
            'other_user': other_user,
            'form': MessageForm(),
        })

    def post(self, request, conv_id):
        # SECURITY: раньше POST вообще не проверял участника диалога —
        # любой залогиненный мог писать в чужой чат. Теперь проверка есть.
        try:
            conversation = ConversationService.get_dialog(request.user, conv_id)
        except PermissionDenied:
            messages.error(request, 'Доступ к этому диалогу запрещён.')
            return redirect('inbox')

        form = MessageForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                MessageService().send_message(
                    sender=request.user,
                    conversation=conversation,
                    text=form.cleaned_data['content'],
                    uploaded_file=form.cleaned_data.get('attachment'),
                    ip_address=request.META.get('REMOTE_ADDR'),
                )
            except ValidationError as exc:
                for error in exc.messages:
                    messages.error(request, error)
        else:
            for error in form.non_field_errors():
                messages.error(request, error)

        return redirect('chat_room', conv_id=conv_id)


class MessageAttachmentView(LoginRequiredMixin, View):
    """
    Единственная дверь к вложениям сообщений.

    Файлы лежат в приватном хранилище (не под /media/), поэтому скачать
    их можно ТОЛЬКО здесь. Доступ: участники диалога + модераторы/админы
    (по правилам платформы). Посторонним — 404, чтобы даже существование
    файла не раскрывать.

    Картинки отдаём inline (они перекодированы и безопасны),
    документы — строго как скачивание (Content-Disposition: attachment),
    чтобы браузер ничего не «исполнил».
    """

    def get(self, request, message_id):
        message = (
            Message.objects
            .select_related('conversation')
            .filter(id=message_id)
            .first()
        )
        if message is None:
            raise Http404('Сообщение не найдено.')

        is_participant = message.conversation.participants.filter(id=request.user.id).exists()
        is_moderator = request.user.role in ('moderator', 'admin') or request.user.is_superuser
        if not (is_participant or is_moderator):
            raise Http404('Файл не найден.')

        if not message.attachment or message.status == Message.MessageStatus.BLOCKED:
            raise Http404('Файл не найден.')

        storage = message.attachment.storage
        if not storage.exists(message.attachment.name):
            raise Http404('Файл не найден.')

        # Content-Type определяем по РЕАЛЬНОМУ имени в хранилище (uuid.jpg),
        # а не по пользовательскому имени файла.
        content_type, _ = mimetypes.guess_type(message.attachment.name)
        content_type = content_type or 'application/octet-stream'

        file_handle = storage.open(message.attachment.name, 'rb')
        if message.attachment_kind == Message.AttachmentKind.IMAGE:
            response = FileResponse(file_handle, content_type=content_type)
        else:
            download_name = message.attachment_original_name or os.path.basename(message.attachment.name)
            response = FileResponse(
                file_handle,
                as_attachment=True,
                filename=download_name,
                content_type=content_type,
            )

        response['Cache-Control'] = 'private, no-store'
        response['X-Content-Type-Options'] = 'nosniff'
        return response
