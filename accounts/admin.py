from django.contrib import admin
from .models import CustomUser, InviteCode

@admin.register(CustomUser)
class CustomUserAdmin(admin.ModelAdmin):
    list_display = ('username', 'role', 'is_verified', 'created_at')
    list_filter = ('role', 'is_verified')

@admin.register(InviteCode)
class InviteCodeAdmin(admin.ModelAdmin):
    list_display = ('code', 'community', 'role_to_assign', 'is_active')