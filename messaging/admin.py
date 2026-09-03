from django.contrib import admin

from .models import Conversation, ConversationParticipant, Message


class ConversationParticipantInline(admin.TabularInline):
    model = ConversationParticipant
    extra = 0


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ("id", "direct_key", "created_at", "updated_at")
    search_fields = ("direct_key", "participants__username")
    inlines = (ConversationParticipantInline,)


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "conversation",
        "author",
        "short_text",
        "created_at",
        "is_deleted",
    )
    list_filter = ("is_deleted", "created_at")
    search_fields = ("text", "author__username")
    autocomplete_fields = ("conversation", "author")

    @admin.display(description="Текст")
    def short_text(self, obj):
        return obj.text[:80]
