from django import forms
from django.contrib.auth.forms import AuthenticationForm
from .models import CustomUser, InviteCode


class RegisterForm(forms.Form):
    """Форма регистрации по инвайт-коду."""
    username = forms.CharField(
        max_length=150,
        label='Логин',
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'Придумайте логин'
        })
    )
    password = forms.CharField(
        label='Пароль',
        widget=forms.PasswordInput(attrs={
            'class': 'form-input',
            'placeholder': 'Придумайте пароль'
        })
    )
    invite_code = forms.CharField(
        max_length=32,
        label='Код приглашения',
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'Введите код от классного руководителя'
        })
    )


class LoginForm(AuthenticationForm):
    """Простая форма входа."""
    username = forms.CharField(
        label='Логин',
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'Ваш логин',
            'autofocus': True
        })
    )
    password = forms.CharField(
        label='Пароль',
        widget=forms.PasswordInput(attrs={
            'class': 'form-input',
            'placeholder': 'Ваш пароль'
        })
    )


class ProfileEditForm(forms.ModelForm):
    """Форма редактирования профиля."""

    class Meta:
        model = CustomUser
        fields = ['first_name', 'last_name', 'date_of_birth', 'bio', 'avatar']
        widgets = {
            'first_name': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'Имя'
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'Фамилия'
            }),
            'date_of_birth': forms.DateInput(attrs={
                'class': 'form-input',
                'type': 'date'
            }),
            'bio': forms.Textarea(attrs={
                'class': 'form-input',
                'rows': 4,
                'placeholder': 'Расскажите о себе (максимум 500 символов)'
            }),
            'avatar': forms.FileInput(attrs={
                'class': 'form-input',
                'accept': 'image/*'
            }),
        }
        labels = {
            'first_name': 'Имя',
            'last_name': 'Фамилия',
            'date_of_birth': 'Дата рождения',
            'bio': 'О себе',
            'avatar': 'Фото профиля',
        }

    def clean_avatar(self):
        avatar = self.cleaned_data.get('avatar')
        if avatar:
            # Ограничение размера 5MB (пункт 4.2 документа)
            if avatar.size > 5 * 1024 * 1024:
                raise forms.ValidationError('Размер изображения не должен превышать 5 МБ')

            # Проверка типа файла
            if not avatar.content_type.startswith('image/'):
                raise forms.ValidationError('Загружать можно только изображения')

        return avatar