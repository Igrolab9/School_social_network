# content_moderation/admin.py
from django.contrib import admin
from django.utils.html import format_html
from .models import ModerationLog, BannedWord, AllowedWord


@admin.register(ModerationLog)
class ModerationLogAdmin(admin.ModelAdmin):
    """Журнал всех действий модерации (п. 4.5 Служебной записки)."""

    list_display = ('created_at', 'action', 'moderator_display', 'ip_address', 'details_short')
    list_filter = ('action', 'created_at', 'moderator')
    search_fields = ('details', 'action', 'ip_address')
    readonly_fields = ('created_at', 'moderator', 'action', 'details', 'ip_address')
    ordering = ('-created_at',)

    def moderator_display(self, obj):
        """Показываем 'Автофильтр' если модератор не указан."""
        return obj.moderator.username if obj.moderator else "🤖 Автофильтр"

    moderator_display.short_description = "Модератор"

    def details_short(self, obj):
        """Обрезаем длинные детали для списка."""
        return (obj.details[:100] + '...') if len(obj.details) > 100 else obj.details

    details_short.short_description = "Подробности"

    def has_add_permission(self, request):
        """Запрещаем ручное добавление записей — только автоматика."""
        return False

    def has_change_permission(self, request, obj=None):
        """Журнал только для чтения."""
        return False


@admin.register(BannedWord)
class BannedWordAdmin(admin.ModelAdmin):
    """Черный список слов для автоматической блокировки."""

    list_display = ('word', 'added_at', 'added_by_display')
    search_fields = ('word',)
    readonly_fields = ('added_at',)
    ordering = ('word',)

    # Массовые действия
    actions = ['move_to_allowed', 'delete_selected_confirm']

    def added_by_display(self, obj):
        return obj.added_by.username if obj.added_by else "—"

    added_by_display.short_description = "Добавил"

    def move_to_allowed(self, request, queryset):
        """Перенос выбранных слов в белый список (если ошиблись)."""
        moved = 0
        for banned_word in queryset:
            # Создаем в белом списке, если еще нет
            allowed, created = AllowedWord.objects.get_or_create(
                word=banned_word.word,
                defaults={'category': 'перенесено из черного'}
            )
            if created:
                moved += 1
            # Удаляем из черного
            banned_word.delete()

        self.message_user(
            request,
            f"✅ Перенесено в белый список: {moved} слов(а). "
            f"Теперь они разрешены в сообщениях."
        )

    move_to_allowed.short_description = "🔄 Перенести в белый список (разрешить)"

    def delete_selected_confirm(self, request, queryset):
        """Удаление с подтверждением."""
        count = queryset.count()
        queryset.delete()
        self.message_user(request, f"🗑️ Удалено запрещенных слов: {count}")

    delete_selected_confirm.short_description = "❌ Удалить выбранные слова"

    def save_model(self, request, obj, form, change):
        """Автоматически сохраняем кто добавил слово."""
        if not change:  # Только при создании
            obj.added_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(AllowedWord)
class AllowedWordAdmin(admin.ModelAdmin):
    """Белый список слов (приоритет над черным)."""

    list_display = ('word', 'category', 'word_preview')
    list_filter = ('category',)
    search_fields = ('word', 'category')
    ordering = ('word',)

    actions = ['move_to_banned']

    def word_preview(self, obj):
        """Показываем слово с иконкой щита."""
        return format_html('<span style="color: green;">🛡️ {}</span>', obj.word)

    word_preview.short_description = "Слово"

    def move_to_banned(self, request, queryset):
        """Перенос в черный список (если слово стало нежелательным)."""
        moved = 0
        for allowed_word in queryset:
            banned, created = BannedWord.objects.get_or_create(
                word=allowed_word.word,
                defaults={'added_by': request.user}
            )
            if created:
                moved += 1
            allowed_word.delete()

        self.message_user(
            request,
            f"⚠️ Перенесено в черный список: {moved} слов(а). "
            f"Теперь они будут блокироваться."
        )

    move_to_banned.short_description = "🚫 Перенести в черный список (запретить)"