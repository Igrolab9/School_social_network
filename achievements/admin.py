from django.contrib import admin
from .models import Achievement, Gratitude, ProblemReport, ContentReport


@admin.register(Achievement)
class AchievementAdmin(admin.ModelAdmin):
    list_display = ['title', 'user', 'achievement_type', 'date_received']
    list_filter = ['achievement_type']
    search_fields = ['title', 'user__username']


@admin.register(Gratitude)
class GratitudeAdmin(admin.ModelAdmin):
    list_display = ['from_user', 'to_user', 'message', 'created_at']
    search_fields = ['from_user__username', 'to_user__username', 'message']


@admin.register(ProblemReport)
class ProblemReportAdmin(admin.ModelAdmin):
    list_display = ['problem_type', 'location', 'reporter', 'status', 'created_at']
    list_filter = ['status', 'problem_type']
    search_fields = ['location', 'description']


@admin.register(ContentReport)
class ContentReportAdmin(admin.ModelAdmin):
    list_display = ['content_type', 'object_id', 'reporter', 'is_reviewed', 'created_at']
    list_filter = ['is_reviewed', 'content_type']