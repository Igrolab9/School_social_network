from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError


class Community(models.Model):
    """Группа класса (например, 5-В, 11-А)."""

    name = models.CharField(
        max_length=50,
        unique=True,
        verbose_name='Название класса',
        help_text='Например: 5-В, 11-А'
    )
    description = models.TextField(
        blank=True,
        verbose_name='Описание класса'
    )
    avatar = models.ImageField(
        upload_to='community_avatars/',
        blank=True,
        null=True,
        verbose_name='Аватар класса'
    )

    # Связь с классным руководителем (один ко многим)
    head_teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='led_communities',
        verbose_name='Классный руководитель',
        limit_choices_to={'role': 'teacher'}
    )

    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    is_active = models.BooleanField(default=True, verbose_name='Активен')

    class Meta:
        verbose_name = 'Группа класса'
        verbose_name_plural = 'Группы классов'
        ordering = ['name']

    def __str__(self):
        return self.name


class Membership(models.Model):
    """Участие пользователя в группе класса."""

    class MemberRole(models.TextChoices):
        STUDENT = 'student', 'Ученик'
        PARENT = 'parent', 'Родитель'
        TEACHER = 'teacher', 'Классный руководитель'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='memberships',
        verbose_name='Пользователь'
    )
    community = models.ForeignKey(
        Community,
        on_delete=models.CASCADE,
        related_name='memberships',
        verbose_name='Группа класса'
    )
    role_in_community = models.CharField(
        max_length=20,
        choices=MemberRole.choices,
        default=MemberRole.STUDENT,
        verbose_name='Роль в группе'
    )
    joined_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата вступления'
    )

    # Связь для родителей: если роль Parent, можно указать, чей это родитель
    child = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='parents',
        verbose_name='Ребёнок (для родителей)',
        limit_choices_to={'role': 'student'}
    )

    class Meta:
        verbose_name = 'Участник группы'
        verbose_name_plural = 'Участники групп'
        # Один пользователь может быть в группе только один раз
        unique_together = ('user', 'community')
        ordering = ['-joined_at']

    def __str__(self):
        return f"{self.user.username} в {self.community.name} ({self.get_role_in_community_display()})"


class Post(models.Model):
    """Пост в группе класса. Писать могут Ученики и Классные руководители."""

    community = models.ForeignKey(
        Community,
        on_delete=models.CASCADE,
        related_name='posts',
        verbose_name='Группа'
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='community_posts',
        verbose_name='Автор'
    )
    content = models.TextField(
        verbose_name='Текст поста'
    )
    image = models.ImageField(
        upload_to='posts/',
        blank=True,
        null=True,
        verbose_name='Изображение'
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
        verbose_name = 'Пост в группе'
        verbose_name_plural = 'Посты в группах'
        ordering = ['-created_at']

    def __str__(self):
        return f"Пост в {self.community.name} от {self.author.username}"

    def clean(self):
        """
        Проверка прав: писать могут Ученики и Учителя. Родители - нет.
        Реализация принципа безопасности на уровне модели.
        """
        # Получаем роль пользователя в этой конкретной группе
        try:
            membership = Membership.objects.get(user=self.author, community=self.community)
            user_role = membership.role_in_community
        except Membership.DoesNotExist:
            raise ValidationError("Вы не состоите в этой группе.")

        # Разрешаем посты только Студентам и Учителям
        allowed_roles = [
            Membership.MemberRole.STUDENT,
            Membership.MemberRole.TEACHER
        ]

        if user_role not in allowed_roles:
            raise ValidationError("Ученики и учителя могут писать посты. Родители могут только комментировать.")

    def save(self, *args, **kwargs):
        # Вызываем проверку перед сохранением
        self.clean()
        super().save(*args, **kwargs)


class Comment(models.Model):
    """Комментарий к посту. Писать могут все участники группы (Ученики, Родители, Учителя)."""

    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name='comments',
        verbose_name='Пост'
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='community_comments',
        verbose_name='Автор комментария'
    )
    content = models.TextField(
        max_length=1000,
        verbose_name='Текст комментария'
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата комментария'
    )

    class Meta:
        verbose_name = 'Комментарий'
        verbose_name_plural = 'Комментарии'
        ordering = ['created_at']

    def __str__(self):
        return f"Комментарий {self.author.username} к посту {self.post.id}"

    def clean(self):
        """Проверка: комментировать может только участник группы."""
        from django.core.exceptions import ValidationError

        # Проверяем, есть ли автор в списке участников этой группы
        # self.post.community - получаем группу через пост
        is_member = Membership.objects.filter(
            user=self.author,
            community=self.post.community
        ).exists()

        if not is_member:
            raise ValidationError("Только участники класса могут комментировать посты.")

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)