from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError


class Community(models.Model):
    name = models.CharField(max_length=50, unique=True, verbose_name='Название класса')
    description = models.TextField(blank=True, verbose_name='Описание класса')
    avatar = models.ImageField(upload_to='community_avatars/', blank=True, null=True, verbose_name='Аватар класса')
    head_teacher = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name='led_communities', verbose_name='Классный руководитель',
                                     limit_choices_to={'role': 'teacher'})
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    is_active = models.BooleanField(default=True, verbose_name='Активен')

    class Meta:
        verbose_name = 'Группа класса'
        verbose_name_plural = 'Группы классов'
        ordering = ['name']

    def __str__(self):
        return self.name


class Membership(models.Model):
    class MemberRole(models.TextChoices):
        STUDENT = 'student', 'Ученик'
        PARENT = 'parent', 'Родитель'
        TEACHER = 'teacher', 'Классный руководитель'

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='memberships',
                             verbose_name='Пользователь')
    community = models.ForeignKey(Community, on_delete=models.CASCADE, related_name='memberships',
                                  verbose_name='Группа класса')
    role_in_community = models.CharField(max_length=20, choices=MemberRole.choices, default=MemberRole.STUDENT,
                                         verbose_name='Роль в группе')
    joined_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата вступления')
    child = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                              related_name='parents', verbose_name='Ребёнок (для родителей)',
                              limit_choices_to={'role': 'student'})

    class Meta:
        verbose_name = 'Участник группы'
        verbose_name_plural = 'Участники групп'
        unique_together = ('user', 'community')
        ordering = ['-joined_at']

    def __str__(self):
        return f"{self.user.username} в {self.community.name} ({self.get_role_in_community_display()})"


class Post(models.Model):
    community = models.ForeignKey(Community, on_delete=models.CASCADE, related_name='posts', verbose_name='Группа')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='community_posts',
                               verbose_name='Автор')
    content = models.TextField(verbose_name='Текст поста')
    image = models.ImageField(upload_to='posts/', blank=True, null=True, verbose_name='Изображение')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата публикации')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата редактирования')

    class Meta:
        verbose_name = 'Пост в группе'
        verbose_name_plural = 'Посты в группах'
        ordering = ['-created_at']

    def __str__(self):
        return f"Пост в {self.community.name} от {self.author.username}"

    def clean(self):
        # Временно отключена сложная логика для отладки сохранения
        pass

    def save(self, *args, **kwargs):
        # self.clean() # ОТКЛЮЧЕНО ДЛЯ ОТЛАДКИ
        super().save(*args, **kwargs)


class Comment(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='comments', verbose_name='Пост')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='community_comments',
                               verbose_name='Автор комментария')
    content = models.TextField(max_length=1000, verbose_name='Текст комментария')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата комментария')

    class Meta:
        verbose_name = 'Комментарий'
        verbose_name_plural = 'Комментарии'
        ordering = ['created_at']

    def __str__(self):
        return f"Комментарий {self.author.username} к посту {self.post.id}"

    def clean(self):
        if not self.author_id or not self.post_id:
            return  # Пропускаем проверку, если объекты еще не заданы (например, при создании)

        try:
            post_community_id = Post.objects.values_list('community_id', flat=True).get(id=self.post_id)
            is_member = Membership.objects.filter(user_id=self.author_id, community_id=post_community_id).exists()
            if not is_member:
                raise ValidationError("Только участники класса могут комментировать посты.")
        except Post.DoesNotExist:
            raise ValidationError("Пост не найден.")

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

class Like(models.Model):
    """Лайк к посту."""
    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name='likes',
        verbose_name='Пост'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='likes',
        verbose_name='Пользователь'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Лайк'
        verbose_name_plural = 'Лайки'
        # Один пользователь может лайкнуть пост только один раз
        unique_together = ('post', 'user')

    def __str__(self):
        return f"{self.user.username} likes {self.post.id}"