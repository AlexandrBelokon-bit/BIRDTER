from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from posts.models import Post

from .models import Comment


class CommentTests(TestCase):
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
        cls.post = Post.objects.create(author=cls.alex, text="Public post")

    def test_guest_can_read_post_but_cannot_comment(self):
        response = self.client.post(
            reverse("comments:create", args=(self.post.pk,)),
            {"text": "Guest comment"},
        )
        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('comments:create', args=(self.post.pk,))}",
        )
        self.assertFalse(Comment.objects.exists())

    def test_authenticated_user_can_comment(self):
        self.client.force_login(self.raven)
        response = self.client.post(
            reverse("comments:create", args=(self.post.pk,)),
            {"text": "Useful post!"},
        )
        self.assertRedirects(response, self.post.get_absolute_url())
        self.assertTrue(
            Comment.objects.filter(
                post=self.post,
                author=self.raven,
                text="Useful post!",
            ).exists()
        )

    def test_only_comment_author_can_edit_and_delete(self):
        comment = Comment.objects.create(
            post=self.post,
            author=self.raven,
            text="Original",
        )
        self.client.force_login(self.alex)
        response = self.client.post(
            reverse("comments:edit", args=(comment.pk,)),
            {"text": "Changed"},
        )
        self.assertEqual(response.status_code, 403)
        comment.refresh_from_db()
        self.assertEqual(comment.text, "Original")

        self.client.force_login(self.raven)
        response = self.client.post(
            reverse("comments:edit", args=(comment.pk,)),
            {"text": "Changed"},
        )
        self.assertRedirects(response, self.post.get_absolute_url())
        comment.refresh_from_db()
        self.assertEqual(comment.text, "Changed")

        response = self.client.post(
            reverse("comments:delete", args=(comment.pk,)),
        )
        self.assertRedirects(response, self.post.get_absolute_url())
        self.assertFalse(Comment.objects.filter(pk=comment.pk).exists())
