"""A register's declared intent selects a focused form without changing old facts."""

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.test import override_settings
from django.urls import reverse

from apps.tenancy.testing import WorkspaceTestCase
from apps.tenant_apps.loans import models as m
from apps.tenant_apps.loans.services.license_series import (
    LicenseSeriesError,
    series_entry_intent,
    set_series_entry_intent,
)
from . import test_unified_loan_entry as fixtures


@override_settings(
    ROOT_URLCONF="django_project.workspace_urls",
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    },
)
class SeriesEntryTests(WorkspaceTestCase):
    setup_tenant = classmethod(fixtures.UnifiedLoanEntryTests.setup_tenant.__func__)
    make_snapshot = fixtures.UnifiedLoanEntryTests.make_snapshot
    prepare_history = fixtures.UnifiedLoanEntryTests.prepare_history
    row = fixtures.UnifiedLoanEntryTests.row
    configure = fixtures.UnifiedLoanEntryTests.configure
    set_entry_path = fixtures.UnifiedLoanEntryTests.set_entry_path
    _entry_client = fixtures.UnifiedLoanEntryTests._entry_client
    _direct_entry_facts = fixtures.UnifiedLoanEntryTests._direct_entry_facts
    paper_facts = fixtures.UnifiedLoanEntryTests.paper_facts
    setUp = fixtures.UnifiedLoanEntryTests.setUp

    @classmethod
    def get_test_schema_name(cls):
        return "series-entry-intent"

    def entry(self, purpose=None):
        client, _ = self._entry_client()
        if purpose:
            set_series_entry_intent(self.series, purpose=purpose, actor=self.actor)
        path = reverse("workspace_slug_loan_create", args=[self.tenant.slug])
        return client, path + f"?series={self.series.pk}"

    def test_unconfigured_series_requires_its_own_intent_not_workspace_default(self):
        client, path = self.entry()
        page = client.get(path)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Set this series' intent")
        self.assertNotContains(page, 'id="new-loan-form"')
        self.assertIsNone(series_entry_intent(self.series))
        self.assertEqual(m.PawnLoan.objects.count(), self.initial_loan_count)

    def test_new_advance_form_has_no_paper_number_choice_or_duplicate_summary(self):
        client, path = self.entry("DIRECT")
        page = client.get(path)
        self.assertEqual(page.context["entry_purpose"], "direct")
        self.assertContains(page, "New advance")
        self.assertContains(page, 'type="hidden" name="series"')
        self.assertContains(page, "Expected loan number")
        for text in (
            "data-existing-loan-intent",
            'name="number"',
            "loan-summary",
            "counter-entry-bar",
            "loan-workflow-nav",
        ):
            self.assertNotContains(page, text)

    def test_paper_form_has_only_actual_original_number_and_fixed_series(self):
        client, path = self.entry("PAPER")
        page = client.get(path)
        self.assertTrue(page.context["series_entry"])
        self.assertEqual(page.context["entry_purpose"], "paper")
        self.assertContains(page, "Record paper loan")
        self.assertContains(page, 'name="number"', count=1)
        self.assertIn(page.context["form"]["number"].value(), (None, ""))
        self.assertContains(page, 'type="hidden" name="series_id"')
        self.assertNotContains(page, "Expected loan number")
        self.assertNotContains(page, "data-existing-loan-intent")

    def test_missing_original_number_cannot_take_a_generated_number(self):
        client, path = self.entry("PAPER")
        page = client.get(path)
        values = self.paper_facts(page) | {
            "action": "record",
            "number": "",
            "submission_token": page.context["submission_token"],
        }
        result = client.post(path, values)
        self.assertEqual(result.status_code, 200)
        self.assertIn("number", result.context["form"].errors)
        self.assertEqual(m.PawnLoan.objects.count(), self.initial_loan_count)

    def test_intent_change_during_an_unsaved_form_refuses_posting(self):
        client, path = self.entry("DIRECT")
        values = self._direct_entry_facts(client.get(path)) | {"action": "record"}
        set_series_entry_intent(self.series, purpose="PAPER", actor=self.actor)
        result = client.post(path, values)
        self.assertEqual(result.status_code, 409)
        self.assertContains(result, "entry intent changed", status_code=409)
        self.assertEqual(m.PawnLoan.objects.count(), self.initial_loan_count)

    def test_completed_retry_survives_a_later_series_intent_change(self):
        client, path = self.entry("DIRECT")
        values = self._direct_entry_facts(client.get(path)) | {"action": "save"}
        saved = client.post(path, values)
        self.assertEqual(saved.status_code, 302)
        set_series_entry_intent(self.series, purpose="PAPER", actor=self.actor)
        retry = client.post(path, values)
        self.assertEqual(retry.status_code, 302)
        self.assertEqual(retry.url, saved.url)
        self.assertEqual(m.PawnLoan.objects.count(), self.initial_loan_count + 1)

    def test_new_advance_records_active_through_the_existing_command(self):
        from apps.tenant_apps.rates.models import Rate, RateSource

        client, path = self.entry("DIRECT")
        source = RateSource.objects.create(
            name="Fictional current quotes", location="Test"
        )
        for metal in ("Gold", "Silver"):
            Rate.objects.create(
                rate_source=source, metal=metal, buying_rate=5000, selling_rate=5100
            )
        values = self._direct_entry_facts(client.get(path)) | {
            "action": "record",
            "loan_date": self.today.isoformat(),
        }
        response = client.post(path, values)
        self.assertEqual(
            response.status_code,
            302,
            (
                str(response.context["form"].errors)
                if response.status_code == 200
                else response.status_code
            ),
        )
        loan = m.PawnLoan.objects.latest("pk")
        self.assertEqual(loan.state, "ACTIVE")
        self.assertEqual(loan.loan_events.filter(event_kind="DISBURSAL").count(), 1)
        self.assertEqual(loan.approval_snapshots.count(), 1)
        retry = client.post(path, values)
        self.assertEqual(retry.url, response.url)
        self.assertEqual(m.PawnLoan.objects.count(), self.initial_loan_count + 1)

    def test_paper_series_records_actual_facts_without_new_approval(self):
        client, path = self.entry("PAPER")
        page = client.get(path)
        values = self.paper_facts(page) | {
            "action": "record",
            "submission_token": page.context["submission_token"],
        }
        response = client.post(path, values)
        self.assertEqual(
            response.status_code,
            302,
            (
                str(response.context["form"].errors)
                if response.status_code == 200
                else response.status_code
            ),
        )
        loan = m.PawnLoan.objects.latest("pk")
        self.assertEqual(loan.loan_number, self.data["number"])
        self.assertEqual(loan.loan_date, self.day)
        self.assertFalse(loan.approval_snapshots.exists())
        self.assertIn("recording", loan.disbursal_snapshot.evidence)
        self.assertEqual(loan.loan_events.filter(event_kind="DISBURSAL").count(), 1)

    def test_each_series_keeps_its_own_choice(self):
        client, path = self.entry("DIRECT")
        other = m.LoanSeries.objects.create(
            workspace=self.tenant,
            license=self.series.license,
            code="OLD",
            name="Paper register",
        )
        set_series_entry_intent(other, purpose="PAPER", actor=self.actor)
        self.assertEqual(series_entry_intent(self.series), "DIRECT")
        self.assertEqual(series_entry_intent(other), "PAPER")
        root = reverse("workspace_slug_loan_create", args=[self.tenant.slug])
        self.assertNotContains(client.get(root), 'id="new-loan-form"')
        self.assertEqual(client.get(path).context["entry_purpose"], "direct")
        self.assertEqual(
            client.get(root + f"?series={other.pk}").context["entry_purpose"], "paper"
        )

    def test_intent_configuration_requires_setup_authority_and_valid_value(self):
        self.entry("DIRECT")
        other = get_user_model().objects.create_user(username="not-series-admin")
        with self.assertRaises(PermissionDenied):
            set_series_entry_intent(self.series, purpose="PAPER", actor=other)
        with self.assertRaises(LicenseSeriesError):
            set_series_entry_intent(self.series, purpose="INHERIT", actor=self.actor)
        self.assertEqual(series_entry_intent(self.series), "DIRECT")

    def test_changing_intent_preserves_existing_agreements_and_counters(self):
        self.entry("DIRECT")
        loans = list(m.PawnLoan.objects.values())
        snapshots = list(m.PawnLoanApprovalSnapshot.objects.values())
        sequences = list(m.LoanNumberSequence.objects.values())
        set_series_entry_intent(self.series, purpose="PAPER", actor=self.actor)
        self.assertEqual(list(m.PawnLoan.objects.values()), loans)
        self.assertEqual(list(m.PawnLoanApprovalSnapshot.objects.values()), snapshots)
        self.assertEqual(list(m.LoanNumberSequence.objects.values()), sequences)

    def test_series_setup_saves_intent_and_returns_to_its_entry_form(self):
        client, _ = self.entry()
        path = reverse(
            "workspace_loans:series_update", args=[self.tenant.slug, self.series.pk]
        )
        page = client.get(path + "?return_to_entry=1")
        self.assertContains(page, "Use this series for")
        values = {
            name: page.context["form"][name].value()
            for name in page.context["form"].fields
        }
        values.update(entry_purpose="PAPER", return_to_entry="1")
        response = client.post(path, values)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(series_entry_intent(self.series), "PAPER")
        self.assertEqual(
            response.url,
            reverse("workspace_slug_loan_create", args=[self.tenant.slug])
            + f"?series={self.series.pk}",
        )
        self.assertEqual(client.get(response.url).context["entry_purpose"], "paper")

    def test_current_series_setup_cannot_silently_clear_its_intent(self):
        client, _ = self.entry("DIRECT")
        path = reverse(
            "workspace_loans:series_update", args=[self.tenant.slug, self.series.pk]
        )
        page = client.get(path)
        values = {
            name: page.context["form"][name].value()
            for name in page.context["form"].fields
        }
        values["entry_purpose"] = ""
        response = client.post(path, values)
        self.assertEqual(response.status_code, 200)
        self.assertIn("entry_purpose", response.context["form"].errors)
        self.assertEqual(series_entry_intent(self.series), "DIRECT")

    def test_filtered_directory_return_survives_series_selection(self):
        from urllib.parse import urlencode, urlsplit, parse_qs

        client, path = self.entry("DIRECT")
        origin = (
            reverse("workspace_loans:pawn_loan_list", args=[self.tenant.slug])
            + "?q=chain&state=ACTIVE"
        )
        page = client.get(path + "&" + urlencode({"return_to": origin}))
        self.assertEqual(
            parse_qs(urlsplit(page.context["series_entry_action"]).query)["return_to"],
            [origin],
        )
