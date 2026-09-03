from django.conf import settings
from django.db import models
from django.db.models import Q
from django.urls import reverse

from config.validators import validate_image_size, validate_video_file


class Hashtag(models.Model):
    name = models.CharField("хэштег", max_length=64, unique=True, db_index=True)

    class Meta:
        ordering = ("name",)

    def __str__(self):
        return f"#{self.name}"


class Post(models.Model):
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="posts",
        verbose_name="автор",
    )
    text = models.CharField("текст", max_length=500)
    hashtags = models.ManyToManyField(
        Hashtag,
        related_name="posts",
        blank=True,
        verbose_name="хэштеги",
    )
    created_at = models.DateTimeField("создано", auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField("изменено", auto_now=True)

    class Meta:
        ordering = ("-created_at",)
        indexes = [models.Index(fields=("-created_at",), name="post_created_idx")]

    def __str__(self):
        return f"@{self.author}: {self.text[:40]}"

    def get_absolute_url(self):
        return reverse("posts:detail", kwargs={"pk": self.pk})

    @property
    def viewer_reaction(self):
        reactions = getattr(self, "viewer_reactions", ())
        return reactions[0].value if reactions else None

    @property
    def media_items(self):
        items = [*self.images.all(), *self.videos.all()]
        return sorted(items, key=lambda item: (item.position, item.pk))


class PostImage(models.Model):
    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name="images",
        verbose_name="публикация",
    )
    image = models.ImageField(
        "изображение",
        upload_to="posts/%Y/%m/",
        validators=(validate_image_size,),
    )
    position = models.PositiveSmallIntegerField("позиция", default=0)
    created_at = models.DateTimeField("добавлено", auto_now_add=True)

    class Meta:
        ordering = ("position", "id")

    def __str__(self):
        return f"Изображение {self.pk} публикации {self.post_id}"


class PostVideo(models.Model):
    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name="videos",
        verbose_name="публикация",
    )
    video = models.FileField(
        "видео",
        upload_to="posts/videos/%Y/%m/",
        validators=(validate_video_file,),
    )
    position = models.PositiveSmallIntegerField("позиция", default=0)
    created_at = models.DateTimeField("добавлено", auto_now_add=True)

    class Meta:
        ordering = ("position", "id")

    @property
    def mime_type(self) -> str:
        suffix = self.video.name.rsplit(".", 1)[-1].casefold()
        return {"mp4": "video/mp4", "webm": "video/webm", "mov": "video/quicktime"}.get(
            suffix,
            "video/mp4",
        )

    def __str__(self):
        return f"Видео {self.pk} публикации {self.post_id}"


class Reaction(models.Model):
    class Value(models.TextChoices):
        LIKE = "like", "Нравится"
        DISLIKE = "dislike", "Не нравится"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reactions",
        verbose_name="пользователь",
    )
    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name="reactions",
        verbose_name="публикация",
    )
    value = models.CharField("реакция", max_length=7, choices=Value.choices)
    created_at = models.DateTimeField("дата", auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("user", "post"),
                name="unique_user_post_reaction",
            ),
            models.CheckConstraint(
                condition=Q(value__in=("like", "dislike")),
                name="valid_reaction_value",
            ),
        ]

    def __str__(self):
        return f"{self.user}: {self.value} → {self.post_id}"
