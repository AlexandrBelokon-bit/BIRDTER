from django.test import TestCase
from django.urls import reverse

from accounts.models import Follow, User
from config.test_utils import TemporaryMediaMixin, uploaded_image, uploaded_video

from .models import Post, PostImage, Reaction


class PostTests(TemporaryMediaMixin, TestCase):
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
        cls.alex_post = Post.objects.create(author=cls.alex, text="Hello #django")
        cls.raven_post = Post.objects.create(author=cls.raven, text="Raven post")
        cls.nova_post = Post.objects.create(author=cls.nova, text="Nova post")

    def test_guest_can_read_feed_and_post(self):
        self.assertEqual(self.client.get(reverse("posts:feed")).status_code, 200)
        self.assertEqual(
            self.client.get(
                reverse("posts:detail", args=(self.alex_post.pk,))
            ).status_code,
            200,
        )

    def test_guest_cannot_create_post(self):
        response = self.client.post(
            reverse("posts:create"),
            {"text": "Guest post"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Post.objects.filter(text="Guest post").exists())

    def test_author_can_create_post_and_hashtags_are_synced(self):
        self.client.force_login(self.alex)
        response = self.client.post(
            reverse("posts:create"),
            {"text": "Новая запись про #Django и #Python"},
        )
        post = Post.objects.get(text__startswith="Новая запись")
        self.assertRedirects(response, post.get_absolute_url())
        self.assertSetEqual(
            set(post.hashtags.values_list("name", flat=True)),
            {"django", "python"},
        )

    def test_author_can_create_post_with_multiple_images(self):
        self.client.force_login(self.alex)
        response = self.client.post(
            reverse("posts:create"),
            {
                "text": "Публикация с изображениями",
                "images": [
                    uploaded_image("first.png"),
                    uploaded_image("second.png", "#2d9cdb"),
                ],
            },
        )

        post = Post.objects.get(text="Публикация с изображениями")
        self.assertRedirects(response, post.get_absolute_url())
        self.assertEqual(post.images.count(), 2)
        self.assertContains(self.client.get(post.get_absolute_url()), "post-media")

    def test_author_can_create_post_with_video(self):
        self.client.force_login(self.alex)
        response = self.client.post(
            reverse("posts:create"),
            {
                "text": "Видео в публикации",
                "videos": [uploaded_video("clip.mp4")],
            },
        )

        post = Post.objects.get(text="Видео в публикации")
        self.assertRedirects(response, post.get_absolute_url())
        self.assertEqual(post.videos.count(), 1)
        self.assertContains(self.client.get(post.get_absolute_url()), "<video")

    def test_post_rejects_more_than_four_images(self):
        self.client.force_login(self.alex)
        response = self.client.post(
            reverse("posts:create"),
            {
                "text": "Слишком много изображений",
                "images": [uploaded_image(f"image-{index}.png") for index in range(5)],
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "не больше 4 медиафайлов")
        self.assertFalse(Post.objects.filter(text="Слишком много изображений").exists())

    def test_author_can_remove_image_while_editing_post(self):
        image = PostImage.objects.create(
            post=self.alex_post,
            image=uploaded_image("remove.png"),
        )
        self.client.force_login(self.alex)
        response = self.client.post(
            reverse("posts:edit", args=(self.alex_post.pk,)),
            {"text": self.alex_post.text, "delete_images": [str(image.pk)]},
        )

        self.assertRedirects(response, self.alex_post.get_absolute_url())
        self.assertFalse(PostImage.objects.filter(pk=image.pk).exists())

    def test_non_author_cannot_edit_post(self):
        self.client.force_login(self.raven)
        response = self.client.post(
            reverse("posts:edit", args=(self.alex_post.pk,)),
            {"text": "Changed"},
        )
        self.assertEqual(response.status_code, 403)
        self.alex_post.refresh_from_db()
        self.assertEqual(self.alex_post.text, "Hello #django")

    def test_reaction_toggles_and_switches(self):
        self.client.force_login(self.raven)
        like_url = reverse("posts:react", args=(self.alex_post.pk, "like"))
        dislike_url = reverse("posts:react", args=(self.alex_post.pk, "dislike"))
        payload = {"next": self.alex_post.get_absolute_url()}

        self.client.post(like_url, payload)
        reaction = Reaction.objects.get(user=self.raven, post=self.alex_post)
        self.assertEqual(reaction.value, Reaction.Value.LIKE)

        self.client.post(dislike_url, payload)
        reaction.refresh_from_db()
        self.assertEqual(reaction.value, Reaction.Value.DISLIKE)

        self.client.post(dislike_url, payload)
        self.assertFalse(
            Reaction.objects.filter(user=self.raven, post=self.alex_post).exists()
        )

    def test_personal_feed_contains_followed_and_own_posts(self):
        Follow.objects.create(follower=self.alex, following=self.raven)
        self.client.force_login(self.alex)
        response = self.client.get(reverse("posts:feed"))

        self.assertContains(response, self.alex_post.text)
        self.assertContains(response, self.raven_post.text)
        self.assertNotContains(response, self.nova_post.text)

    def test_search_finds_posts_and_users(self):
        response = self.client.get(reverse("posts:search"), {"q": "Raven"})
        self.assertContains(response, self.raven_post.text)
        self.assertContains(response, "@raven")
