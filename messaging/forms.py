from django import forms


class MessageForm(forms.Form):
    """
    Форма сообщения: текст, вложение или и то и другое.

    Форма проверяет только «форму» данных (пусто/не пусто, длина).
    Глубокая фильтрация файла (тип, содержимое, размер) — в сервисах
    content_moderation, чтобы не смешивать ответственность (принцип S).
    """

    content = forms.CharField(
        required=False,
        max_length=4000,
        strip=True,
    )
    attachment = forms.FileField(
        required=False,
    )

    def clean(self):
        cleaned = super().clean()
        content = cleaned.get('content') or ''
        attachment = cleaned.get('attachment')
        if not content and not attachment:
            raise forms.ValidationError('Напишите текст или прикрепите файл.')
        return cleaned
