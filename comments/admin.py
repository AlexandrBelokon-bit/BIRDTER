from django.contrib import admin

from .models import Comment


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ("id", "post", "author", "short_text", "created_at")
    list_filter = ("created_at", "updated_at")
    search_fields = ("text", "author__username", "post__text")
    autocomplete_fields = ("post", "author")

    @admin.display(description="Текст")
    def short_text(self, obj):
        return obj.text[:80]
