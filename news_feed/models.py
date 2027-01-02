from django.db import models
from django.conf import settings


class NewsPost(models.Model):
    """Единая лента событий (п. 3.1)."""

    class Category(models.TextChoices):
        ANNOUNCEMENT = 'announcement', '📢 Объявление'
        CANTEEN = 'canteen', '🍽 Меню столовой'
        EVENT = 'event', '🎉 Мероприятие'
        COUNCIL = 'council', '🗳 Совет обучающихся'

    title = models.CharField(max_length=200, verbose_name='Заголовок')
    content = models.TextField(verbose_name='Текст новости')
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.ANNOUNCEMENT)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, verbose_name='Автор')
    image = models.ImageField(upload_to='news/', blank=True, null=True, verbose_name='Картинка')
    created_at = models.DateTimeField(auto_now_add=True)
    is_pinned = models.BooleanField(default=False, verbose_name='Закреплено')

    class Meta:
        verbose_name = 'Новость ленты'
        verbose_name_plural = 'Лента событий'
        ordering = ['-is_pinned', '-created_at']

    def __str__(self):
        return self.title


class BeforeAfterPhoto(models.Model):
    """Фотографии Было -> Стало (п. 6.4)."""
    location = models.CharField(max_length=100, verbose_name='Место (например: Каб. 305)')
    photo_before = models.ImageField(upload_to='history/before/', verbose_name='Фото ДО')
    photo_after = models.ImageField(upload_to='history/after/', verbose_name='Фото ПОСЛЕ')
    description = models.TextField(blank=True, verbose_name='История места')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Фото (Было/Стало)'
        verbose_name_plural = 'История ремонта'

    def __str__(self):
        return f"{self.location}: Было -> Стало"