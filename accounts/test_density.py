"""Presentation is authenticated personal state, never Workspace authority."""

from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings
from django.urls import reverse

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}


@override_settings(STORAGES=STORAGES)
class DensityPreferenceTests(TestCase):
    def setUp(self):
        users = get_user_model()
        self.user = users.objects.create_user(username="density-owner")
        self.other = users.objects.create_user(username="density-other")
        self.url = reverse("set_ui_density")
        self.client.force_login(self.user)

    def test_default_and_authenticated_persistence_across_sessions(self):
        self.assertEqual(self.user.profile.ui_density, "guided")
        response = self.client.post(
            self.url, {"ui_density": "compact"}, HTTP_ACCEPT="application/json"
        )
        self.assertEqual(response.json(), {"ui_density": "compact"})
        self.assertIn("no-store", response["Cache-Control"])
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.ui_density, "compact")
        other_device = Client()
        other_device.force_login(self.user)
        page = other_device.get(reverse("account_settings"))
        self.assertContains(page, 'data-ui-density="compact"')
        self.assertEqual(page.context["density_form"].initial["ui_density"], "compact")
        self.assertIsNone(getattr(page.wsgi_request, "workspace", None))
        self.assertIsNone(self.user.profile.workspace_id)

    def test_own_actor_only_even_with_forged_identity_or_business_inputs(self):
        response = self.client.post(
            self.url,
            {
                "ui_density": "compact",
                "user": self.other.pk,
                "profile": self.other.profile.pk,
                "workspace": "999",
                "role": "Owner",
                "loan.approve": "true",
            },
        )
        self.assertRedirects(response, reverse("account_settings"))
        self.other.profile.refresh_from_db()
        self.assertEqual(self.other.profile.ui_density, "guided")
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.ui_density, "compact")
        self.assertIsNone(self.user.profile.workspace_id)
        self.assertFalse(self.user.memberships.exists())

    def test_get_anonymous_and_csrf_cannot_write(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)
        self.assertEqual(
            Client().post(self.url, {"ui_density": "compact"}).status_code, 302
        )
        protected = Client(enforce_csrf_checks=True)
        protected.force_login(self.user)
        self.assertEqual(
            protected.post(self.url, {"ui_density": "compact"}).status_code, 403
        )
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.ui_density, "guided")

    def test_invalid_values_do_not_write_and_no_js_form_validates(self):
        for value in ("", "dense", "COMPACT", "<script>"):
            with self.subTest(value=value):
                response = self.client.post(
                    self.url, {"ui_density": value}, HTTP_ACCEPT="application/json"
                )
                self.assertEqual(response.status_code, 400)
        response = self.client.post(self.url, {"ui_density": "invalid"})
        self.assertEqual(response.status_code, 400)
        self.assertContains(response, "Select a valid choice", status_code=400)
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.ui_density, "guided")

    def test_fallback_post_saves_and_rejects_external_redirect(self):
        response = self.client.post(
            self.url, {"ui_density": "compact", "next": "https://example.org/"}
        )
        self.assertRedirects(response, reverse("account_settings"))
        response = self.client.post(
            self.url, {"ui_density": "guided", "next": "/app/workspaces/"}
        )
        self.assertRedirects(response, "/app/workspaces/")
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.ui_density, "guided")
