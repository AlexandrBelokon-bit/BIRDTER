from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from django.shortcuts import get_object_or_404

from .models import Conversation
from .services import create_message, mark_conversation_read


class ConversationConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        if not self.scope["user"].is_authenticated:
            await self.close(code=4401)
            return

        self.conversation_id = self.scope["url_route"]["kwargs"]["conversation_id"]
        if not await self.user_is_participant():
            await self.close(code=4403)
            return

        self.group_name = f"conversation_{self.conversation_id}"
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()
        await self.mark_read()

    async def disconnect(self, close_code):
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive_json(self, content, **kwargs):
        text = str(content.get("text", "")).strip()
        if not text or len(text) > 2000:
            await self.send_json(
                {
                    "type": "error",
                    "detail": "Сообщение должно содержать от 1 до 2000 символов.",
                }
            )
            return

        message = await self.save_message(text)
        await self.channel_layer.group_send(
            self.group_name,
            {
                "type": "chat.message",
                "message": message,
            },
        )

    async def chat_message(self, event):
        await self.send_json({"type": "message", **event["message"]})

    @database_sync_to_async
    def user_is_participant(self):
        return Conversation.objects.filter(
            pk=self.conversation_id,
            participants=self.scope["user"],
        ).exists()

    @database_sync_to_async
    def save_message(self, text):
        conversation = get_object_or_404(Conversation, pk=self.conversation_id)
        message = create_message(conversation, self.scope["user"], text)
        return {
            "id": message.pk,
            "text": message.text,
            "author": {
                "username": message.author.username,
                "public_name": message.author.public_name,
            },
            "created_at": message.created_at.isoformat(),
        }

    @database_sync_to_async
    def mark_read(self):
        conversation = get_object_or_404(Conversation, pk=self.conversation_id)
        mark_conversation_read(conversation, self.scope["user"])
