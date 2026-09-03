from django.test import TestCase
from django.urls import reverse

from config.test_utils import TemporaryMediaMixin, uploaded_image

from .models import Follow, User


class ProfileTests(TemporaryMediaMixin, TestCase):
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

    def test_profile_is_public(self):
        response = self.client.get(
            reverse("accounts:profile", args=(self.alex.username,))
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Alex")

    def test_guest_cannot_follow(self):
        response = self.client.post(
            reverse("accounts:follow_toggle", args=(self.alex.username,))
        )
        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('accounts:follow_toggle', args=(self.alex.username,))}",
        )

    def test_follow_toggle_creates_and_removes_relation(self):
        self.client.force_login(self.alex)
        url = reverse("accounts:follow_toggle", args=(self.raven.username,))

        self.client.post(url)
        self.assertTrue(
            Follow.objects.filter(follower=self.alex, following=self.raven).exists()
        )

        self.client.post(url)
        self.assertFalse(
            Follow.objects.filter(follower=self.alex, following=self.raven).exists()
        )

    def test_user_cannot_follow_self(self):
        self.client.force_login(self.alex)
        response = self.client.post(
            reverse("accounts:follow_toggle", args=(self.alex.username,))
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Follow.objects.exists())

    def test_only_current_profile_is_edited(self):
        self.client.force_login(self.alex)
        response = self.client.post(
            reverse("accounts:profile_edit"),
            {
                "display_name": "Alex Updated",
                "bio": "Django developer",
                "website": "https://example.com",
                "email": "alex@example.com",
            },
        )
        self.assertRedirects(
            response,
            reverse("accounts:profile", args=(self.alex.username,)),
        )
        self.alex.refresh_from_db()
        self.raven.refresh_from_db()
        self.assertEqual(self.alex.display_name, "Alex Updated")
        self.assertEqual(self.raven.display_name, "Raven")

    def test_current_user_can_upload_avatar(self):
        self.client.force_login(self.alex)
        response = self.client.post(
            reverse("accounts:profile_edit"),
            {
                "avatar": uploaded_image("alex.png"),
                "display_name": self.alex.display_name,
                "bio": "",
                "website": "",
                "email": "",
            },
        )

        self.assertRedirects(
            response,
            reverse("accounts:profile", args=(self.alex.username,)),
        )
        self.alex.refresh_from_db()
        self.assertTrue(self.alex.avatar.name.startswith("avatars/"))
        profile = self.client.get(
            reverse("accounts:profile", args=(self.alex.username,))
        )
        self.assertContains(profile, self.alex.avatar.url)
