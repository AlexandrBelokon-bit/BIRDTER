from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Follow, User


@admin.register(User)
class BirdterUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        (
            "Публичный профиль",
            {"fields": ("avatar", "display_name", "bio", "website")},
        ),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        (
            "Публичный профиль",
            {"fields": ("avatar", "display_name", "bio", "website")},
        ),
    )


@admin.register(Follow)
class FollowAdmin(admin.ModelAdmin):
    list_display = ("follower", "following", "created_at")
    search_fields = ("follower__username", "following__username")
