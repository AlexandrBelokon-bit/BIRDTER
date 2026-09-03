from django.contrib import admin

from .models import Hashtag, Post, PostImage, PostVideo, Reaction


class PostImageInline(admin.TabularInline):
    model = PostImage
    extra = 0


class PostVideoInline(admin.TabularInline):
    model = PostVideo
    extra = 0


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ("id", "author", "short_text", "created_at", "updated_at")
    list_filter = ("created_at", "updated_at")
    search_fields = ("text", "author__username", "author__display_name")
    autocomplete_fields = ("author",)
    inlines = (PostImageInline, PostVideoInline)

    @admin.display(description="Текст")
    def short_text(self, obj):
        return obj.text[:80]


@admin.register(Hashtag)
class HashtagAdmin(admin.ModelAdmin):
    search_fields = ("name",)


@admin.register(Reaction)
class ReactionAdmin(admin.ModelAdmin):
    list_display = ("user", "post", "value", "created_at")
    list_filter = ("value", "created_at")
    search_fields = ("user__username", "post__text")
