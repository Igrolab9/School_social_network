from django.shortcuts import render, redirect
from django.contrib import messages
from django.views import View
from .forms import RegisterForm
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
                return redirect('admin:index')  # Временно редиректим в админку
            except ValueError as e:
                messages.error(request, str(e))

        return render(request, self.template_name, {'form': form})