from django.db import models
from django.conf import settings


class NewsPost(models.Model):
    """Новость в общешкольной ленте (мероприятия, объявления)."""

    class Category(models.TextChoices):
        EVENT = 'event', 'Мероприятие'
        ANNOUNCEMENT = 'announcement', 'Объявление'
        ACHIEVEMENT = 'achievement', 'Достижение'
        VACANCY = 'vacancy', 'Вакансия кружка'

    title = models.CharField(
        max_length=200,
        verbose_name='Заголовок новости'
    )
    content = models.TextField(
        verbose_name='Текст новости'
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='news_posts',
        verbose_name='Автор (Админ/Педагог)',
        limit_choices_to={'role__in': ['teacher', 'moderator', 'admin']}
    )
    category = models.CharField(
        max_length=20,
        choices=Category.choices,
        default=Category.ANNOUNCEMENT,
        verbose_name='Категория'
    )
    image = models.ImageField(
        upload_to='news/',
        blank=True,
        null=True,
        verbose_name='Изображение новости'
    )

    # Для закрепленных новостей (важные объявления)
    is_pinned = models.BooleanField(
        default=False,
        verbose_name='Закреплено'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата публикации'
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Дата редактирования'
    )

    class Meta:
        verbose_name = 'Новость школы'
        verbose_name_plural = 'Новости школы'
        ordering = ['-is_pinned', '-created_at']  # Закрепленные сверху

    def __str__(self):
        return self.title