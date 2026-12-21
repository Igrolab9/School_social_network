from django.shortcuts import render, redirect
from django.contrib import messages
from django.views import View
from .forms import RegisterForm, LoginForm
from .services import RegistrationService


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
                # Используем наш сервис вместо прямого сохранения формы
                user = RegistrationService.register_user(
                    username=form.cleaned_data['username'],
                    password=form.cleaned_data['password'],
                    invite_code_str=form.cleaned_data['invite_code']
                )
                messages.success(request, f'Успешная регистрация! Вы добавлены в класс.')
                # TODO: Здесь потом сделаем редирект на логин
                return redirect('home')  # Временно редиректим в админку
            except ValueError as e:
                messages.error(request, str(e))

        return render(request, self.template_name, {'form': form})


from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout  # Обновите импорты


class LoginView(View):
    """Страница входа."""
    template_name = 'accounts/login.html'

    def get(self, request):
        if request.user.is_authenticated:
            return redirect('home')
        form = LoginForm()
        return render(request, self.template_name, {'form': form})

    def post(self, request):
        form = LoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']

            # Проверка пользователя через стандартный бэкенд Django
            user = authenticate(request, username=username, password=password)

            if user is not None:
                auth_login(request, user)
                return redirect('home')
            else:
                messages.error(request, 'Неверный логин или пароль.')

        return render(request, self.template_name, {'form': form})


class LogoutView(View):
    """Выход из системы."""

    def get(self, request):
        auth_logout(request)
        return redirect('home')