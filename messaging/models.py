from django.conf import settings
from django.db import models


class Conversation(models.Model):
    direct_key = models.CharField("ключ диалога", max_length=100, unique=True)
    created_at = models.DateTimeField("создано", auto_now_add=True)
    updated_at = models.DateTimeField("изменено", auto_now=True)
    participants = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        through="ConversationParticipant",
        related_name="conversations",
        verbose_name="участники",
    )

    class Meta:
        ordering = ("-updated_at", "-id")

    def __str__(self):
        return f"Диалог {self.pk}"

    def other_participant(self, user):
        return self.participants.exclude(pk=user.pk).first()


class ConversationParticipant(models.Model):
    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name="participant_links",
        verbose_name="диалог",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="conversation_links",
        verbose_name="пользователь",
    )
    joined_at = models.DateTimeField("добавлен", auto_now_add=True)
    last_read_at = models.DateTimeField("прочитано", null=True, blank=True)

    class Meta:
        ordering = ("joined_at", "id")
        constraints = [
            models.UniqueConstraint(
                fields=("conversation", "user"),
                name="unique_conversation_participant",
            )
        ]

    def __str__(self):
        return f"{self.user} в диалоге {self.conversation_id}"


class Message(models.Model):
    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name="messages",
        verbose_name="диалог",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sent_messages",
        verbose_name="автор",
    )
    text = models.CharField("текст", max_length=2000)
    created_at = models.DateTimeField("отправлено", auto_now_add=True)
    updated_at = models.DateTimeField("изменено", auto_now=True)
    is_deleted = models.BooleanField("удалено", default=False)

    class Meta:
        ordering = ("created_at", "id")
        indexes = [
            models.Index(
                fields=("conversation", "created_at"),
                name="message_conv_created_idx",
            )
        ]

    def __str__(self):
        return f"Сообщение {self.pk} в диалоге {self.conversation_id}"
