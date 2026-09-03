from django.test import TestCase
from django.urls import reverse

from accounts.models import User

from .models import Conversation, ConversationParticipant, Message


class MessagingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.alex = User.objects.create_user(
            username="alex",
            password="strong-test-pass",
            display_name="Alex",
        )
        cls.raven = User.objects.create_user(
            username="raven",
            password="strong-test-pass",
            display_name="Raven",
        )

    def test_guest_cannot_open_inbox(self):
        response = self.client.get(reverse("messaging:inbox"))
        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('messaging:inbox')}",
        )

    def test_authenticated_user_can_send_private_message(self):
        self.client.force_login(self.alex)
        url = reverse("messaging:conversation", args=(self.raven.username,))
        response = self.client.post(url, {"text": "Привет, Raven!"})

        self.assertRedirects(response, url)
        conversation = Conversation.objects.get(direct_key="1:2")
        self.assertEqual(conversation.participants.count(), 2)
        self.assertTrue(
            Message.objects.filter(
                conversation=conversation,
                author=self.alex,
                text="Привет, Raven!",
            ).exists()
        )

    def test_conversation_is_private_to_its_participants(self):
        conversation = Conversation.objects.create(direct_key="1:2")
        ConversationParticipant.objects.bulk_create(
            (
                ConversationParticipant(conversation=conversation, user=self.alex),
                ConversationParticipant(conversation=conversation, user=self.raven),
            )
        )
        Message.objects.create(
            conversation=conversation,
            author=self.alex,
            text="Secret message",
        )
        nova = User.objects.create_user(username="nova", password="pass-12345")
        self.client.force_login(nova)
        response = self.client.get(
            reverse("messaging:conversation", args=(self.raven.username,))
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Raven")
        self.assertNotContains(response, "Secret message")
        self.assertEqual(Conversation.objects.count(), 2)
