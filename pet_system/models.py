from django.db import models
from django.conf import settings


class SchoolZone(models.Model):
    """Зона школы для мониторинга чистоты (туалеты, рекреации, столовая)."""

    name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name='Название зоны'
    )
    is_active = models.BooleanField(default=True, verbose_name='Активна')

    class Meta:
        verbose_name = 'Зона школы'
        verbose_name_plural = 'Зоны школы'

    def __str__(self):
        return self.name


class CleanlinessScore(models.Model):
    """Оценка чистоты зоны (влияет на состояние питомца)."""

    zone = models.ForeignKey(
        SchoolZone,
        on_delete=models.CASCADE,
        related_name='scores',
        verbose_name='Зона'
    )
    score = models.IntegerField(
        verbose_name='Оценка (1-10)',
        help_text='1 - грязно, 10 - идеально'
    )
    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='Кто оценил (Модератор/Завхоз)'
    )
    photo_proof = models.ImageField(
        upload_to='cleanliness/',
        blank=True,
        null=True,
        verbose_name='Фото подтверждение'
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата оценки'
    )

    class Meta:
        verbose_name = 'Оценка чистоты'
        verbose_name_plural = 'Оценки чистоты'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.zone.name}: {self.score}/10"


class PetState(models.Model):
    """Глобальное состояние питомца школы (Singleton - одна запись на всю школу)."""

    class Mood(models.TextChoices):
        HAPPY = 'happy', 'Счастлив'
        NEUTRAL = 'neutral', 'Спокоен'
        SAD = 'sad', 'Грустит'
        SICK = 'sick', 'Болеет'

    # Singleton pattern implementation in save()
    name = models.CharField(max_length=50, default='Девятка', verbose_name='Имя питомца')
    mood = models.CharField(
        max_length=20,
        choices=Mood.choices,
        default=Mood.NEUTRAL,
        verbose_name='Настроение'
    )
    cleanliness_level = models.IntegerField(
        default=5,
        verbose_name='Уровень чистоты (0-100)'
    )
    last_updated = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Состояние питомца'
        verbose_name_plural = 'Состояние питомца'

    def save(self, *args, **kwargs):
        # Гарантируем, что запись только одна (ID=1)
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, created = cls.objects.get_or_create(pk=1)
        return obj

    def __str__(self):
        return f"{self.name} ({self.get_mood_display()})"


class ClassCleanlinessRating(models.Model):
    """Рейтинг чистоты классов (п. 6.1)."""
    community = models.OneToOneField('communities.Community', on_delete=models.CASCADE,
                                     related_name='cleanliness_rating')
    score = models.IntegerField(default=100, verbose_name='Очки чистоты')
    last_checked = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Рейтинг чистоты класса'
        verbose_name_plural = 'Рейтинги чистоты'
        ordering = ['-score']

    def __str__(self):
        return f"{self.community.name}: {self.score} очков"


class QuestCode(models.Model):
    """Коды для квеста Собери радугу (п. 6.2)."""
    code = models.CharField(max_length=10, unique=True, verbose_name='Код с QR/NFC')
    location_name = models.CharField(max_length=100, verbose_name='Локация (Музей, Зал...)')
    reward_points = models.IntegerField(default=10, verbose_name='Награда (очки)')
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Код квеста'
        verbose_name_plural = 'Коды квеста'

    def __str__(self):
        return f"{self.location_name} ({self.code})"


class UserQuestProgress(models.Model):
    """Прогресс ученика в квесте."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='quest_progress')
    quest_code = models.ForeignKey(QuestCode, on_delete=models.CASCADE)
    scanned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'quest_code')  # Один код один раз
        verbose_name = 'Прогресс квеста'