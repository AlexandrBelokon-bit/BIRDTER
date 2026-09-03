from django.db import transaction
from django.utils import timezone

from .models import Conversation, ConversationParticipant, Message


def direct_key_for(first_user, second_user):
    first_id, second_id = sorted((first_user.pk, second_user.pk))
    return f"{first_id}:{second_id}"


@transaction.atomic
def get_or_create_direct_conversation(first_user, second_user):
    if first_user == second_user:
        raise ValueError("Нельзя создать диалог с самим собой.")

    conversation, created = Conversation.objects.get_or_create(
        direct_key=direct_key_for(first_user, second_user),
    )
    if created:
        ConversationParticipant.objects.bulk_create(
            (
                ConversationParticipant(conversation=conversation, user=first_user),
                ConversationParticipant(conversation=conversation, user=second_user),
            )
        )
    return conversation


def create_message(conversation, author, text):
    if not conversation.participants.filter(pk=author.pk).exists():
        raise PermissionError("Пользователь не является участником диалога.")
    message = Message.objects.create(
        conversation=conversation,
        author=author,
        text=text.strip(),
    )
    Conversation.objects.filter(pk=conversation.pk).update(updated_at=timezone.now())
    return message


def mark_conversation_read(conversation, user):
    ConversationParticipant.objects.filter(
        conversation=conversation,
        user=user,
    ).update(last_read_at=timezone.now())
