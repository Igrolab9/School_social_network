from django.shortcuts import render, redirect, get_object_or_404
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from accounts.models import CustomUser
from communities.models import Membership  # Импорт модели участия
from .models import Conversation, Message


class InboxView(LoginRequiredMixin, View):
    """Список диалогов (Входящие)."""

    def get(self, request):
        conversations = Conversation.objects.filter(participants=request.user).order_by('-last_message_at')
        return render(request, 'messaging/inbox.html', {'conversations': conversations})


class NewMessageView(LoginRequiredMixin, View):
    """Страница создания нового сообщения."""

    def get(self, request):
        # 1. Педагоги (все учителя школы)
        teachers = CustomUser.objects.filter(role='teacher')

        # 2. Одноклассники
        user_community_ids = request.user.memberships.values_list('community_id', flat=True)
        classmates_ids = Membership.objects.filter(community_id__in=user_community_ids).values_list('user_id',
                                                                                                    flat=True)
        classmates = CustomUser.objects.filter(id__in=classmates_ids).exclude(id=request.user.id).distinct()

        context = {
            'teachers': teachers,
            'classmates': classmates
        }
        return render(request, 'messaging/new_message.html', context)

    def post(self, request):
        recipient_id = request.POST.get('recipient_id')
        content = request.POST.get('content')

        if not recipient_id or not content:
            messages.error(request, "Выберите получателя и напишите текст.")
            return redirect('new_message')

        recipient = get_object_or_404(CustomUser, id=recipient_id)

        # Ищем существующий диалог
        existing_conv = None
        # Проходим по всем диалогам пользователя (можно оптимизировать, но для начала так)
        for conv in Conversation.objects.filter(participants=request.user):
            if conv.participants.filter(id=recipient.id).exists():
                existing_conv = conv
                break

        if existing_conv:
            conversation = existing_conv
        else:
            conversation = Conversation.objects.create()
            conversation.participants.add(request.user, recipient)

        # Создаем сообщение
        Message.objects.create(
            conversation=conversation,
            sender=request.user,
            content=content
        )

        messages.success(request, f"Сообщение для {recipient.username} отправлено!")
        return redirect('chat_room', conv_id=conversation.id)


class ChatRoomView(LoginRequiredMixin, View):
    """Страница самого диалога (переписка)."""

    def get(self, request, conv_id):
        conversation = get_object_or_404(Conversation, id=conv_id)

        # Безопасность: проверяем, что юзер участвует в этом диалоге
        if not conversation.participants.filter(id=request.user.id).exists():
            messages.error(request, "Доступ к этому диалогу запрещен.")
            return redirect('inbox')

        messages_list = conversation.messages.all().order_by('created_at')

        # Определяем собеседника (для заголовка)
        other_user = conversation.participants.exclude(id=request.user.id).first()

        return render(request, 'messaging/chat_room.html', {
            'conversation': conversation,
            'messages_list': messages_list,
            'other_user': other_user
        })

    def post(self, request, conv_id):
        conversation = get_object_or_404(Conversation, id=conv_id)
        content = request.POST.get('content')

        if content:
            Message.objects.create(
                conversation=conversation,
                sender=request.user,
                content=content
            )

        return redirect('chat_room', conv_id=conv_id)