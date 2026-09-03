from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import Follow, User
from config.test_utils import TemporaryMediaMixin, uploaded_image, uploaded_video
from messaging.models import Conversation, Message
from posts.models import Post, PostImage, Reaction
from posts.services import sync_post_hashtags


class BirdterApiTests(TemporaryMediaMixin, APITestCase):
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
        cls.nova = User.objects.create_user(
            username="nova",
            password="strong-test-pass",
            display_name="Nova",
        )
        cls.alex_post = Post.objects.create(
            author=cls.alex,
            text="BIRDTER API #django",
        )
        cls.raven_post = Post.objects.create(
            author=cls.raven,
            text="Raven publication",
        )
        cls.nova_post = Post.objects.create(
            author=cls.nova,
            text="Nova publication",
        )
        sync_post_hashtags(cls.alex_post)

    def test_public_can_read_posts_but_cannot_create(self):
        list_url = reverse("api:post-list")
        response = self.client.get(list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 3)

        response = self.client.post(list_url, {"text": "Guest publication"})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_api_registration_hashes_password(self):
        response = self.client.post(
            reverse("api:register"),
            {
                "username": "newbird",
                "display_name": "New Bird",
                "email": "newbird@example.com",
                "password": "strong-new-pass",
                "password_confirm": "strong-new-pass",
            },
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(username="newbird")
        self.assertTrue(user.check_password("strong-new-pass"))
        self.assertNotIn("password", response.data)

    def test_authenticated_user_can_create_post(self):
        self.client.force_authenticate(self.alex)
        response = self.client.post(
            reverse("api:post-list"),
            {"text": "Новая API-запись #Python"},
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        post = Post.objects.get(pk=response.data["id"])
        self.assertEqual(post.author, self.alex)
        self.assertSetEqual(
            set(post.hashtags.values_list("name", flat=True)),
            {"python"},
        )

    def test_api_can_create_post_with_images_and_delete_one(self):
        self.client.force_authenticate(self.alex)
        response = self.client.post(
            reverse("api:post-list"),
            {
                "text": "API publication with photos",
                "uploaded_images": [
                    uploaded_image("api-one.png"),
                    uploaded_image("api-two.png", "#2d9cdb"),
                ],
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(response.data["images"]), 2)
        post = Post.objects.get(pk=response.data["id"])
        image = post.images.first()

        response = self.client.delete(
            reverse("api:post-image", args=(post.pk, image.pk))
        )
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(PostImage.objects.filter(pk=image.pk).exists())

    def test_api_can_create_post_with_video_and_delete_it(self):
        self.client.force_authenticate(self.alex)
        response = self.client.post(
            reverse("api:post-list"),
            {
                "text": "API video publication",
                "uploaded_videos": [uploaded_video("api-clip.mp4")],
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(response.data["videos"]), 1)
        post = Post.objects.get(pk=response.data["id"])
        video = post.videos.first()

        response = self.client.delete(
            reverse("api:post-video", args=(post.pk, video.pk))
        )
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(post.videos.filter(pk=video.pk).exists())

    def test_only_author_can_update_or_delete_post(self):
        self.client.force_authenticate(self.raven)
        response = self.client.patch(
            reverse("api:post-detail", args=(self.alex_post.pk,)),
            {"text": "Changed by another user"},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_author_update_refreshes_hashtags(self):
        self.client.force_authenticate(self.alex)
        response = self.client.patch(
            reverse("api:post-detail", args=(self.alex_post.pk,)),
            {"text": "Обновлено #REST #API"},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.alex_post.refresh_from_db()
        self.assertSetEqual(
            set(self.alex_post.hashtags.values_list("name", flat=True)),
            {"api", "rest"},
        )

    def test_reaction_can_be_set_replaced_and_deleted(self):
        self.client.force_authenticate(self.raven)
        url = reverse("api:post-reaction", args=(self.alex_post.pk,))

        response = self.client.post(url, {"value": Reaction.Value.LIKE})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["viewer_reaction"], Reaction.Value.LIKE)

        response = self.client.post(url, {"value": Reaction.Value.DISLIKE})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            Reaction.objects.get(user=self.raven, post=self.alex_post).value,
            Reaction.Value.DISLIKE,
        )

        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(
            Reaction.objects.filter(user=self.raven, post=self.alex_post).exists()
        )

    def test_follow_endpoint_creates_and_removes_relation(self):
        self.client.force_authenticate(self.alex)
        url = reverse("api:user-follow", args=(self.raven.username,))

        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            Follow.objects.filter(follower=self.alex, following=self.raven).exists()
        )

        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(
            Follow.objects.filter(follower=self.alex, following=self.raven).exists()
        )

    def test_api_feed_contains_only_own_and_followed_posts(self):
        Follow.objects.create(follower=self.alex, following=self.raven)
        self.client.force_authenticate(self.alex)
        response = self.client.get(reverse("api:post-feed"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        post_ids = {post["id"] for post in response.data["results"]}
        self.assertIn(self.alex_post.pk, post_ids)
        self.assertIn(self.raven_post.pk, post_ids)
        self.assertNotIn(self.nova_post.pk, post_ids)

    def test_current_user_can_update_profile(self):
        self.client.force_authenticate(self.alex)
        response = self.client.patch(
            reverse("api:user-me"),
            {"display_name": "Alex API", "bio": "Updated through REST"},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.alex.refresh_from_db()
        self.assertEqual(self.alex.display_name, "Alex API")

    def test_current_user_can_upload_avatar_through_api(self):
        self.client.force_authenticate(self.alex)
        response = self.client.patch(
            reverse("api:user-me"),
            {"avatar": uploaded_image("api-avatar.png")},
            format="multipart",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.alex.refresh_from_db()
        self.assertTrue(self.alex.avatar.name.startswith("avatars/"))
        self.assertIn("avatar", response.data)

    def test_authenticated_users_can_create_and_read_private_conversations(self):
        self.client.force_authenticate(self.alex)
        response = self.client.post(
            reverse("api:conversation-list"),
            {"username": self.raven.username},
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        conversation_id = response.data["id"]

        response = self.client.post(
            reverse("api:conversation-messages", args=(conversation_id,)),
            {"text": "API private message"},
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["text"], "API private message")
        self.assertTrue(Message.objects.filter(text="API private message").exists())

        response = self.client.get(
            reverse("api:conversation-messages", args=(conversation_id,))
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_guests_cannot_use_private_conversation_api(self):
        response = self.client.get(reverse("api:conversation-list"))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_user_cannot_create_conversation_with_self(self):
        self.client.force_authenticate(self.alex)
        response = self.client.post(
            reverse("api:conversation-list"),
            {"username": self.alex.username},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Conversation.objects.exists())

    def test_jwt_token_pair_is_available(self):
        response = self.client.post(
            reverse("api:token_obtain_pair"),
            {"username": "alex", "password": "strong-test-pass"},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

    def test_refresh_token_can_be_revoked(self):
        token_response = self.client.post(
            reverse("api:token_obtain_pair"),
            {"username": "alex", "password": "strong-test-pass"},
        )
        refresh = token_response.data["refresh"]

        response = self.client.post(reverse("api:token_revoke"), {"refresh": refresh})
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        response = self.client.post(
            reverse("api:token_refresh"),
            {"refresh": refresh},
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_openapi_schema_is_available(self):
        response = self.client.get(reverse("api:schema"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
