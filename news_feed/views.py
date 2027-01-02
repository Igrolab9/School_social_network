from django.shortcuts import render, redirect
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, TemplateView
from django.contrib import messages
from .models import NewsPost, BeforeAfterPhoto
from pet_system.models import QuestCode, UserQuestProgress, ClassCleanlinessRating, PetState
from communities.models import Community


class HomeView(LoginRequiredMixin, ListView):
    """Главная страница - Единая лента событий (п. 3.1)."""
    model = NewsPost
    template_name = 'news_feed/home.html'
    context_object_name = 'news_list'
    paginate_by = 10

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Добавляем виджеты на главную
        context['pet_state'] = PetState.load()
        context['top_clean_classes'] = ClassCleanlinessRating.objects.all()[:3]  # Топ-3 чистых класса
        context['recent_photos'] = BeforeAfterPhoto.objects.all()[:2]  # Последние фото истории
        return context


class HistoryView(LoginRequiredMixin, ListView):
    """Страница Было -> Стало."""
    model = BeforeAfterPhoto
    template_name = 'news_feed/history.html'
    context_object_name = 'photos'


def scan_quest_code(request):
    """Обработка сканирования QR кода (п. 6.2)."""
    if request.method == 'POST':
        code = request.POST.get('code', '').strip().upper()
        try:
            quest = QuestCode.objects.get(code=code, is_active=True)

            # Проверяем, не сканировал ли уже
            if UserQuestProgress.objects.filter(user=request.user, quest_code=quest).exists():
                messages.info(request, f'Вы уже посещали локацию "{quest.location_name}"!')
            else:
                # Начисляем награду
                UserQuestProgress.objects.create(user=request.user, quest_code=quest)

                # Увеличиваем очки питомца школы
                pet = PetState.load()
                pet.cleanliness_level = min(100, pet.cleanliness_level + 1)  # +1% к чистоте за квест
                pet.save()

                messages.success(request,
                                 f'🎉 Найдена локация: {quest.location_name}! +{quest.reward_points} очков кармы.')
                return redirect('home')

        except QuestCode.DoesNotExist:
            messages.error(request, 'Неверный код или метка не активна.')

    return redirect('home')