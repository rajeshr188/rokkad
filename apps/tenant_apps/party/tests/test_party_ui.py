import tempfile
import uuid
from datetime import date, timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import RequestFactory, override_settings
from django.urls import reverse
from apps.tenancy.testing import WorkspaceClient, WorkspaceTestCase

from apps.tenant_apps.party import views as party_views
from apps.orgs.models import Membership, Role
from apps.tenant_apps.party.models import (
    Party,
    PartyAddress,
    PartyContactMethod,
    PartyDocument,
    PartyIdentifier,
    PartyRelationship,
    PartyRole,
    PartyRoleType,
)

User = get_user_model()


@override_settings(
    ROOT_URLCONF="django_project.workspace_urls",
    MEDIA_ROOT=tempfile.mkdtemp(),
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    },
)
class PartyUITests(WorkspaceTestCase):
    test_schema_name = f"party_ui_{uuid.uuid4().hex[:8]}"
    test_domain = f"party-ui-{uuid.uuid4().hex[:8]}.test.com"

    @classmethod
    def get_test_schema_name(cls):
        return cls.test_schema_name

    @classmethod
    def get_test_tenant_domain(cls):
        return cls.test_domain

    @classmethod
    def setup_tenant(cls, tenant):
        user, _ = User.objects.get_or_create(
            username="party-ui-owner",
            defaults={"email": "party-ui-owner@example.com"},
        )
        user.set_password("testpass123")
        user.save()
        tenant.name = f"party-ui-tenant-{uuid.uuid4().hex[:8]}"
        tenant.owner = user
        tenant.creator = user
        tenant.save()
        owner_role, _ = Role.objects.get_or_create(name="Owner")
        Membership.objects.get_or_create(
            user=user,
            company=tenant,
            defaults={"role": owner_role},
        )

    def setUp(self):
        super().setUp()
        self.start_active_trial()
        self.client = WorkspaceClient(self.tenant)
        self.factory = RequestFactory()
        self.user = User.objects.get(username="party-ui-owner")
        self.client.login(username="party-ui-owner", password="testpass123")

    def _login_workspace_user(self, username, role_name):
        user, _ = User.objects.get_or_create(
            username=username,
            defaults={"email": f"{username}@example.com"},
        )
        user.set_password("testpass123")
        user.save()
        role, _ = Role.objects.get_or_create(name=role_name)
        Membership.objects.update_or_create(
            user=user,
            company=self.tenant,
            defaults={"role": role},
        )
        self.client.logout()
        self.client.login(username=username, password="testpass123")
        return user

    def test_customer_status_change_records_actor_before_after_without_profile_values(
        self,
    ):
        from apps.orgs.audit import AuditLog

        party = Party.objects.create(
            display_name="Fictional status example",
            party_type="INDIVIDUAL",
            status="ACTIVE",
        )
        response = self.client.post(
            reverse("party:party_update", args=[party.pk]),
            {
                "display_name": party.display_name,
                "party_type": "INDIVIDUAL",
                "status": "INACTIVE",
            },
        )
        self.assertEqual(response.status_code, 302)
        audit = AuditLog.objects.get(
            company=self.tenant,
            object_id=party.pk,
            data__operation="PARTY_STATUS_CHANGE",
        )
        self.assertEqual(audit.user_id, self.user.pk)
        self.assertEqual(
            audit.data,
            {
                "operation": "PARTY_STATUS_CHANGE",
                "field": "status",
                "before": "ACTIVE",
                "after": "INACTIVE",
            },
        )

    def test_borrower_order_preserves_search_and_export(self):
        a = Party.objects.create(party_code="PX02", display_name="Sort A")
        b = Party.objects.create(party_code="PX01", display_name="Sort B")
        url = reverse("party:party_list")
        for sort, expected in (
            ("name", [a, b]),
            ("name_desc", [b, a]),
            ("code", [b, a]),
            ("code_desc", [a, b]),
            ("newest", [b, a]),
            ("oldest", [a, b]),
            ("invalid", [a, b]),
        ):
            response = self.client.get(url, {"q": "Sort ", "sort": sort})
            self.assertEqual(list(response.context["page_obj"]), expected)
            self.assertContains(response, 'id="party-sort"', count=1)
        response = self.client.get(
            url, {"q": "Sort", "sort": "newest", "_export": "csv"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertLess(
            response.content.index(b"PX01"), response.content.index(b"PX02")
        )

    def test_party_list_search_displays_party(self):
        Party.objects.create(party_code="P1001", display_name="Asha Traders")

        response = self.client.get(reverse("party:party_list"), {"q": "Asha"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Asha Traders")
        self.assertContains(response, "P1001")

    def test_party_loan_pages_sort_dates_and_preserve_complete_totals(self):
        from apps.tenant_apps.loans.models import LoanLicense, LoanSeries, PawnLoan
        from apps.tenant_apps.loans.tests.factories import ensure_test_product_version

        party = Party.objects.create(display_name="Many loans")
        other = Party.objects.create(display_name="Other borrower")
        license = LoanLicense.objects.create(
            workspace=self.tenant,
            name="History",
            license_number="HISTORY",
            issued_on=date(2026, 1, 1),
            expires_on=date(2027, 1, 1),
        )
        series = LoanSeries.objects.create(license=license, name="History", code="H")
        product = ensure_test_product_version(self.tenant)
        groups = {}
        for state in ("ACTIVE", "CLOSED"):
            groups[state] = [
                PawnLoan.objects.create(
                    workspace=self.tenant,
                    license=license,
                    series=series,
                    borrower=party,
                    product_version=product,
                    loan_number=f"{state}-{number:03}",
                    state=state,
                    principal_amount=100,
                    monthly_interest_rate=2,
                    tenure_months=12,
                    loan_date=date(2026, 1, 1) + timedelta(days=(number * 7) % 13),
                )
                for number in range(41)
            ]
        PawnLoan.objects.create(
            workspace=self.tenant,
            license=license,
            series=series,
            borrower=other,
            product_version=product,
            loan_number="OTHER-BORROWER",
            state="ACTIVE",
            principal_amount=100,
            monthly_interest_rate=2,
            tenure_months=12,
        )
        url = reverse("party:party_detail", args=[party.pk])
        from apps.tenant_apps.loans.selectors.loan_summary import LoanSummary

        balance = SimpleNamespace(
            total_due=Decimal("100"),
            fees_outstanding=Decimal("0"),
            principal_outstanding=Decimal("90"),
            interest_outstanding=Decimal("10"),
        )
        summary = LoanSummary(balance, 5, 1, "Monthly coverage", "Collection")
        with patch(
            "apps.tenant_apps.loans.selectors.party_history.get_active_loan_servicing_position",
            return_value=summary,
        ):
            for sort, active_page, closed_page in (
                ("newest", 1, 1),
                ("newest", 2, 2),
                ("oldest", 2, 3),
            ):
                with self.subTest(
                    sort=sort, active_page=active_page, closed_page=closed_page
                ):
                    response = self.client.get(
                        url,
                        {
                            "tab": "loans",
                            "loan_sort": sort,
                            "active_page": active_page,
                            "closed_page": closed_page,
                        },
                    )
                    self.assertEqual(response.status_code, 200)
                    history = response.context["loan_history"]
                    self.assertEqual(
                        history["counts"]["active_outstanding"], Decimal("4100")
                    )
                    self.assertEqual(
                        history["counts"]["active_principal"], Decimal("3690")
                    )
                    self.assertEqual(
                        history["counts"]["active_interest"], Decimal("410")
                    )
                    self.assertEqual(history["counts"]["active_fees"], Decimal("0"))
                    self.assertContains(response, "Principal outstanding")
                    self.assertContains(response, "Interest pending")
                    self.assertContains(
                        response,
                        f"borrower={party.pk}&amp;state=ACTIVE&amp;records=ordinary&amp;export=xlsx",
                    )
                    self.assertEqual(history["counts"]["active_loans"], 41)
                    for kind, state, number in (
                        ("active", "ACTIVE", active_page),
                        ("closed", "CLOSED", closed_page),
                    ):
                        ordered = sorted(
                            groups[state],
                            key=lambda loan: (loan.loan_date, loan.pk),
                            reverse=sort == "newest",
                        )
                        self.assertEqual(
                            [row.pk for row in history[f"{kind}_loans"]],
                            [
                                loan.pk
                                for loan in ordered[(number - 1) * 20 : number * 20]
                            ],
                        )
                    self.assertContains(
                        response,
                        f"loan_sort={sort}&amp;closed_page={closed_page}&amp;active_page=",
                    )
                    self.assertContains(
                        response,
                        f"loan_sort={sort}&amp;active_page={active_page}&amp;closed_page=",
                    )
                    self.assertNotContains(response, "OTHER-BORROWER")
                    self.assertContains(response, 'aria-current="page"')
            response = self.client.get(
                url,
                {
                    "tab": "loans",
                    "loan_sort": "-principal_amount",
                    "active_page": "nonsense",
                    "closed_page": "999",
                },
            )
            history = response.context["loan_history"]
            self.assertEqual(history["sort"], "newest")
            self.assertEqual(history["active_page"].number, 1)
            self.assertEqual(history["closed_page"].number, 3)
            self.assertContains(response, "Showing 1–20 of 41 active loans")
            self.assertContains(response, "Showing 41–41 of 41 closed loans")

    def test_party_empty_loan_pages_are_safe(self):
        party = Party.objects.create(display_name="No loans")
        response = self.client.get(
            reverse("party:party_detail", args=[party.pk]),
            {
                "tab": "loans",
                "active_page": "-1",
                "closed_page": "0",
                "loan_sort": "oldest",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Showing 0–0 of 0 active loans")
        self.assertContains(response, "No closed loans found.")
        self.assertNotContains(response, 'aria-label="Active loan pages"')
        self.assertNotContains(response, 'aria-label="Closed loan pages"')

    def test_native_partial_matches_filtered_page_without_shell(self):
        Party.objects.create(party_code="P1001", display_name="Asha & Sons")
        Party.objects.create(party_code="P1002", display_name="Other customer")
        response = self.client.get(
            reverse("party:party_list"),
            {"q": "Asha &"},
            HTTP_HX_REQUEST="true",
            HTTP_HX_TARGET="party-results",
        )
        self.assertContains(response, "Asha &amp; Sons")
        self.assertNotContains(response, "Other customer")
        self.assertNotContains(response, "<html")
        self.assertNotContains(response, 'party-search-form" method')
        self.assertEqual(response["X-Rokkad-Fragment"], "party-results")
        self.assertIn("no-store", response["Cache-Control"])
        self.assertIn("HX-Request", response["Vary"])

    def test_history_restore_and_other_targets_receive_full_document(self):
        for extra in (
            {"HTTP_HX_HISTORY_RESTORE_REQUEST": "true"},
            {"HTTP_HX_BOOSTED": "true"},
            {"HTTP_HX_TARGET": "other"},
        ):
            headers = dict(HTTP_HX_REQUEST="true", HTTP_HX_TARGET="party-results")
            headers.update(extra)
            response = self.client.get(reverse("party:party_list"), **headers)
            self.assertContains(response, "<html")
            self.assertNotIn("X-Rokkad-Fragment", response)

    def test_fragment_keeps_permission_checks(self):
        user = self._login_workspace_user("fragment-noaccess", "NoAccess")
        request = self.factory.get(
            reverse("party:party_list"),
            HTTP_HX_REQUEST="true",
            HTTP_HX_TARGET="party-results",
        )
        request.user, request.workspace = user, self.tenant
        with self.assertRaises(PermissionDenied):
            party_views.party_list(request)

    def test_fragment_cannot_bypass_login(self):
        self.client.logout()
        response = self.client.get(
            reverse("party:party_list"),
            HTTP_HX_REQUEST="true",
            HTTP_HX_TARGET="party-results",
        )
        self.assertEqual(response.status_code, 302)
        self.assertNotIn("X-Rokkad-Fragment", response)

    def test_hindi_page_and_partial_preserve_customer_names(self):
        Party.objects.create(party_code="P1001", display_name="Asha Traders")
        from django.utils.translation import override

        with override("hi"):
            request = self.factory.get(
                reverse("party:party_list"),
                HTTP_HX_REQUEST="true",
                HTTP_HX_TARGET="party-results",
            )
            request.user, request.workspace = self.user, self.tenant
            response = party_views.party_list(request)
        self.assertContains(response, "Asha Traders")
        self.assertContains(response, "संपर्क")
        self.assertNotContains(response, "No phone recorded")

    def test_pagination_preserves_encoded_search(self):
        for number in range(51):
            Party.objects.create(
                party_code=f"P{number:04d}", display_name=f"A & B {number}"
            )
        response = self.client.get(reverse("party:party_list"), {"q": "A & B"})
        self.assertContains(response, "q=A+%26+B")
        self.assertContains(response, "page=2")

    def test_party_list_allows_member_with_view_permission(self):
        Party.objects.create(party_code="P1001", display_name="Asha Traders")
        self._login_workspace_user("party-ui-member", "Member")

        response = self.client.get(reverse("party:party_list"), {"q": "Asha"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Asha Traders")

    def test_party_list_denies_role_without_view_permission(self):
        user = self._login_workspace_user("party-ui-noaccess", "NoAccess")
        request = self.factory.get(reverse("party:party_list"))
        request.user = user
        request.workspace = self.tenant

        with self.assertRaises(PermissionDenied):
            party_views.party_list(request)

    def test_party_list_csv_export_uses_current_filters(self):
        borrower = PartyRoleType.objects.create(key="BORROWER", label="Borrower")
        asha = Party.objects.create(
            party_code="P1001",
            display_name="Asha Traders",
            primary_phone="+919999999999",
        )
        PartyRole.objects.create(party=asha, role_type=borrower)
        Party.objects.create(party_code="P1002", display_name="Bala Supplies")

        response = self.client.get(
            reverse("party:party_list"),
            {"q": "Asha", "role": "BORROWER", "_export": "csv"},
        )

        content = response.content.decode("utf-8")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/csv")
        self.assertIn(
            'attachment; filename="parties.csv"', response["Content-Disposition"]
        )
        self.assertIn("party_code", content)
        self.assertIn("active_roles", content)
        self.assertIn("P1001", content)
        self.assertIn("Asha Traders", content)
        self.assertIn("Borrower", content)
        self.assertNotIn("P1002", content)

    def test_party_list_export_denies_member_without_export_permission(self):
        Party.objects.create(party_code="P1001", display_name="Asha Traders")
        user = self._login_workspace_user("party-ui-export-member", "Member")
        request = self.factory.get(reverse("party:party_list"), {"_export": "csv"})
        request.user = user
        request.workspace = self.tenant

        with self.assertRaisesMessage(
            PermissionDenied, "Party export permission is required."
        ):
            party_views.party_list(request)

    def test_party_list_xlsx_export_returns_spreadsheet(self):
        Party.objects.create(party_code="P1001", display_name="Asha Traders")

        response = self.client.get(
            reverse("party:party_list"),
            {"_export": "xlsx"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response["Content-Type"],
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        self.assertIn(
            'attachment; filename="parties.xlsx"', response["Content-Disposition"]
        )
        self.assertGreater(len(response.content), 0)

    def test_party_create_sets_audit_fields(self):
        response = self.client.post(
            reverse("party:party_create"),
            {
                "party_type": Party.PartyType.ORGANIZATION,
                "display_name": "Mehta Supplies",
                "legal_name": "",
                "primary_phone": "",
                "primary_email": "",
                "tax_pan": "",
                "gstin": "",
                "risk_level": "",
                "status": Party.PartyStatus.ACTIVE,
            },
        )

        party = Party.objects.get(display_name="Mehta Supplies")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(party.party_code, "P-000001")
        self.assertEqual(party.created_by, self.user)
        self.assertEqual(party.updated_by, self.user)

    def test_customer_photo_create_edit_preview_and_invalid_replacement(self):
        import io
        from PIL import Image

        def photo(color):
            data = io.BytesIO()
            Image.new("RGB", (8, 8), color).save(data, format="JPEG")
            return SimpleUploadedFile(
                "customer-photo.jpg", data.getvalue(), content_type="image/jpeg"
            )

        values = {
            "display_name": "Camera example",
            "party_type": "INDIVIDUAL",
            "status": "ACTIVE",
        }
        response = self.client.post(
            reverse("party:party_create"), {**values, "profile_photo": photo("blue")}
        )
        self.assertEqual(response.status_code, 302)
        party = Party.objects.get(display_name="Camera example")
        first = party.profile_photo.name
        edit = reverse("party:party_update", args=[party.pk])
        page = self.client.get(edit)
        self.assertContains(page, "data-customer-photo")
        self.assertContains(
            page,
            reverse("workspace_party:party_photo", args=[self.tenant.slug, party.pk]),
        )
        self.assertNotContains(page, party.profile_photo.url)
        response = self.client.post(edit, {**values, "profile_photo": photo("red")})
        self.assertEqual(response.status_code, 302)
        party.refresh_from_db()
        self.assertNotEqual(first, party.profile_photo.name)
        replacement = party.profile_photo.name
        response = self.client.post(
            edit,
            {
                **values,
                "profile_photo": SimpleUploadedFile(
                    "bad.jpg", b"not an image", content_type="image/jpeg"
                ),
            },
        )
        self.assertContains(response, 'href="#id_profile_photo"')
        party.refresh_from_db()
        self.assertEqual(party.profile_photo.name, replacement)

    def test_customer_identity_error_targets_and_loan_handoff(self):
        party = Party.objects.create(display_name="Identity example")
        response = self.client.post(
            reverse("party:party_identifier_add", args=[party.pk]),
            {"identifier_type": "PAN", "value": ""},
        )
        self.assertContains(response, 'href="#identity_value"')
        self.assertContains(response, 'id="identity_expires_on"')
        self.assertContains(response, 'id="document_expires_on"')
        self.assertContains(response, "?party=" + str(party.pk))
        self.assertFalse(party.identifiers.exists())

    def test_customer_entry_errors_retain_input_and_link_to_controls(self):
        response = self.client.post(
            reverse("party:party_create"),
            {
                "party_type": "INDIVIDUAL",
                "display_name": "Asha <Example>",
                "primary_phone": "bad-number",
                "status": "ACTIVE",
                "party_code": "kept-code",
                "primary_email": "retained@example.com",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'href="#id_primary_phone"')
        self.assertContains(response, 'id="form-errors"')
        self.assertContains(response, 'aria-invalid="true"')
        self.assertContains(response, 'id="id_primary_phone_error"')
        self.assertContains(response, 'value="Asha &lt;Example&gt;"')
        self.assertContains(response, 'value="retained@example.com"')
        self.assertContains(response, 'value="bad-number"')
        self.assertContains(response, '<input type="tel" name="primary_phone"')
        self.assertContains(response, "choose it again before saving")
        self.assertIn("no-store", response["Cache-Control"])
        self.assertFalse(Party.objects.filter(party_code="KEPT-CODE").exists())

    def test_empty_customer_submission_shows_required_errors(self):
        response = self.client.post(reverse("party:party_create"), {})
        self.assertContains(response, 'href="#id_display_name"')
        self.assertContains(response, 'hx-history="false"')
        self.assertTrue(response.context["form"].is_bound)

    def test_customer_entry_hindi_and_all_edit_values_remain_available(self):
        from django.utils.translation import override

        party = Party.objects.create(
            party_code="KEEP-EDIT",
            display_name="Original Name",
            risk_level="REVIEW",
            credit_hold=True,
            status="BLOCKED",
            tax_pan="ABCDE1234F",
        )
        with override("hi"):
            request = self.factory.get(reverse("party:party_update", args=[party.pk]))
            request.user, request.workspace = self.user, self.tenant
            response = party_views.party_update(request, party.pk)
        self.assertContains(response, "ग्राहक का नाम")
        self.assertContains(response, "Original Name")
        self.assertContains(response, 'value="ABCDE1234F"')
        self.assertContains(response, 'value="REVIEW"')
        self.assertContains(response, 'value="BLOCKED" selected')
        self.assertContains(response, 'id="id_credit_hold" checked')
        self.assertContains(response, '<details class="border rounded p-3 mt-2" open>')

    def test_party_create_allows_member_with_create_permission(self):
        self._login_workspace_user("party-ui-create-member", "Member")

        response = self.client.post(
            reverse("party:party_create"),
            {
                "party_type": Party.PartyType.ORGANIZATION,
                "display_name": "Member Created Party",
                "legal_name": "",
                "primary_phone": "",
                "primary_email": "",
                "tax_pan": "",
                "gstin": "",
                "risk_level": "",
                "status": Party.PartyStatus.ACTIVE,
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Party.objects.filter(display_name="Member Created Party").exists()
        )

    def test_party_create_denies_role_without_create_permission(self):
        user = self._login_workspace_user("party-ui-create-noaccess", "NoAccess")
        request = self.factory.post(reverse("party:party_create"))
        request.user = user
        request.workspace = self.tenant

        with self.assertRaises(PermissionDenied):
            party_views.party_create(request)

    def test_party_create_preserves_manual_code(self):
        response = self.client.post(
            reverse("party:party_create"),
            {
                "party_code": "custom-100",
                "party_type": Party.PartyType.ORGANIZATION,
                "display_name": "Custom Code Party",
                "legal_name": "",
                "primary_phone": "",
                "primary_email": "",
                "tax_pan": "",
                "gstin": "",
                "risk_level": "",
                "status": Party.PartyStatus.ACTIVE,
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertTrue(Party.objects.filter(party_code="CUSTOM-100").exists())

    def test_party_create_saves_textual_relation(self):
        response = self.client.post(
            reverse("party:party_create"),
            {
                "party_type": Party.PartyType.INDIVIDUAL,
                "display_name": "Relation Party",
                "legal_name": "",
                "relation_label": Party.RelationLabel.SON_OF,
                "relation_name": "Kumar",
                "primary_phone": "",
                "primary_email": "",
                "tax_pan": "",
                "gstin": "",
                "risk_level": "",
                "status": Party.PartyStatus.ACTIVE,
            },
        )
        party = Party.objects.get(display_name="Relation Party")

        self.assertEqual(response.status_code, 302)
        self.assertTrue(party.party_code.startswith("P-"))
        self.assertEqual(party.relation_label, Party.RelationLabel.SON_OF)
        self.assertEqual(party.relation_name, "Kumar")
        self.assertEqual(party.relation_display, "S/o Kumar")

    def test_party_relation_label_and_name_are_required_together(self):
        response = self.client.post(
            reverse("party:party_create"),
            {
                "party_code": "p1016",
                "party_type": Party.PartyType.INDIVIDUAL,
                "display_name": "Invalid Relation Party",
                "legal_name": "",
                "relation_label": Party.RelationLabel.CARE_OF,
                "relation_name": "",
                "primary_phone": "",
                "primary_email": "",
                "tax_pan": "",
                "gstin": "",
                "risk_level": "",
                "status": Party.PartyStatus.ACTIVE,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "Relation label and related person name must be entered together.",
        )
        self.assertFalse(Party.objects.filter(party_code="P1016").exists())

    def test_party_detail_has_no_retired_accounting_tab(self):
        party = Party.objects.create(party_code="P1003", display_name="Nira Retail")

        response = self.client.get(reverse("party:party_detail", args=[party.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Accounts / Ledger")
        self.assertNotContains(response, "account mappings")
        self.assertContains(response, "Add photo")
        self.assertContains(response, "Merge")

    def test_viewer_sees_customer_records_without_edit_controls(self):
        party = Party.objects.create(
            party_code="VIEW-ONLY", display_name="Read-only customer"
        )
        PartyAddress.objects.create(
            party=party, line1="Existing address", city="Chennai"
        )
        self._login_workspace_user("party-ui-detail-viewer", "Viewer")
        response = self.client.get(
            reverse("party:party_detail", args=[party.pk]), {"tab": "merge"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["active_tab"], "overview")
        self.assertContains(response, "Existing address")
        self.assertContains(response, 'id="tab-loans"')
        self.assertContains(response, 'id="tab-kyc"')
        self.assertNotContains(response, 'id="party-photo-editor"')
        self.assertNotContains(response, 'id="tab-merge"')
        for route in (
            "party_update",
            "party_role_add",
            "party_contact_add",
            "party_address_add",
            "party_relationship_add",
            "party_merge",
        ):
            with self.subTest(route=route):
                self.assertNotContains(
                    response,
                    reverse(
                        "workspace_party:" + route, args=[self.tenant.slug, party.pk]
                    ),
                )
        denied = self.client.post(
            reverse("party:party_contact_add", args=[party.pk]), {}
        )
        self.assertEqual(denied.status_code, 403)

    def test_party_update_allows_member_with_edit_permission(self):
        party = Party.objects.create(party_code="P1018", display_name="Editable Party")
        self._login_workspace_user("party-ui-edit-member", "Member")

        response = self.client.post(
            reverse("party:party_update", args=[party.pk]),
            {
                "party_code": "P1018",
                "party_type": Party.PartyType.ORGANIZATION,
                "display_name": "Member Edited Party",
                "legal_name": "",
                "primary_phone": "",
                "primary_email": "",
                "tax_pan": "",
                "gstin": "",
                "risk_level": "",
                "status": Party.PartyStatus.ACTIVE,
            },
        )

        party.refresh_from_db()
        self.assertEqual(response.status_code, 302)
        self.assertEqual(party.display_name, "Member Edited Party")

    def test_party_update_denies_role_without_edit_permission(self):
        party = Party.objects.create(party_code="P1019", display_name="Locked Party")
        user = self._login_workspace_user("party-ui-edit-noaccess", "NoAccess")
        request = self.factory.get(reverse("party:party_update", args=[party.pk]))
        request.user = user
        request.workspace = self.tenant

        with self.assertRaises(PermissionDenied):
            party_views.party_update(request, party.pk)

    def test_party_role_add_and_end(self):
        party = Party.objects.create(party_code="P1004", display_name="Ravi")
        role_type = PartyRoleType.objects.create(key="CUSTOMER", label="Customer")

        add_response = self.client.post(
            reverse("party:party_role_add", args=[party.pk]),
            {
                "role_type": role_type.pk,
                "segment": "RETAIL",
                "effective_from": "",
                "effective_to": "",
                "status": PartyRole.RoleStatus.ACTIVE,
            },
        )

        role = PartyRole.objects.get(party=party, role_type=role_type)
        self.assertEqual(add_response.status_code, 302)
        self.assertEqual(role.segment, "RETAIL")
        self.assertEqual(role.status, PartyRole.RoleStatus.ACTIVE)

        end_response = self.client.post(
            reverse("party:party_role_end", args=[party.pk, role.pk])
        )
        role.refresh_from_db()

        self.assertEqual(end_response.status_code, 302)
        self.assertEqual(role.status, PartyRole.RoleStatus.ENDED)
        self.assertIsNotNone(role.effective_to)

    def test_role_mutations_deny_role_without_edit_permission(self):
        party = Party.objects.create(party_code="P1028", display_name="Locked Role")
        role_type = PartyRoleType.objects.create(
            key="LOCKED_CUSTOMER",
            label="Locked Customer",
        )
        role = PartyRole.objects.create(party=party, role_type=role_type)
        user = self._login_workspace_user("party-ui-role-noaccess", "NoAccess")

        add_request = self.factory.post(
            reverse("party:party_role_add", args=[party.pk])
        )
        add_request.user = user
        add_request.workspace = self.tenant
        with self.assertRaises(PermissionDenied):
            party_views.party_role_add(add_request, party.pk)

        end_request = self.factory.post(
            reverse("party:party_role_end", args=[party.pk, role.pk])
        )
        end_request.user = user
        end_request.workspace = self.tenant
        with self.assertRaises(PermissionDenied):
            party_views.party_role_end(end_request, party.pk, role.pk)

    def test_profile_photo_upload_and_remove(self):
        party = Party.objects.create(party_code="P1005", display_name="Photo Party")
        image = SimpleUploadedFile(
            "avatar.gif",
            b"GIF87a\x01\x00\x01\x00\x80\x01\x00\x00\x00\x00ccc,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;",
            content_type="image/gif",
        )

        upload_response = self.client.post(
            reverse("party:party_photo_update", args=[party.pk]),
            {"profile_photo": image},
        )
        party.refresh_from_db()

        self.assertEqual(upload_response.status_code, 302)
        self.assertTrue(party.profile_photo)

        remove_response = self.client.post(
            reverse("party:party_photo_remove", args=[party.pk])
        )
        party.refresh_from_db()

        self.assertEqual(remove_response.status_code, 302)
        self.assertFalse(party.profile_photo)

    def test_gallery_preserves_uploads_and_changes_default(self):
        party = Party.objects.create(
            party_code="GALLERY", display_name="Gallery customer"
        )
        image_bytes = b"GIF87a\x01\x00\x01\x00\x80\x01\x00\x00\x00\x00ccc,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;"
        for index in range(2):
            response = self.client.post(
                reverse("party:party_photo_update", args=[party.pk]),
                {
                    "profile_photo": SimpleUploadedFile(
                        f"photo{index}.gif", image_bytes, content_type="image/gif"
                    )
                },
            )
            self.assertEqual(response.status_code, 302)
        first, second = list(party.photos.order_by("pk"))
        party.refresh_from_db()
        self.assertEqual(party.profile_photo.name, second.file.name)
        detail = self.client.get(reverse("party:party_detail", args=[party.pk]))
        self.assertContains(detail, "Use as default")
        response = self.client.post(
            reverse("party:party_photo_default", args=[party.pk, first.pk])
        )
        self.assertEqual(response.status_code, 302)
        party.refresh_from_db()
        self.assertEqual(party.profile_photo.name, first.file.name)
        response = self.client.post(
            reverse("party:party_gallery_photo_remove", args=[party.pk, first.pk])
        )
        self.assertEqual(response.status_code, 302)
        party.refresh_from_db()
        self.assertEqual(party.profile_photo.name, second.file.name)
        self.assertEqual(party.photos.count(), 1)
        self.assertTrue(first.file.storage.exists(first.file.name))
        other = Party.objects.create(display_name="Different customer")
        self.assertEqual(
            self.client.post(
                reverse("party:party_photo_default", args=[other.pk, second.pk])
            ).status_code,
            404,
        )
        self._login_workspace_user("gallery-viewer", "Viewer")
        self.assertEqual(
            self.client.post(
                reverse("party:party_photo_default", args=[party.pk, second.pk])
            ).status_code,
            403,
        )

    def test_camera_rejects_non_image_data(self):
        party = Party.objects.create(party_code="BADPHOTO", display_name="No image")
        response = self.client.post(
            reverse("party:party_photo_update", args=[party.pk]),
            {"image_data": "data:image/jpeg;base64,aGVsbG8="},
        )
        self.assertEqual(response.status_code, 200)
        party.refresh_from_db()
        self.assertFalse(party.profile_photo)
        self.assertFalse(party.photos.exists())

    def test_borrower_label_uses_one_default_address_and_contact(self):
        from apps.tenant_apps.party.widgets import PartyAutocompleteWidget

        party = Party.objects.create(party_code="SEARCH", display_name="Borrower")
        PartyAddress.objects.create(
            party=party, address_type="HOME", line1="Home street", is_default=True
        )
        PartyAddress.objects.create(
            party=party, address_type="WORK", line1="Work street", is_default=True
        )
        PartyContactMethod.objects.create(
            party=party, contact_type="MOBILE", value="+919999999999", is_primary=True
        )
        widget = PartyAutocompleteWidget()
        customer = widget.get_queryset().get(pk=party.pk)
        with self.assertNumQueries(0):
            label = widget.label_from_instance(customer)
        self.assertIn("Home street", label)
        self.assertIn("+919999999999", label)
        self.assertNotIn("Work street", label)

    def test_profile_photo_can_be_saved_from_camera_capture_data(self):
        party = Party.objects.create(party_code="P1017", display_name="Camera Party")
        import base64

        image_data = (
            "data:image/gif;base64,"
            + base64.b64encode(
                b"GIF87a\x01\x00\x01\x00\x80\x01\x00\x00\x00\x00ccc,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;"
            ).decode()
        )

        response = self.client.post(
            reverse("party:party_photo_update", args=[party.pk]),
            {"image_data": image_data},
        )
        party.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertTrue(party.profile_photo)

    def test_profile_photo_mutations_deny_role_without_edit_permission(self):
        party = Party.objects.create(party_code="P1021", display_name="Locked Photo")
        user = self._login_workspace_user("party-ui-photo-noaccess", "NoAccess")

        update_request = self.factory.post(
            reverse("party:party_photo_update", args=[party.pk])
        )
        update_request.user = user
        update_request.workspace = self.tenant
        with self.assertRaises(PermissionDenied):
            party_views.party_profile_photo_update(update_request, party.pk)

        remove_request = self.factory.post(
            reverse("party:party_photo_remove", args=[party.pk])
        )
        remove_request.user = user
        remove_request.workspace = self.tenant
        with self.assertRaises(PermissionDenied):
            party_views.party_profile_photo_remove(remove_request, party.pk)

    def test_primary_contacts_sync_to_party_fields_and_delete_clears(self):
        party = Party.objects.create(party_code="P1006", display_name="Contact Party")

        first_response = self.client.post(
            reverse("party:party_contact_add", args=[party.pk]),
            {
                "contact_type": PartyContactMethod.ContactType.MOBILE,
                "label": "Main",
                "value": "9999999999",
                "is_primary": "on",
            },
        )
        first = PartyContactMethod.objects.get(value="+919999999999")
        party.refresh_from_db()

        self.assertEqual(first_response.status_code, 302)
        self.assertTrue(first.is_primary)
        self.assertEqual(first.value, "+919999999999")
        self.assertEqual(party.primary_phone, "+919999999999")

        second_response = self.client.post(
            reverse("party:party_contact_add", args=[party.pk]),
            {
                "contact_type": PartyContactMethod.ContactType.MOBILE,
                "label": "Alt",
                "value": "8888888888",
                "is_primary": "on",
            },
        )
        first.refresh_from_db()
        second = PartyContactMethod.objects.get(value="+918888888888")
        party.refresh_from_db()

        self.assertEqual(second_response.status_code, 302)
        self.assertFalse(first.is_primary)
        self.assertTrue(second.is_primary)
        self.assertEqual(party.primary_phone, "+918888888888")

        delete_response = self.client.post(
            reverse("party:party_contact_delete", args=[party.pk, second.pk])
        )
        party.refresh_from_db()

        self.assertEqual(delete_response.status_code, 302)
        self.assertEqual(party.primary_phone, "")

    def test_contact_mutations_deny_role_without_edit_permission(self):
        party = Party.objects.create(party_code="P1022", display_name="Locked Contact")
        contact = PartyContactMethod.objects.create(
            party=party,
            contact_type=PartyContactMethod.ContactType.EMAIL,
            value="locked@example.com",
        )
        user = self._login_workspace_user("party-ui-contact-noaccess", "NoAccess")

        save_request = self.factory.post(
            reverse("party:party_contact_add", args=[party.pk])
        )
        save_request.user = user
        save_request.workspace = self.tenant
        with self.assertRaises(PermissionDenied):
            party_views.party_contact_save(save_request, party.pk)

        delete_request = self.factory.post(
            reverse("party:party_contact_delete", args=[party.pk, contact.pk])
        )
        delete_request.user = user
        delete_request.workspace = self.tenant
        with self.assertRaises(PermissionDenied):
            party_views.party_contact_delete(delete_request, party.pk, contact.pk)

    def test_phone_entry_and_display_keep_canonical_storage_and_legacy_values(self):
        payload = {
            "party_type": Party.PartyType.INDIVIDUAL,
            "display_name": "Phone formatting",
            "primary_phone": "98765 43210",
            "status": Party.PartyStatus.ACTIVE,
        }
        response = self.client.post(reverse("party:party_create"), payload)
        self.assertEqual(response.status_code, 302)
        party = Party.objects.get(display_name="Phone formatting")
        self.assertEqual(party.primary_phone, "+919876543210")
        edit = self.client.get(reverse("party:party_update", args=[party.pk]))
        self.assertContains(edit, 'value="+91 98765 43210"')
        self.assertContains(edit, 'autocomplete="tel"')
        detail = self.client.get(reverse("party:party_detail", args=[party.pk]))
        self.assertContains(detail, "+91 98765 43210")
        self.assertContains(
            self.client.get(reverse("party:party_list")), "+91 98765 43210"
        )
        payload["primary_phone"] = "123"
        rejected = self.client.post(
            reverse("party:party_update", args=[party.pk]), payload
        )
        self.assertEqual(rejected.status_code, 200)
        self.assertContains(rejected, "Enter a valid phone number")
        party.refresh_from_db()
        self.assertEqual(party.primary_phone, "+919876543210")
        Party.objects.filter(pk=party.pk).update(primary_phone="old number missing")
        legacy = self.client.get(reverse("party:party_update", args=[party.pk]))
        self.assertContains(legacy, 'value="old number missing"')
        party.refresh_from_db()
        self.assertEqual(party.primary_phone, "old number missing")

    def test_invalid_phone_contact_returns_form_error(self):
        party = Party.objects.create(party_code="P1011", display_name="Bad Phone")

        response = self.client.post(
            reverse("party:party_contact_add", args=[party.pk]),
            {
                "contact_type": PartyContactMethod.ContactType.MOBILE,
                "label": "Bad",
                "value": "123",
                "is_primary": "on",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Enter a valid phone number")
        self.assertFalse(PartyContactMethod.objects.filter(party=party).exists())

    def test_primary_email_syncs_to_party_field(self):
        party = Party.objects.create(party_code="P1007", display_name="Email Party")

        response = self.client.post(
            reverse("party:party_contact_add", args=[party.pk]),
            {
                "contact_type": PartyContactMethod.ContactType.EMAIL,
                "label": "Office",
                "value": "office@example.com",
                "is_primary": "on",
            },
        )
        party.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(party.primary_email, "office@example.com")

    def test_default_address_conflict_is_resolved_cleanly(self):
        party = Party.objects.create(party_code="P1008", display_name="Address Party")

        self.client.post(
            reverse("party:party_address_add", args=[party.pk]),
            {
                "address_type": PartyAddress.AddressType.BILLING,
                "line1": "First Street",
                "line2": "",
                "area": "",
                "city": "Chennai",
                "state": "TN",
                "postal_code": "600001",
                "country": "IN",
                "is_default": "on",
            },
        )
        self.client.post(
            reverse("party:party_address_add", args=[party.pk]),
            {
                "address_type": PartyAddress.AddressType.BILLING,
                "line1": "Second Street",
                "line2": "",
                "area": "",
                "city": "Chennai",
                "state": "TN",
                "postal_code": "600002",
                "country": "IN",
                "is_default": "on",
            },
        )

        addresses = PartyAddress.objects.filter(
            party=party,
            address_type=PartyAddress.AddressType.BILLING,
            is_default=True,
        )
        self.assertEqual(addresses.count(), 1)
        self.assertEqual(addresses.get().line1, "Second Street")

    def test_address_mutations_deny_role_without_edit_permission(self):
        party = Party.objects.create(party_code="P1023", display_name="Locked Address")
        address = PartyAddress.objects.create(
            party=party,
            address_type=PartyAddress.AddressType.BILLING,
            line1="Locked Street",
            city="Chennai",
            country="IN",
        )
        user = self._login_workspace_user("party-ui-address-noaccess", "NoAccess")

        save_request = self.factory.post(
            reverse("party:party_address_add", args=[party.pk])
        )
        save_request.user = user
        save_request.workspace = self.tenant
        with self.assertRaises(PermissionDenied):
            party_views.party_address_save(save_request, party.pk)

        delete_request = self.factory.post(
            reverse("party:party_address_delete", args=[party.pk, address.pk])
        )
        delete_request.user = user
        delete_request.workspace = self.tenant
        with self.assertRaises(PermissionDenied):
            party_views.party_address_delete(delete_request, party.pk, address.pk)

    def test_duplicate_identifier_type_returns_form_error(self):
        party = Party.objects.create(party_code="P1009", display_name="KYC Party")
        PartyIdentifier.objects.create(
            party=party,
            identifier_type=PartyIdentifier.IdentifierType.PAN,
            value="ABCDE1234F",
        )

        response = self.client.post(
            reverse("party:party_identifier_add", args=[party.pk]),
            {
                "identifier_type": PartyIdentifier.IdentifierType.PAN,
                "value": "ZZZZZ9999Z",
                "masked_value": "",
                "expires_on": "",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "This party already has an identifier of this type.",
        )
        self.assertEqual(PartyIdentifier.objects.filter(party=party).count(), 1)

    def test_identifier_mutations_deny_role_without_edit_permission(self):
        party = Party.objects.create(
            party_code="P1024", display_name="Locked Identifier"
        )
        identifier = PartyIdentifier.objects.create(
            party=party,
            identifier_type=PartyIdentifier.IdentifierType.PAN,
            value="ABCDE1234F",
        )
        user = self._login_workspace_user("party-ui-identifier-noaccess", "NoAccess")

        save_request = self.factory.post(
            reverse("party:party_identifier_add", args=[party.pk])
        )
        save_request.user = user
        save_request.workspace = self.tenant
        with self.assertRaises(PermissionDenied):
            party_views.party_identifier_save(save_request, party.pk)

        delete_request = self.factory.post(
            reverse("party:party_identifier_delete", args=[party.pk, identifier.pk])
        )
        delete_request.user = user
        delete_request.workspace = self.tenant
        with self.assertRaises(PermissionDenied):
            party_views.party_identifier_delete(delete_request, party.pk, identifier.pk)

    def test_document_upload_can_link_to_identifier(self):
        party = Party.objects.create(party_code="P1010", display_name="Doc Party")
        identifier = PartyIdentifier.objects.create(
            party=party,
            identifier_type=PartyIdentifier.IdentifierType.GSTIN,
            value="29ABCDE1234F1Z5",
        )
        file = SimpleUploadedFile(
            "gst.txt",
            b"gst certificate",
            content_type="text/plain",
        )

        response = self.client.post(
            reverse("party:party_document_add", args=[party.pk]),
            {
                "document_type": PartyDocument.DocumentType.TAX,
                "title": "GST Certificate",
                "identifier": identifier.pk,
                "file": file,
                "expires_on": "",
            },
        )
        document = PartyDocument.objects.get(party=party)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(document.identifier, identifier)
        self.assertTrue(document.file)

    def test_document_mutations_deny_role_without_edit_permission(self):
        party = Party.objects.create(party_code="P1025", display_name="Locked Document")
        document = PartyDocument.objects.create(
            party=party,
            document_type=PartyDocument.DocumentType.OTHER,
            title="Locked Document",
        )
        user = self._login_workspace_user("party-ui-document-noaccess", "NoAccess")

        save_request = self.factory.post(
            reverse("party:party_document_add", args=[party.pk])
        )
        save_request.user = user
        save_request.workspace = self.tenant
        with self.assertRaises(PermissionDenied):
            party_views.party_document_save(save_request, party.pk)

        delete_request = self.factory.post(
            reverse("party:party_document_delete", args=[party.pk, document.pk])
        )
        delete_request.user = user
        delete_request.workspace = self.tenant
        with self.assertRaises(PermissionDenied):
            party_views.party_document_delete(delete_request, party.pk, document.pk)

    def test_party_relationship_add_edit_and_delete(self):
        party = Party.objects.create(party_code="P1012", display_name="Source Party")
        related = Party.objects.create(party_code="P1013", display_name="Related Party")

        add_response = self.client.post(
            reverse("party:party_relationship_add", args=[party.pk]),
            {
                "relationship_type": PartyRelationship.RelationshipType.CONTACT_PERSON,
                "to_party": related.pk,
                "notes": "Manager",
                "is_active": "on",
            },
        )
        relationship = PartyRelationship.objects.get(from_party=party, to_party=related)

        self.assertEqual(add_response.status_code, 302)
        self.assertEqual(
            relationship.relationship_type,
            PartyRelationship.RelationshipType.CONTACT_PERSON,
        )
        self.assertEqual(relationship.notes, "Manager")

        update_response = self.client.post(
            reverse(
                "party:party_relationship_update", args=[party.pk, relationship.pk]
            ),
            {
                "relationship_type": PartyRelationship.RelationshipType.AGENT,
                "to_party": related.pk,
                "notes": "Field agent",
                "is_active": "",
            },
        )
        relationship.refresh_from_db()

        self.assertEqual(update_response.status_code, 302)
        self.assertEqual(
            relationship.relationship_type, PartyRelationship.RelationshipType.AGENT
        )
        self.assertEqual(relationship.notes, "Field agent")
        self.assertFalse(relationship.is_active)

        delete_response = self.client.post(
            reverse("party:party_relationship_delete", args=[party.pk, relationship.pk])
        )

        self.assertEqual(delete_response.status_code, 302)
        self.assertFalse(PartyRelationship.objects.filter(pk=relationship.pk).exists())

    def test_relationship_mutations_deny_role_without_edit_permission(self):
        party = Party.objects.create(party_code="P1026", display_name="Locked Relation")
        related = Party.objects.create(party_code="P1027", display_name="Related Lock")
        relationship = PartyRelationship.objects.create(
            from_party=party,
            to_party=related,
            relationship_type=PartyRelationship.RelationshipType.CONTACT_PERSON,
        )
        user = self._login_workspace_user("party-ui-relationship-noaccess", "NoAccess")

        save_request = self.factory.post(
            reverse("party:party_relationship_add", args=[party.pk])
        )
        save_request.user = user
        save_request.workspace = self.tenant
        with self.assertRaises(PermissionDenied):
            party_views.party_relationship_save(save_request, party.pk)

        delete_request = self.factory.post(
            reverse("party:party_relationship_delete", args=[party.pk, relationship.pk])
        )
        delete_request.user = user
        delete_request.workspace = self.tenant
        with self.assertRaises(PermissionDenied):
            party_views.party_relationship_delete(
                delete_request,
                party.pk,
                relationship.pk,
            )

    def test_party_relationship_rejects_self_reference(self):
        party = Party.objects.create(party_code="P1014", display_name="Self Party")

        response = self.client.post(
            reverse("party:party_relationship_add", args=[party.pk]),
            {
                "relationship_type": PartyRelationship.RelationshipType.FAMILY,
                "to_party": party.pk,
                "notes": "",
                "is_active": "on",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Select a valid choice")
        self.assertFalse(PartyRelationship.objects.filter(from_party=party).exists())

    def test_merge_picker_loads_only_selected_options_and_search_assets(self):
        from apps.tenant_apps.party.widgets import PartyMergeAutocompleteWidget

        target = Party.objects.create(display_name="Picker target")
        source = Party.objects.create(display_name="Unselected duplicate")
        response = self.client.get(
            reverse("party:party_detail", args=[target.pk]), {"tab": "merge"}
        )
        field = response.context["merge_form"].fields["source_party"]
        self.assertIsInstance(field.widget, PartyMergeAutocompleteWidget)
        self.assertContains(response, field.widget.get_url())
        self.assertContains(response, "django-select2-heavy")
        self.assertContains(response, "django_select2/django_select2.js")
        self.assertNotIn(
            f'<option value="{source.pk}"',
            str(response.context["merge_form"]["source_party"]),
        )
        from django.core.cache import cache

        cache.clear()
        token = field.widget.field_id
        result = self.client.get(
            field.widget.get_url(), {"field_id": token, "term": "Unselected"}
        )
        self.assertEqual([item["id"] for item in result.json()["results"]], [source.pk])

    def test_merge_search_includes_inactive_and_blocked_but_excludes_target_and_archived(
        self,
    ):
        from django.core import signing
        from apps.tenant_apps.party.widgets import PartyAutocompleteWidget

        target = Party.objects.create(display_name="Duplicate target")
        inactive = Party.objects.create(
            display_name="Duplicate inactive",
            status="INACTIVE",
            party_code="DUP-I",
            primary_phone="+919999999999",
            relation_name="Ramesh",
            primary_email="duplicate@example.test",
        )
        blocked = Party.objects.create(
            display_name="Duplicate blocked", status="BLOCKED"
        )
        Party.objects.create(display_name="Duplicate archived", status="ARCHIVED")
        url = reverse(
            "workspace_party:party_merge_autocomplete",
            args=[self.tenant.slug, target.pk],
        )
        token = signing.dumps(url, salt=PartyAutocompleteWidget.token_salt)
        result = self.client.get(url, {"field_id": token, "term": "Duplicate"})
        self.assertEqual(result.status_code, 200)
        self.assertIn("no-store", result["Cache-Control"])
        self.assertEqual(
            {item["id"] for item in result.json()["results"]}, {inactive.pk, blocked.pk}
        )
        for term in ("DUP-I", "999999", "Ramesh", "duplicate@example"):
            with self.subTest(term=term):
                response = self.client.get(url, {"field_id": token, "term": term})
                self.assertEqual(
                    [item["id"] for item in response.json()["results"]], [inactive.pk]
                )
        borrower_url = reverse(
            "workspace_party:party_autocomplete", args=[self.tenant.slug]
        )
        borrower_token = signing.dumps(
            borrower_url, salt=PartyAutocompleteWidget.token_salt
        )
        self.assertEqual(
            self.client.get(
                borrower_url, {"field_id": borrower_token, "term": "Duplicate"}
            ).json()["results"],
            [
                {
                    "id": target.pk,
                    "text": PartyAutocompleteWidget().label_from_instance(target),
                }
            ],
        )

    def test_merge_search_tokens_are_bound_to_target_workspace_and_expiry(self):
        from django.core import signing
        from apps.tenant_apps.party.widgets import PartyAutocompleteWidget
        import time

        target = Party.objects.create(display_name="Token target")
        other = Party.objects.create(display_name="Other target")
        url = reverse(
            "workspace_party:party_merge_autocomplete",
            args=[self.tenant.slug, target.pk],
        )
        for signed_url in (
            reverse(
                "workspace_party:party_merge_autocomplete",
                args=[self.tenant.slug, other.pk],
            ),
            reverse(
                "workspace_party:party_merge_autocomplete",
                args=["another-workspace", target.pk],
            ),
            reverse("workspace_party:party_autocomplete", args=[self.tenant.slug]),
        ):
            token = signing.dumps(signed_url, salt=PartyAutocompleteWidget.token_salt)
            self.assertEqual(
                self.client.get(url, {"field_id": token, "term": "target"}).status_code,
                404,
            )
        self.assertEqual(
            self.client.get(url, {"field_id": "invalid", "term": "target"}).status_code,
            404,
        )
        token = signing.dumps(url, salt=PartyAutocompleteWidget.token_salt)
        with patch("django.core.signing.time.time", return_value=time.time() + 86401):
            self.assertEqual(
                self.client.get(url, {"field_id": token, "term": "target"}).status_code,
                404,
            )

    def test_merge_search_and_post_reject_other_workspace_parties(self):
        from django.core import signing
        from apps.orgs.models import Company
        from apps.tenancy.context import without_workspace_context, workspace_context
        from apps.tenant_apps.party.widgets import PartyAutocompleteWidget

        target = Party.objects.create(display_name="Scoped target")
        other_workspace = Company.objects.create(
            name="Other merge workspace", owner=self.user, creator=self.user
        )
        with without_workspace_context(), workspace_context(other_workspace.pk):
            foreign = Party.objects.create(display_name="Foreign duplicate")
        url = reverse(
            "workspace_party:party_merge_autocomplete",
            args=[self.tenant.slug, target.pk],
        )
        token = signing.dumps(url, salt=PartyAutocompleteWidget.token_salt)
        self.assertEqual(
            self.client.get(url, {"field_id": token, "term": "Foreign"}).json()[
                "results"
            ],
            [],
        )
        foreign_url = reverse(
            "workspace_party:party_merge_autocomplete",
            args=[self.tenant.slug, foreign.pk],
        )
        foreign_token = signing.dumps(
            foreign_url, salt=PartyAutocompleteWidget.token_salt
        )
        self.assertEqual(
            self.client.get(
                foreign_url, {"field_id": foreign_token, "term": "Foreign"}
            ).status_code,
            404,
        )
        response = self.client.post(
            reverse("party:party_merge", args=[target.pk]),
            {"source_party": foreign.pk, "confirm": "on"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("source_party", response.context["merge_form"].errors)
        self.assertEqual(
            self.client.post(
                reverse("party:party_merge", args=[target.pk]),
                {"source_party": target.pk, "confirm": "on"},
            ).status_code,
            200,
        )
        with without_workspace_context(), workspace_context(other_workspace.pk):
            foreign.refresh_from_db()
        self.assertEqual(foreign.status, "ACTIVE")

    def test_merge_selection_survives_missing_confirmation_and_can_merge_inactive_party(
        self,
    ):
        target = Party.objects.create(display_name="Confirmation target")
        source = Party.objects.create(
            display_name="Selected duplicate", status="INACTIVE"
        )
        url = reverse("party:party_merge", args=[target.pk])
        response = self.client.post(url, {"source_party": source.pk})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f'<option value="{source.pk}" selected>')
        self.assertContains(response, "Selected duplicate")
        self.assertIn("confirm", response.context["merge_form"].errors)
        source.refresh_from_db()
        self.assertEqual(source.status, "INACTIVE")
        response = self.client.post(url, {"source_party": source.pk, "confirm": "on"})
        self.assertEqual(response.status_code, 302)
        source.refresh_from_db()
        self.assertEqual(source.status, "ARCHIVED")

    def test_merge_search_requires_edit_permission_and_sign_in(self):
        from django.core import signing
        from apps.tenant_apps.party.widgets import PartyAutocompleteWidget

        target = Party.objects.create(display_name="Permission target")
        url = reverse(
            "workspace_party:party_merge_autocomplete",
            args=[self.tenant.slug, target.pk],
        )
        token = signing.dumps(url, salt=PartyAutocompleteWidget.token_salt)
        self._login_workspace_user("merge-search-viewer", "Viewer")
        self.assertEqual(
            self.client.get(url, {"field_id": token, "term": "target"}).status_code, 403
        )
        self.client.logout()
        self.assertEqual(
            self.client.get(url, {"field_id": token, "term": "target"}).status_code, 302
        )

    def test_party_merge_view_archives_duplicate(self):
        target = Party.objects.create(party_code="P1018", display_name="Merge Target")
        source = Party.objects.create(party_code="P1019", display_name="Merge Source")
        PartyContactMethod.objects.create(
            party=source,
            contact_type=PartyContactMethod.ContactType.EMAIL,
            value="merge@example.com",
        )

        response = self.client.post(
            reverse("party:party_merge", args=[target.pk]),
            {"source_party": source.pk, "confirm": "on"},
        )
        source.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(source.status, Party.PartyStatus.ARCHIVED)
        self.assertTrue(
            PartyContactMethod.objects.filter(
                party=target,
                value="merge@example.com",
            ).exists()
        )

    def test_party_merge_denies_role_without_edit_permission(self):
        target = Party.objects.create(
            party_code="P1029", display_name="Locked Merge Target"
        )
        source = Party.objects.create(
            party_code="P1030", display_name="Locked Merge Source"
        )
        user = self._login_workspace_user("party-ui-merge-noaccess", "NoAccess")
        request = self.factory.post(
            reverse("party:party_merge", args=[target.pk]),
            {"source_party": source.pk, "confirm": "on"},
        )
        request.user = user
        request.workspace = self.tenant

        with self.assertRaises(PermissionDenied):
            party_views.party_merge(request, target.pk)

    def test_private_photo_and_document_links_use_workspace_routes(self):
        party = Party.objects.create(party_code="PRIVATE", display_name="Private Media")
        party.profile_photo.save("photo.png", SimpleUploadedFile("photo.png", b"photo"))
        document = PartyDocument.objects.create(party=party, title="Identity")
        document.file.save(
            "identity.pdf", SimpleUploadedFile("identity.pdf", b"identity")
        )
        photo_url = reverse(
            "workspace_party:party_photo",
            kwargs={
                "workspace_slug": self.tenant.slug,
                "pk": party.pk,
            },
        )
        document_url = reverse(
            "workspace_party:party_document_download",
            kwargs={
                "workspace_slug": self.tenant.slug,
                "pk": party.pk,
                "document_pk": document.pk,
            },
        )
        detail = self.client.get(reverse("party:party_detail", args=[party.pk]))
        self.assertContains(detail, photo_url)
        self.assertContains(detail, document_url)
        self.assertNotContains(detail, party.profile_photo.url)
        self.assertNotContains(detail, document.file.url)
        for url, content in ((photo_url, b"photo"), (document_url, b"identity")):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            # The test client's streaming iterator closes its response safely.
            self.assertEqual(b"".join(response.streaming_content), content)
        self.client.logout()
        self.assertNotEqual(self.client.get(photo_url).status_code, 200)
