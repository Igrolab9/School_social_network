from django.contrib.auth.models import AbstractUser
from django.db import models


class CustomUser(AbstractUser):
    """Кастомная модель пользователя школьной соцсети."""

    class Role(models.TextChoices):
        STUDENT = 'student', 'Ученик'
        PARENT = 'parent', 'Родитель'
        TEACHER = 'teacher', 'Педагог'
        MODERATOR = 'moderator', 'Модератор'
        ADMIN = 'admin', 'Администратор'

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.STUDENT,
        verbose_name='Роль'
    )
    avatar = models.ImageField(
        upload_to='avatars/',
        blank=True,
        null=True,
        verbose_name='Аватар'
    )
    bio = models.TextField(
        blank=True,
        max_length=500,
        verbose_name='О себе'
    )
    invite_code_used = models.CharField(
        max_length=50,
        blank=True,
        verbose_name='Использованный инвайт-код'
    )
    is_verified = models.BooleanField(
        default=False,
        verbose_name='Аккаунт подтверждён'
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата регистрации'
    )

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"