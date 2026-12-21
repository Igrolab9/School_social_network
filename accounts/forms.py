from django import forms
from .models import CustomUser


class RegisterForm(forms.Form):
    """Форма регистрации по инвайт-коду."""

    username = forms.CharField(
        label='Логин (ФамилияИмя)',
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'ИвановИван'})
    )
    password = forms.CharField(
        label='Пароль',
        widget=forms.PasswordInput(attrs={'class': 'form-control'})
    )
    password_confirm = forms.CharField(
        label='Подтверждение пароля',
        widget=forms.PasswordInput(attrs={'class': 'form-control'})
    )
    invite_code = forms.CharField(
        label='Инвайт-код класса',
        max_length=32,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Введите код от классного руководителя'})
    )

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        password_confirm = cleaned_data.get("password_confirm")

        if password and password_confirm and password != password_confirm:
            raise forms.ValidationError("Пароли не совпадают!")

        return cleaned_data

class LoginForm(forms.Form):
    """Форма входа в систему."""
    username = forms.CharField(
        label='Логин',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ваш логин'})
    )
    password = forms.CharField(
        label='Пароль',
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Ваш пароль'})
    )