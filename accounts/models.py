from django.contrib.auth.models import AbstractUser
from django.db import models
from django.conf import settings
import secrets
import string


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

    # НОВОЕ ПОЛЕ - Дата рождения
    date_of_birth = models.DateField(
        null=True,
        blank=True,
        verbose_name='Дата рождения'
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

    def get_profile_data(self):
        """Возвращает данные для страницы профиля."""
        return {
            'full_name': self.get_full_name() or self.username,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'date_of_birth': self.date_of_birth,
            'bio': self.bio,
            'avatar_url': self.avatar.url if self.avatar else None,
            'role': self.get_role_display(),
            'role_code': self.role,
            'created_at': self.created_at,
        }


class InviteCode(models.Model):
    """Инвайт-код для регистрации в конкретном классе."""

    code = models.CharField(
        max_length=32,
        unique=True,
        blank=True,
        verbose_name='Код приглашения'
    )

    community = models.ForeignKey(
        'communities.Community',
        on_delete=models.CASCADE,
        related_name='invite_codes',
        verbose_name='Класс (Группа)'
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_invites',
        verbose_name='Кем создан (Кл.рук)'
    )

    role_to_assign = models.CharField(
        max_length=20,
        choices=[('student', 'Ученик'), ('parent', 'Родитель')],
        default='student',
        verbose_name='Роль для нового пользователя'
    )

    is_active = models.BooleanField(default=True, verbose_name='Активен')
    created_at = models.DateTimeField(auto_now_add=True)
    valid_until = models.DateTimeField(null=True, blank=True, verbose_name='Действителен до')

    class Meta:
        verbose_name = 'Инвайт-код'
        verbose_name_plural = 'Инвайт-коды'

    def __str__(self):
        return f"{self.code} -> {self.community.name}"

    @staticmethod
    def generate_code():
        """Генерация безопасного случайного кода."""
        characters = string.ascii_letters + string.digits
        return ''.join(secrets.choice(characters) for _ in range(16))

    def save(self, *args, **kwargs):
        if not self.code:
            self.code = self.generate_code()
        super().save(*args, **kwargs)