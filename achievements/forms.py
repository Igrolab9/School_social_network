from django import forms
from .models import Achievement, ProblemReport, Gratitude, ContentReport
from accounts.models import CustomUser


class AchievementForm(forms.ModelForm):
    class Meta:
        model = Achievement
        fields = ['title', 'description', 'achievement_type', 'image', 'date_received']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Например: Грамота за олимпиаду'}),
            'description': forms.Textarea(attrs={'class': 'form-input', 'rows': 3}),
            'achievement_type': forms.Select(attrs={'class': 'form-input'}),
            'date_received': forms.DateInput(attrs={'class': 'form-input', 'type': 'date'}),
            'image': forms.FileInput(attrs={'class': 'form-input'}),
        }
        labels = {
            'title': 'Название',
            'description': 'Описание',
            'achievement_type': 'Тип',
            'date_received': 'Дата получения',
            'image': 'Фото/Скан',
        }


class ProblemReportForm(forms.ModelForm):
    class Meta:
        model = ProblemReport
        fields = ['problem_type', 'location', 'description', 'photo']
        widgets = {
            'problem_type': forms.Select(attrs={'class': 'form-input'}),
            'location': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Кабинет 305, 2 этаж, туалет...'}),
            'description': forms.Textarea(attrs={'class': 'form-input', 'rows': 4}),
            'photo': forms.FileInput(attrs={'class': 'form-input'}),
        }
        labels = {
            'problem_type': 'Что случилось?',
            'location': 'Где?',
            'description': 'Подробности',
            'photo': 'Фото (если есть)',
        }


class GratitudeForm(forms.ModelForm):
    to_user = forms.ModelChoiceField(
        queryset=CustomUser.objects.all(),
        label='Кому благодарим?',
        widget=forms.Select(attrs={'class': 'form-input'})
    )

    class Meta:
        model = Gratitude
        fields = ['to_user', 'message']
        widgets = {
            'message': forms.Textarea(attrs={'class': 'form-input', 'rows': 4, 'placeholder': 'Спасибо за...'}),
        }


class ContentReportForm(forms.ModelForm):
    class Meta:
        model = ContentReport
        fields = ['content_type', 'object_id', 'reason']
        widgets = {
            'content_type': forms.HiddenInput(),
            'object_id': forms.HiddenInput(),
            'reason': forms.Textarea(attrs={'class': 'form-input', 'rows': 3, 'placeholder': 'Причина жалобы...'}),
        }