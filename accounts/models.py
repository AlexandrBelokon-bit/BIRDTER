from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q

from config.validators import validate_image_size


class User(AbstractUser):
    display_name = models.CharField("отображаемое имя", max_length=50, blank=True)
    bio = models.CharField("о себе", max_length=160, blank=True)
    website = models.URLField("сайт", blank=True)
    avatar = models.ImageField(
        "аватар",
        upload_to="avatars/%Y/%m/",
        validators=(validate_image_size,),
        blank=True,
    )

    class Meta:
        ordering = ("username",)

    def __str__(self):
        return self.username

    @property
    def public_name(self):
        return self.display_name or self.username


class Follow(models.Model):
    follower = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="following_relations",
        verbose_name="подписчик",
    )
    following = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="follower_relations",
        verbose_name="автор",
    )
    created_at = models.DateTimeField("дата подписки", auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        constraints = [
            models.UniqueConstraint(
                fields=("follower", "following"),
                name="unique_follow_relation",
            ),
            models.CheckConstraint(
                condition=~Q(follower=F("following")),
                name="prevent_self_follow",
            ),
        ]

    def clean(self):
        if self.follower_id == self.following_id:
            raise ValidationError("Нельзя подписаться на самого себя.")

    def __str__(self):
        return f"{self.follower} → {self.following}"
