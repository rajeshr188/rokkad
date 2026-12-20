import uuid
import time
from datetime import date
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db import DatabaseError, connection, transaction
from django.test import override_settings
from django.urls import reverse

from apps.orgs.models import Company, Membership, Role
from apps.tenancy.testing import WorkspaceTestCase, workspace_role_permissions
from apps.tenant_apps.party.models import Party
from apps.tenant_apps.loans.models import (
    PawnLoan,
    PawnLoanCurrentBalance,
    PawnLoanPayment,
    PawnLoanRelease,
    PawnReleaseBatch,
    PawnReleaseBatchLine,
    LoanNumberSequence,
)
from apps.tenant_apps.loans.services import approve_pawn_loan, disburse_pawn_loan
from apps.tenant_apps.loans.services.product_catalog import _seed_default_loan_products
from apps.tenant_apps.loans.services.current_state_payments import (
    record_current_state_payment,
)
from apps.tenant_apps.loans.services.release_batches import (
    preview_release_batch,
    complete_release_batch,
)
from apps.tenant_apps.loans.tests import test_pawn_draft_ui as draft_tests


@override_settings(
    ROOT_URLCONF="django_project.workspace_urls",
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    },
)
class ReleaseBatchFixture(WorkspaceTestCase):
    _configured_setup = draft_tests.PawnDraftUiTests._configured_setup
    _payload = draft_tests.PawnDraftUiTests._payload

    @classmethod
    def setup_tenant(cls, tenant):
        user = get_user_model().objects.create_user(username="batch-owner")
        tenant.name = "Batch workspace"
        tenant.owner = tenant.creator = user
        tenant.save()
        role, _ = Role.objects.get_or_create(name="Owner")
        Membership.objects.create(company=tenant, user=user, role=role)

    def setUp(self):
        super().setUp()
        self.enterContext(
            override_settings(MEDIA_ROOT=self.enterContext(TemporaryDirectory()))
        )
        self.enterContext(
            patch("django.utils.timezone.localdate", return_value=date(2026, 7, 18))
        )
        self.owner = self.tenant.owner
        self.start_active_trial()
        self.client = self.make_workspace_client()
        self.client.force_login(self.owner)
        self.product_version = _seed_default_loan_products()[0]
        type(self.product_version).objects.filter(pk=self.product_version.pk).update(
            status="ACTIVE"
        )
        self.loans = []
        for index in range(2):
            self.party = Party.objects.create(display_name=f"Borrower {index}")
            license, series = self._configured_setup()
            for sequence in LoanNumberSequence.objects.filter(series=series):
                sequence.prefix = f"{index}-{sequence.prefix}"
                sequence.save(update_fields=["prefix"])
            response = self.client.post(
                reverse("loans:pawn_loan_create"), self._payload(license, series)
            )
            if response.status_code != 302:
                self.fail(
                    str(response.context["form"].errors)
                    if response.context and "form" in response.context
                    else str(response.context)
                )
            loan = PawnLoan.objects.latest("pk")
            approve_pawn_loan(loan.pk, actor=self.owner)
            disburse_pawn_loan(
                loan.pk, effective_date=date(2026, 7, 18), actor=self.owner
            )
            loan.refresh_from_db()
            self.loans.append(loan)

    def preview(self):
        return preview_release_batch(
            workspace=self.tenant,
            actor=self.owner,
            loan_ids=[loan.pk for loan in self.loans],
        )

    def command(self):
        return dict(
            workspace=self.tenant,
            actor=self.owner,
            request_key=uuid.uuid4(),
            quote_token=self.preview()["quote_token"],
            paid_by="Family payer",
            payment_reference="UPI-123",
            payment_confirmed=True,
            collectors=[
                {
                    "loan_id": loan.pk,
                    "collector_is_borrower": index == 0,
                    "collector_name": "Authorized spouse",
                    "relationship": "Spouse",
                    "authorization_note": "Borrower confirmed collection in person",
                    "handover_confirmed": True,
                }
                for index, loan in enumerate(self.loans)
            ],
        )


class ReleaseBatchTests(ReleaseBatchFixture):
    def test_complete_and_retry_keep_individual_receipts_collectors_and_exact_total(
        self,
    ):
        command = self.command()
        batch = complete_release_batch(**command)
        self.assertEqual(batch.lines.count(), 2)
        self.assertEqual(PawnLoan.objects.filter(state="CLOSED").count(), 2)
        self.assertEqual(
            sum(line.release.settlement_amount for line in batch.lines.all()),
            batch.total_amount,
        )
        self.assertEqual(
            list(batch.lines.values_list("collector_name", flat=True)),
            ["Borrower 0", "Authorized spouse"],
        )
        self.assertEqual(complete_release_batch(**command).pk, batch.pk)
        self.assertEqual(PawnLoanRelease.objects.count(), 2)
        from apps.tenant_apps.loans.documents.payloads import (
            PawnLoanDocumentProjectionBuilder,
        )

        payload = PawnLoanDocumentProjectionBuilder.release_memo(
            batch.lines.last().release
        )
        self.assertIn(("Collected by", "Authorized spouse"), payload.details)
        command["paid_by"] = "Changed payer"
        with self.assertRaisesMessage(ValueError, "different details"):
            complete_release_batch(**command)

    def test_later_failure_rolls_back_every_release_event_custody_and_number(self):
        from apps.tenant_apps.loans.services.pawn_release import (
            release_pawn_loan_in_full,
        )

        command = self.command()
        before = list(LoanNumberSequence.objects.order_by("pk").values())
        calls = []

        def fail_second(*args, **kwargs):
            calls.append(args[0])
            if len(calls) == 2:
                raise ValueError("Second loan blocked")
            return release_pawn_loan_in_full(*args, **kwargs)

        with patch(
            "apps.tenant_apps.loans.services.release_batches.release_pawn_loan_in_full",
            side_effect=fail_second,
        ):
            with self.assertRaisesMessage(ValueError, "Second loan blocked"):
                complete_release_batch(**command)
        self.assertFalse(PawnReleaseBatch.objects.exists())
        self.assertFalse(PawnLoanRelease.objects.exists())
        self.assertEqual(PawnLoan.objects.filter(state="ACTIVE").count(), 2)
        self.assertEqual(
            before, list(LoanNumberSequence.objects.order_by("pk").values())
        )
        self.assertFalse(
            self.loans[0]
            .collateral_items.filter(custody_state="WITH_CUSTOMER")
            .exists()
        )

    def test_mixed_batch_collects_remaining_current_balance_atomically(self):
        loan = self.loans[0]
        balance = PawnLoanCurrentBalance.objects.create(
            workspace=self.tenant,
            loan=loan,
            principal_outstanding=loan.principal_amount,
            interest_outstanding=20,
            fees_outstanding=0,
            position_date=date(2026, 7, 18),
            source=PawnLoanCurrentBalance.Source.CURRENT_STATE,
        )
        record_current_state_payment(
            loan.pk,
            actor=self.owner,
            payment_date=balance.position_date,
            principal_paid=100,
            expected_revision=balance.revision,
        )
        balance.refresh_from_db()
        current_row = self.preview()["rows"][0]
        self.assertTrue(current_row["current_state"])
        self.assertEqual(current_row["amount"], loan.principal_amount - 100 + 20)
        command = self.command()
        other_collector = command["collectors"][1] | {"loan_id": loan.pk}
        with self.assertRaisesMessage(ValueError, "Review exceptional collection"):
            complete_release_batch(
                **(
                    command
                    | {"collectors": [other_collector, command["collectors"][1]]}
                )
            )
        self.assertFalse(PawnLoanRelease.objects.exists())
        with patch(
            "apps.tenant_apps.loans.services.release_batches.release_pawn_loan_in_full",
            side_effect=ValueError("Second loan blocked"),
        ):
            with self.assertRaisesMessage(ValueError, "Second loan blocked"):
                complete_release_batch(**command)
        self.assertEqual(PawnLoanPayment.objects.filter(loan=loan).count(), 1)
        self.assertFalse(PawnLoanRelease.objects.exists())
        batch = complete_release_batch(**command)
        release = batch.lines.get(release__loan=loan).release
        self.assertEqual(release.settlement_amount, current_row["amount"])
        self.assertIsNone(release.loan_event_id)
        self.assertEqual(PawnLoanPayment.objects.filter(loan=loan).count(), 2)
        balance.refresh_from_db()
        self.assertEqual(balance.total_due, 0)
        detail_url = reverse(
            "workspace_loans:release_batch_detail", args=[self.tenant.slug, batch.pk]
        )
        correction_url = reverse(
            "workspace_loans:release_batch_correct_history",
            args=[self.tenant.slug, batch.pk],
        )
        detail = self.client.get(detail_url)
        settled_payment = loan.current_state_payments.get(
            pk=release.valuation_snapshot["payment_id"]
        )
        receipt_url = reverse(
            "workspace_loans:current_state_payment_receipt",
            args=[self.tenant.slug, loan.pk, settled_payment.pk],
        )
        self.assertContains(detail, receipt_url)
        self.assertContains(detail, "Open payment receipt", count=1)
        self.assertNotContains(detail, correction_url)
        correction = self.client.get(correction_url)
        self.assertContains(
            correction,
            "No loans in this batch are available for recorded paper receipt correction.",
        )
        self.assertNotContains(correction, "Preview all batch corrections")
        self.assertContains(correction, detail_url)
        self.assertContains(
            self.client.post(correction_url, {"changed_loans": [loan.pk]}),
            "A selected loan is unavailable for this receipt correction.",
        )
        self.assertEqual(complete_release_batch(**command).pk, batch.pk)

        from apps.tenant_apps.loans.selectors.recorded_batches import (
            batch_financial_review,
        )

        review = batch_financial_review(batch)
        self.assertEqual(review["total"], batch.total_amount)
        self.assertEqual(review["lines"][0].closure_basis, "RETURNED")

        individual_url = reverse(
            "workspace_loans:pawn_release_correct", args=[self.tenant.slug, release.pk]
        )
        form = self.client.get(individual_url).context["form"]
        corrected = self.client.post(
            individual_url,
            form.initial
            | {
                "reason": "Only this release was entered by mistake",
                "no_payment_received": "on",
                "collateral_never_left": "on",
            },
        )
        self.assertEqual(corrected.status_code, 302)
        detail = self.client.get(detail_url)
        self.assertContains(detail, "Reversed")
        self.assertNotContains(detail, receipt_url)
        self.assertEqual(batch.lines.count(), 2)
        sibling = self.loans[1]
        sibling.refresh_from_db()
        self.assertEqual(sibling.state, "CLOSED")
        self.assertTrue(
            sibling.collateral_items.filter(custody_state="WITH_CUSTOMER").exists()
        )
        balance.refresh_from_db()
        self.assertEqual(balance.total_due, current_row["amount"])

    def test_expired_and_tampered_quotes_fail_but_completed_retry_survives_expiry(self):
        command = self.command()
        with patch("django.core.signing.time.time", return_value=time.time() + 601):
            with self.assertRaisesMessage(ValueError, "expired"):
                complete_release_batch(**command)
        self.assertFalse(PawnReleaseBatch.objects.exists())
        with self.assertRaisesMessage(ValueError, "invalid"):
            complete_release_batch(
                **{**command, "quote_token": command["quote_token"] + "tampered"}
            )
        batch = complete_release_batch(**command)
        with patch("django.core.signing.time.time", return_value=time.time() + 601):
            self.assertEqual(complete_release_batch(**command).pk, batch.pk)
        self.assertEqual(PawnLoanRelease.objects.count(), 2)

    def test_stale_quote_missing_handover_and_authorization_fail_without_releases(self):
        command = self.command()
        command["collectors"][1]["authorization_note"] = ""
        with self.assertRaises(ValueError):
            complete_release_batch(**command)
        command = self.command()
        command["collectors"][0]["handover_confirmed"] = False
        with self.assertRaises(ValueError):
            complete_release_batch(**command)
        command = self.command()
        PawnLoan.objects.filter(pk=self.loans[0].pk).update(
            updated_at="2026-07-18T10:00:00Z"
        )
        with self.assertRaisesMessage(ValueError, "changed"):
            complete_release_batch(**command)
        self.assertFalse(PawnLoanRelease.objects.exists())
        self.assertFalse(PawnReleaseBatch.objects.exists())

    def test_revoked_grants_removed_members_and_cross_workspace_quotes_are_denied(self):
        command = self.command()
        member = get_user_model().objects.create_user(username="batch-staff")
        role, _ = Role.objects.get_or_create(name="Admin")
        Membership.objects.create(company=self.tenant, user=member, role=role)
        command["actor"] = member
        workspace_role_permissions(role, self.tenant).clear()
        with self.assertRaises(PermissionDenied):
            complete_release_batch(**command)
        Membership.objects.filter(company=self.tenant, user=member).delete()
        with self.assertRaises(PermissionDenied):
            complete_release_batch(**command)
        other = Company.objects.create(
            name="Other batch workspace",
            schema_name="other-batch",
            owner=self.owner,
            creator=self.owner,
        )
        from apps.tenant_apps.loans.services.release_batches import decode_quote

        with self.assertRaises(ValueError):
            decode_quote(command["quote_token"], workspace=other)
        with self.assertRaises(ValueError):
            preview_release_batch(
                workspace=self.tenant, actor=self.owner, loan_ids=[999999]
            )

    def test_direct_routes_keep_csrf_and_release_permission_checks(self):
        url = reverse(
            "workspace_loans:release_batch_create",
            kwargs={"workspace_slug": self.tenant.slug},
        )
        search_url = reverse(
            "workspace_loans:release_batch_search",
            kwargs={"workspace_slug": self.tenant.slug},
        )
        self.client.handler.enforce_csrf_checks = True
        response = self.client.post(
            url, {"action": "preview", "loans": [self.loans[0].pk]}
        )
        self.assertEqual(response.status_code, 403)
        self.client.handler.enforce_csrf_checks = False
        member = get_user_model().objects.create_user(username="batch-route-staff")
        role, _ = Role.objects.get_or_create(name="Viewer")
        Membership.objects.create(company=self.tenant, user=member, role=role)
        workspace_role_permissions(role, self.tenant).clear()
        from django.contrib.auth.models import Permission

        workspace_role_permissions(role, self.tenant).add(
            Permission.objects.get(
                content_type__app_label="orgs",
                content_type__model="company",
                codename="data_view",
            )
        )
        self.client.force_login(member)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.get(search_url).status_code, 403)
        self.assertEqual(self.client.post(url, {"action": "complete"}).status_code, 403)
        self.assertFalse(PawnReleaseBatch.objects.exists())

    def test_http_preview_completion_history_and_search(self):
        self.enterContext(
            patch(
                "apps.orgs.views.workspace_slug_loans_dispatch",
                side_effect=AssertionError("legacy dispatcher used"),
            )
        )
        url = reverse(
            "workspace_loans:release_batch_create",
            kwargs={"workspace_slug": self.tenant.slug},
        )
        search_url = reverse(
            "workspace_loans:release_batch_search",
            kwargs={"workspace_slug": self.tenant.slug},
        )
        for headers in (
            {},
            {"HTTP_HX_REQUEST": "true", "HTTP_HX_HISTORY_RESTORE_REQUEST": "true"},
        ):
            page = self.client.get(url, follow=True, **headers)
            self.assertContains(page, 'id="closing-selection"')
            self.assertEqual(page.context["closing_purpose"], "CURRENT")
            self.assertContains(page, 'data-search-url="' + search_url + '"')
            self.assertContains(page, "<html")
            self.assertNotContains(page, 'href="/loans/')
        response = self.client.get(search_url)
        self.assertEqual(len(response.json()["results"]), 2)
        page = self.client.post(
            url,
            {"action": "preview", "loans": [loan.pk for loan in self.loans]},
            HTTP_HX_REQUEST="true",
        )
        self.assertContains(page, "Total to collect")
        self.assertNotContains(page, "<html")
        self.assertContains(page, 'action="' + url + '"')
        self.assertNotContains(page, 'href="/loans/')
        header = page.context["confirmation_form"]
        payload = {
            "action": "complete",
            "request_key": header["request_key"].value(),
            "quote_token": header["quote_token"].value(),
            "paid_by": "Payer",
            "payment_confirmed": "on",
        }
        for loan in self.loans:
            payload.update(
                {
                    f"collector_{loan.pk}-loan_id": loan.pk,
                    f"collector_{loan.pk}-collector_type": "borrower",
                    f"collector_{loan.pk}-handover_confirmed": "on",
                }
            )
        response = self.client.post(url, payload)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            response.url,
            reverse(
                "workspace_loans:release_batch_detail",
                kwargs={
                    "workspace_slug": self.tenant.slug,
                    "batch_pk": PawnReleaseBatch.objects.get().pk,
                },
            ),
        )
        detail = self.client.get(response.url)
        self.assertContains(detail, "Borrower 1")
        self.assertContains(detail, f'href="{url}">Start another bulk release</a>')
        self.assertNotContains(detail, 'href="/loans/')
        self.assertEqual(self.client.post(url, payload).status_code, 302)
        self.assertEqual(self.client.get(search_url).json()["results"], [])
        self.assertContains(
            self.client.get(
                reverse(
                    "workspace_loans:release_batch_list",
                    kwargs={"workspace_slug": self.tenant.slug},
                )
            ),
            "Payer",
        )

    def test_database_guards_and_restricted_role_isolation(self):
        batch = complete_release_batch(**self.command())
        other = Company.objects.create(
            name="RLS other",
            schema_name="batch-rls-other",
            owner=self.owner,
            creator=self.owner,
        )
        quoted_role = connection.ops.quote_name("batch_rls_" + uuid.uuid4().hex)
        with connection.cursor() as cursor:
            cursor.execute(f"CREATE ROLE {quoted_role} NOLOGIN NOSUPERUSER NOBYPASSRLS")
            cursor.execute(f"GRANT USAGE ON SCHEMA public TO {quoted_role}")
            cursor.execute(
                f"GRANT SELECT, INSERT, UPDATE, DELETE ON loans_pawnreleasebatch, loans_pawnreleasebatchline, loans_pawnloanrelease TO {quoted_role}"
            )
            cursor.execute(
                f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {quoted_role}"
            )
        try:
            with connection.cursor() as cursor:
                cursor.execute(f"SET LOCAL ROLE {quoted_role}")
            self.assertEqual(PawnReleaseBatch.objects.count(), 1)
            self.assertEqual(PawnReleaseBatchLine.objects.count(), 2)
            from apps.tenancy.context import without_workspace_context

            with without_workspace_context():
                self.assertFalse(PawnReleaseBatch.objects.exists())
                self.assertFalse(PawnReleaseBatchLine.objects.exists())
            self.assertFalse(PawnReleaseBatch.objects.filter(workspace=other).exists())
            for model in (PawnReleaseBatch, PawnReleaseBatchLine):
                with self.assertRaises(DatabaseError), transaction.atomic():
                    model.objects.update(workspace=other)
                with self.assertRaises(DatabaseError), transaction.atomic():
                    with connection.cursor() as cursor:
                        cursor.execute(f'DELETE FROM "{model._meta.db_table}"')
            with self.assertRaises(DatabaseError), transaction.atomic():
                PawnReleaseBatch.objects.bulk_create(
                    [
                        PawnReleaseBatch(
                            workspace=other,
                            request_key=uuid.uuid4(),
                            request_fingerprint="x" * 64,
                            total_amount=0,
                            paid_by="X",
                            effective_date=date(2026, 7, 18),
                            created_by=self.owner,
                        )
                    ]
                )
        finally:
            with connection.cursor() as cursor:
                cursor.execute("RESET ROLE")
                cursor.execute(f"DROP OWNED BY {quoted_role}")
                cursor.execute(f"DROP ROLE {quoted_role}")
