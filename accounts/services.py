from django.db import transaction
from django.utils import timezone
from .models import CustomUser, InviteCode
from communities.models import Community, Membership


class RegistrationService:
    """Сервис для безопасной регистрации по инвайт-коду."""

    @staticmethod
    @transaction.atomic  # Если что-то упадет, откатим все изменения (БД не засорится)
    def register_user(username, password, invite_code_str):
        """
        Регистрирует пользователя по инвайт-коду.
        Возвращает созданного пользователя или выбрасывает ошибку.
        """

        # 1. Проверяем существование и валидность кода
        try:
            invite = InviteCode.objects.get(code=invite_code_str, is_active=True)
        except InviteCode.DoesNotExist:
            raise ValueError("Неверный или неактивный инвайт-код.")

        # 2. Проверяем срок действия (если установлен)
        if invite.valid_until and invite.valid_until < timezone.now():
            raise ValueError("Срок действия инвайт-кода истёк.")

        # 3. Проверяем, не занят ли логин
        if CustomUser.objects.filter(username=username).exists():
            raise ValueError("Пользователь с таким именем уже существует.")

        # 4. Создаём пользователя
        user = CustomUser.objects.create_user(
            username=username,
            password=password,
            role=invite.role_to_assign,  # Роль берем из инвайт-кода (Ученик/Родитель)
            invite_code_used=invite_code_str,
            is_verified=True  # По инвайт-коду сразу верифицируем
        )

        # 5. Добавляем в группу класса (Community)
        Membership.objects.create(
            user=user,
            community=invite.community,
            role_in_community=invite.role_to_assign
        )

        # 6. Деактивируем инвайт-код (если он одноразовый)
        # Или можно оставить активным для всего класса - решим позже.
        # Пока сделаем многоразовым для удобства кл.рука, но с логом.

        return user