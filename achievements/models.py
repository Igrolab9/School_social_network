from django.db import models
from django.conf import settings


class Achievement(models.Model):
    """Достижение пользователя (грамота, волонтёрство, проект)."""

    class AchievementType(models.TextChoices):
        CERTIFICATE = 'certificate', 'Грамота'
        VOLUNTEER = 'volunteer', 'Волонтёрство'
        PROJECT = 'project', 'Проект'
        COMPETITION = 'competition', 'Конкурс'
        SPORT = 'sport', 'Спорт'
        OTHER = 'other', 'Другое'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='achievements',
        verbose_name='Пользователь'
    )

    title = models.CharField(
        max_length=200,
        verbose_name='Название достижения'
    )

    description = models.TextField(
        blank=True,
        verbose_name='Описание'
    )

    achievement_type = models.CharField(
        max_length=20,
        choices=AchievementType.choices,
        default=AchievementType.OTHER,
        verbose_name='Тип'
    )

    image = models.ImageField(
        upload_to='achievements/',
        blank=True,
        null=True,
        verbose_name='Изображение (скан грамоты)'
    )

    date_received = models.DateField(
        verbose_name='Дата получения'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата добавления'
    )

    class Meta:
        verbose_name = 'Достижение'
        verbose_name_plural = 'Достижения'
        ordering = ['-date_received']

    def __str__(self):
        return f"{self.title} ({self.user.username})"


class Gratitude(models.Model):
    """Стена благодарностей."""

    from_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='gratitudes_sent',
        verbose_name='Кто благодарит'
    )

    to_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='gratitudes_received',
        verbose_name='Кому благодарность'
    )

    message = models.TextField(
        max_length=500,
        verbose_name='Текст благодарности'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата'
    )

    is_public = models.BooleanField(
        default=True,
        verbose_name='Публичная'
    )

    class Meta:
        verbose_name = 'Благодарность'
        verbose_name_plural = 'Благодарности'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.from_user.username} → {self.to_user.username}"


class ProblemReport(models.Model):
    """Сообщение о проблеме (сломано, грязно, засор)."""

    class ProblemType(models.TextChoices):
        BROKEN = 'broken', 'Сломано'
        DIRTY = 'dirty', 'Грязно'
        CLOGGED = 'clogged', 'Засор'
        OTHER = 'other', 'Другое'

    class Status(models.TextChoices):
        NEW = 'new', 'Новое'
        IN_PROGRESS = 'in_progress', 'В работе'
        RESOLVED = 'resolved', 'Решено'
        REJECTED = 'rejected', 'Отклонено'

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='problem_reports',
        verbose_name='Кто сообщил'
    )

    problem_type = models.CharField(
        max_length=20,
        choices=ProblemType.choices,
        verbose_name='Тип проблемы'
    )

    location = models.CharField(
        max_length=200,
        verbose_name='Место (кабинет, этаж, зона)'
    )

    description = models.TextField(
        verbose_name='Описание проблемы'
    )

    photo = models.ImageField(
        upload_to='problems/',
        blank=True,
        null=True,
        verbose_name='Фото проблемы'
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.NEW,
        verbose_name='Статус'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата создания'
    )

    resolved_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Дата решения'
    )

    moderator_comment = models.TextField(
        blank=True,
        verbose_name='Комментарий модератора'
    )

    class Meta:
        verbose_name = 'Сообщение о проблеме'
        verbose_name_plural = 'Сообщения о проблемах'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.get_problem_type_display()} - {self.location}"


class ContentReport(models.Model):
    """Жалоба на контент (пост, комментарий, сообщение)."""

    class ContentType(models.TextChoices):
        POST = 'post', 'Пост'
        COMMENT = 'comment', 'Комментарий'
        MESSAGE = 'message', 'Сообщение'
        PROFILE = 'profile', 'Профиль'

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='content_reports',
        verbose_name='Кто пожаловался'
    )

    content_type = models.CharField(
        max_length=20,
        choices=ContentType.choices,
        verbose_name='Тип контента'
    )

    object_id = models.PositiveIntegerField(
        verbose_name='ID объекта'
    )

    reason = models.TextField(
        verbose_name='Причина жалобы'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата жалобы'
    )

    is_reviewed = models.BooleanField(
        default=False,
        verbose_name='Рассмотрена'
    )

    class Meta:
        verbose_name = 'Жалоба на контент'
        verbose_name_plural = 'Жалобы на контент'
        ordering = ['-created_at']

    def __str__(self):
        return f"Жалоба на {self.get_content_type_display()} #{self.object_id}"


from django.db import models

# Create your models here.
