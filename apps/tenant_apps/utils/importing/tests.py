import os
from pathlib import Path
from types import SimpleNamespace

from django.core.exceptions import PermissionDenied
from django.core.files.uploadedfile import SimpleUploadedFile
from django.middleware.csrf import get_token
from django.template.loader import render_to_string
from django.test import Client, RequestFactory, override_settings
from django.urls import reverse

from apps.orgs.models import Domain, Membership, WorkspaceRoleGrant
from apps.tenancy.testing import WorkspaceTestCase
from apps.tenant_apps.data_portability.tests.fixtures import PortabilityFixture
from apps.tenant_apps.party.models import Party
from apps.tenant_apps.rates.models import RateSource

from .views import retired_model_tools


@override_settings(
    ALLOWED_HOSTS=["testserver", "model-tools.test"],
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    },
)
class RetiredModelToolsTests(PortabilityFixture):
    def setUp(self):
        super().setUp()
        Domain.objects.create(domain="model-tools.test", tenant=self.a, is_primary=True)
        WorkspaceTestCase.start_active_trial(SimpleNamespace(tenant=self.a))
        self.client.force_login(self.actor)

    def routes(self):
        slug = {"workspace_slug": self.a.slug}
        return [
            reverse("workspace_slug_data_tools_import", kwargs=slug),
            reverse("workspace_slug_data_tools_export", kwargs=slug),
            reverse(
                "workspace_slug_data_tools_export_data",
                kwargs={**slug, "model_name": "Integration", "export_format": "json"},
            ),
            reverse("data_import:import_data"),
            reverse("data_import:export_form"),
            reverse("data_import:export_data", args=["Integration", "json"]),
            reverse("data_import:get_model_fields") + "?model_name=Integration",
        ]

    def request(self, method="get", *, workspace=None, actor=None):
        request = getattr(RequestFactory(), method)("/data-tools/import/")
        request.workspace, request.user = workspace or self.a, actor or self.actor
        return request

    def test_every_old_get_alias_returns_guidance_without_model_data(self):
        with self.scoped():
            for url in self.routes():
                with self.subTest(url=url):
                    response = self.client.get(url, HTTP_HOST="model-tools.test")
                    self.assertContains(
                        response, "Choose a supported data workflow", status_code=410
                    )
                    self.assertNotIn("Content-Disposition", response)
                    self.assertNotContains(
                        response, 'name="model_name"', status_code=410
                    )
                    self.assertNotContains(response, "ciphertext", status_code=410)
                    self.assertIn("no-store", response["Cache-Control"])
            if os.environ.get("MODEL_TOOLS_QA_CAPTURE"):
                output = Path(os.environ["MODEL_TOOLS_QA_CAPTURE"])
                output.mkdir(parents=True, exist_ok=True)
                (output / "retired.html").write_bytes(response.content)

    def test_all_old_submissions_are_rejected_without_mutating_existing_data(self):
        with self.scoped():
            source = RateSource.objects.create(name="Original", location="Town")
            party = Party.objects.create(display_name="Original customer")
            for url in self.routes():
                with self.subTest(url=url):
                    response = self.client.post(
                        url,
                        {
                            "model_name": "RateSource",
                            "model_names": ["Integration", "Party"],
                            "export_format": "json",
                            "import_file": SimpleUploadedFile(
                                "rows.csv",
                                f"id,name,location\n{source.pk},Changed,Town\n".encode(),
                            ),
                        },
                        HTTP_HOST="model-tools.test",
                    )
                    self.assertEqual(response.status_code, 410)
                    self.assertNotIn("Content-Disposition", response)
                    self.assertNotIn("Location", response)
            source.refresh_from_db()
            party.refresh_from_db()
            self.assertEqual(source.name, "Original")
            self.assertEqual(party.display_name, "Original customer")

    def test_unsafe_methods_never_read_application_payload(self):
        class UnreadableRequest:
            user = self.actor
            workspace = self.a
            META = {}

            @property
            def POST(self):
                raise AssertionError("Retired view read POST")

            @property
            def FILES(self):
                raise AssertionError("Retired view read FILES")

            @property
            def body(self):
                raise AssertionError("Retired view read body")

        with self.scoped():
            request = UnreadableRequest()
            for method in ("POST", "PUT", "PATCH", "DELETE"):
                with self.subTest(method=method):
                    request.method = method
                    self.assertEqual(retired_model_tools(request).status_code, 410)

    def test_missing_conflicting_context_and_nonmember_still_fail_closed(self):
        with self.assertRaises(PermissionDenied):
            retired_model_tools(self.request())
        with self.scoped():
            for request in (
                self.request(workspace=self.b),
                self.request(actor=self.other_actor),
            ):
                with self.assertRaises(PermissionDenied):
                    retired_model_tools(request)

    def test_revoked_read_grant_denies_guidance_and_custom_role_uses_grants(self):
        member = Membership.objects.get(company=self.a, user=self.actor)
        member.role.name = "Custom data operators"
        member.role.save(update_fields=["name"])
        with self.scoped():
            self.assertEqual(retired_model_tools(self.request()).status_code, 410)
            WorkspaceRoleGrant.objects.filter(
                workspace=self.a,
                workspace_role__role_id=member.role_id,
                permission__codename="data_view",
            ).delete()
            with self.assertRaises(PermissionDenied):
                retired_model_tools(self.request())

    def test_csrf_remains_required_and_valid_submissions_are_still_retired(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.actor)
        url = reverse(
            "workspace_slug_data_tools_import", kwargs={"workspace_slug": self.a.slug}
        )
        self.assertEqual(client.post(url, {"model_name": "Party"}).status_code, 403)
        request = RequestFactory().get("/")
        token = get_token(request)
        client.cookies["csrftoken"] = request.META["CSRF_COOKIE"]
        with self.scoped():
            self.assertEqual(
                client.post(
                    url, {"model_name": "Party"}, HTTP_X_CSRFTOKEN=token
                ).status_code,
                410,
            )
            self.assertFalse(Party.objects.exists())

    def test_anonymous_requests_cannot_open_the_notice(self):
        self.client.logout()
        url = reverse(
            "workspace_slug_data_tools_import", kwargs={"workspace_slug": self.a.slug}
        )
        self.assertEqual(self.client.get(url).status_code, 302)

    def test_settings_links_to_supported_import_and_no_generic_picker(self):
        with self.scoped():
            html = render_to_string(
                "components/navigation/workspace_settings_sidebar.html",
                {"ew": self.a},
                request=self.request(),
            )
        self.assertIn(
            reverse(
                "workspace_portability:upload", kwargs={"workspace_slug": self.a.slug}
            ),
            html,
        )
        self.assertIn("Import customers", html)
        self.assertNotIn("Data tools", html)
        self.assertNotIn(
            reverse(
                "workspace_slug_data_tools_import",
                kwargs={"workspace_slug": self.a.slug},
            ),
            html,
        )
