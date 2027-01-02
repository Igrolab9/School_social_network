from django.shortcuts import render, redirect
from django.contrib import messages
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import DetailView, UpdateView
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.urls import reverse_lazy

from .forms import RegisterForm, LoginForm, ProfileEditForm
from .services import RegistrationService
from .models import CustomUser
from django.conf import settings

class RegisterView(View):
    """Представление регистрации."""
    template_name = 'accounts/register.html'

    def get(self, request):
        form = RegisterForm()
        return render(request, self.template_name, {'form': form})

    def post(self, request):
        form = RegisterForm(request.POST)
        if form.is_valid():
            try:
                user = RegistrationService.register_user(
                    username=form.cleaned_data['username'],
                    password=form.cleaned_data['password'],
                    invite_code_str=form.cleaned_data['invite_code']
                )
                messages.success(request, f'Успешная регистрация! Вы добавлены в класс.')
                return redirect('login')
            except ValueError as e:
                messages.error(request, str(e))
        return render(request, self.template_name, {'form': form})


class LoginView(View):
    """Страница входа."""
    template_name = 'accounts/login.html'

    def get(self, request):
        if request.user.is_authenticated:
            return redirect('my_profile')
        form = LoginForm()
        return render(request, self.template_name, {'form': form})

    def post(self, request):
        form = LoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            user = authenticate(request, username=username, password=password)
            if user is not None:
                auth_login(request, user)
                return redirect('my_profile')
            else:
                messages.error(request, 'Неверный логин или пароль.')
        return render(request, self.template_name, {'form': form})


class LogoutView(View):
    """Выход из системы."""

    def get(self, request):
        auth_logout(request)
        return redirect('home')


class ProfileView(LoginRequiredMixin, DetailView):
    """Главная страница профиля пользователя."""
    model = CustomUser
    template_name = 'accounts/profile.html'
    context_object_name = 'profile_user'

    def get_object(self, queryset=None):
        """Если URL без pk - показываем свой профиль."""
        if 'pk' not in self.kwargs:
            return self.request.user
        return super().get_object(queryset)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.get_object()

        # Данные профиля
        context['profile_data'] = user.get_profile_data()

        # Мои новости (пока заглушка)
        context['my_news_count'] = 0

        # Мои друзья (пока заглушка)
        context['friends_count'] = 0

        # Мои группы
        from communities.models import Community, Membership
        memberships = Membership.objects.filter(user=user).select_related('community')
        context['my_groups'] = [m.community for m in memberships[:5]]
        context['groups_count'] = memberships.count()

        # Мои фото (пока заглушка)
        context['photos_count'] = 0

        # Мои питомцы - используем PetState (глобальный питомец школы)
        from pet_system.models import PetState
        context['school_pet'] = PetState.load()
        context['pets_count'] = 1 if context['school_pet'] else 0

        # Мои игры (пока заглушка)
        context['games_count'] = 0

        # Непрочитанные сообщения - ИСПРАВЛЕНО: используем status вместо is_read
        from messaging.models import Message
        unread_count = Message.objects.filter(
            conversation__participants=user,
            status='sent'  # Сообщения со статусом 'sent' считаются непрочитанными
        ).exclude(sender=user).count()
        context['unread_messages'] = unread_count

        # Достижения пользователя
        from achievements.models import Achievement
        context['achievements_count'] = Achievement.objects.filter(user=user).count()
        context['recent_achievements'] = Achievement.objects.filter(user=user)[:3]

        return context


class ProfileEditView(LoginRequiredMixin, UpdateView):
    """Редактирование профиля."""
    model = CustomUser
    form_class = ProfileEditForm
    template_name = 'accounts/profile_edit.html'
    success_url = reverse_lazy('my_profile')

    def get_object(self, queryset=None):
        return self.request.user

    def form_valid(self, form):
        messages.success(self.request, 'Профиль успешно обновлён!')
        return super().form_valid(form)


class LoginView(View):
    """Страница входа."""
    template_name = 'accounts/login.html'

    def get(self, request):
        if request.user.is_authenticated:
            return redirect('my_profile')
        form = LoginForm()
        return render(request, self.template_name, {'form': form})

    def post(self, request):
        # Передаем request в форму - это ВАЖНО для AuthenticationForm
        form = LoginForm(request, data=request.POST)

        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')

            # Аутентификация
            user = authenticate(request, username=username, password=password)

            if user is not None:
                auth_login(request, user)
                print(f"Успешный вход пользователя: {username}")  # Для отладки в консоли
                return redirect('my_profile')
            else:
                # Если authenticate вернул None
                messages.error(request, 'Неверный логин или пароль (authenticate failed).')
        else:
            # Если форма не валидна (например, пустые поля)
            print("Форма не валидна:", form.errors)  # Выведет ошибку в консоль сервера
            messages.error(request, 'Ошибка в данных формы.')

        return render(request, self.template_name, {'form': form})