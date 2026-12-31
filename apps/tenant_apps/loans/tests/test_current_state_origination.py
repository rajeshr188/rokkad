"""Simple origination creates current rows without lifecycle evidence."""

from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch
from django.core.files.uploadedfile import SimpleUploadedFile

from django.test import override_settings
from django.urls import reverse

from apps.orgs.services.control_plane import archive_workspace, restore_workspace
from apps.subscriptions.access_policy import WorkspaceActivity
from apps.tenancy.testing import WorkspaceTestCase, set_workspace_trial_end
from apps.tenant_apps.loans.models import (
    LoanChangeLog,
    LoanEntryPreference,
    LoanNumberSequence,
    LoanRiskAlert,
    LoanRiskEvent,
    LoanSeries,
    LoanRiskSnapshot,
    PawnCollateralCustodyEvent,
    PawnCollateralItem,
    PawnLoan,
    PawnLoanApprovalSnapshot,
    PawnLoanCurrentBalance,
    PawnLoanDisbursalSnapshot,
    PawnLoanEvent,
    PawnLoanPayment,
    PawnLoanRelease,
    PawnLoanReleaseItem,
    PawnLoanRenewal,
    RepaymentScheduleVersion,
)
from apps.tenant_apps.loans.documents.payloads import (
    PawnLoanDocumentProjectionBuilder,
)
from apps.tenant_apps.loans.selectors.current_position import (
    get_current_loan_position,
)
from apps.tenant_apps.loans.selectors.borrower_position import borrower_position_summary
from apps.tenant_apps.loans.selectors.business_overview import get_business_overview
from apps.tenant_apps.loans.selectors.party_history import (
    get_party_pawn_loan_history_summary,
)
from apps.tenant_apps.loans.selectors.portfolio_summary import (
    get_pawn_portfolio_summary,
)
from apps.tenant_apps.loans.selectors.workspace_dashboard import (
    get_workspace_pawn_loan_dashboard_summary,
)
from apps.tenant_apps.loans.services.current_state_origination import (
    CurrentStateOriginationError,
    originate_current_state_loan,
)
from apps.tenant_apps.loans.services.current_state_closure import (
    CurrentStateClosureError,
    close_current_state_loan,
    release_custody_revision,
)
from apps.tenant_apps.loans.services.current_state_corrections import (
    CurrentStateCorrectionError,
    confirm_current_state_interest,
    correct_current_state_collateral,
    correct_current_state_position,
)
from apps.tenant_apps.loans.services.current_state_payments import (
    record_current_state_payment,
    void_current_state_payment,
)
from apps.tenant_apps.loans.services.risk_snapshots import refresh_loan_risk_snapshot
from apps.tenant_apps.loans.services.pawn_drafts import (
    CollateralDraftInput,
    CreatePawnDraftCommand,
)
from apps.tenant_apps.party.models import Party

from . import test_collateral_reappraisal as native


@override_settings(
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    }
)
class CurrentStateOriginationTests(WorkspaceTestCase):
    get_test_schema_name = classmethod(lambda cls: "current-state-origination")
    setup_tenant = classmethod(native.CollateralReappraisalTests.setup_tenant.__func__)

    def setUp(self):
        native.CollateralReappraisalTests.make_loan(
            self, method="LATEST_APPRAISAL", product_index=2, age_days=0
        )
        LoanNumberSequence.objects.create(
            workspace=self.tenant,
            series=self.loan.series,
            document_kind="PAWN_LOAN_RELEASE",
            prefix="REL-",
            width=5,
            maximum_number=10000,
        )

    def test_borrower_phone_shortcut_is_write_guarded_and_does_not_replace_a_saved_value(
        self,
    ):
        from django.contrib.auth import get_user_model
        from apps.orgs.models import Membership, Role

        self.start_active_trial()
        loan = originate_current_state_loan(self.command(), actor=self.actor)
        url = reverse(
            "workspace_loans:current_state_detail", args=[self.tenant.slug, loan.pk]
        )
        client = self.make_workspace_client()
        viewer = get_user_model().objects.create_user(username="borrower-quick-viewer")
        role, _ = Role.objects.get_or_create(name="Viewer")
        Membership.objects.create(company=self.tenant, user=viewer, role=role)
        client.force_login(viewer)
        payload = {
            "action": "add-borrower-detail",
            "detail_kind": "phone",
            "phone-value": "9000000002",
            "phone-contact_type": "EMAIL",
        }
        self.assertNotContains(client.get(url), "Save phone")
        self.assertEqual(client.post(url, payload).status_code, 403)
        client.force_login(self.actor)
        self.assertEqual(client.post(url, payload).status_code, 302)
        contact = loan.borrower.contact_methods.get()
        self.assertEqual(
            (contact.contact_type, contact.value, contact.is_primary),
            ("PHONE", "+919000000002", True),
        )
        self.assertContains(
            client.post(url, dict(payload, **{"phone-value": "9000000003"})),
            "This borrower detail is already saved.",
        )
        self.assertEqual(loan.borrower.contact_methods.count(), 1)
        loan.refresh_from_db()
        self.assertEqual(loan.current_balance.revision, 1)

    def test_accepted_loan_can_record_payment_with_issuance_switch_off(self):
        self.start_active_trial()
        loan = originate_current_state_loan(self.command(), actor=self.actor)
        slug = self.tenant.slug
        detail = reverse("workspace_loans:current_state_detail", args=[slug, loan.pk])
        client = self.make_workspace_client()
        client.force_login(self.actor)
        with override_settings(CURRENT_STATE_LENDING_ENABLED=False):
            create = reverse("workspace_loans:current_state_create", args=[slug])
            self.assertEqual(client.get(create).status_code, 404)
            legacy_detail = reverse(
                "workspace_loans:pawn_loan_detail", args=[slug, loan.pk]
            )
            self.assertRedirects(client.get(legacy_detail), detail)
            response = client.post(
                detail,
                {
                    "action": "payment",
                    "payment-payment_date": self.today.isoformat(),
                    "payment-principal_paid": "10",
                    "payment-interest_paid": "0",
                    "payment-fees_paid": "0",
                    "payment-expected_revision": loan.current_balance.revision,
                },
            )
            self.assertRedirects(response, f"{detail}?tab=payments#payments")

        loan.refresh_from_db()
        self.assertEqual(loan.current_balance.principal_outstanding, Decimal("490"))
        self.assertEqual(loan.current_balance.revision, 2)

    def test_reactivated_workspace_can_issue_and_service_current_loans(self):
        self.start_active_trial()
        loan = originate_current_state_loan(self.command(), actor=self.actor)
        slug = self.tenant.slug
        entry = reverse("workspace_loans:current_state_create", args=[slug])
        detail = reverse("workspace_loans:current_state_detail", args=[slug, loan.pk])
        client = self.make_workspace_client()
        client.force_login(self.actor)
        payment = {
            "action": "payment",
            "payment-payment_date": self.today.isoformat(),
            "payment-principal_paid": "10",
            "payment-interest_paid": "0",
            "payment-fees_paid": "0",
            "payment-expected_revision": loan.current_balance.revision,
        }

        archived = archive_workspace(
            company=self.tenant, actor=self.tenant.owner, request=None
        )
        with override_settings(
            CURRENT_STATE_LENDING_ENABLED=True,
            CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"],
        ):
            self.assertNotEqual(client.get(entry).status_code, 200)
            client.post(detail, payment)
            self.assertFalse(PawnLoanPayment.objects.filter(loan=loan).exists())
            restore_workspace(company=archived, actor=self.tenant.owner, request=None)
            self.assertEqual(client.get(entry).status_code, 200)
            self.assertRedirects(
                client.post(detail, payment), f"{detail}?tab=payments#payments"
            )
            new_loan = originate_current_state_loan(self.command(), actor=self.actor)

        loan.refresh_from_db()
        self.assertEqual(loan.current_balance.principal_outstanding, Decimal("490"))
        self.assertNotEqual(loan.loan_number, new_loan.loan_number)
        self.assertEqual(new_loan.current_balance.principal_outstanding, Decimal("500"))

    def test_current_loan_legacy_notices_stay_retired_with_issuance_switch_off(self):
        from types import SimpleNamespace

        from apps.tenant_apps.loans.services.pawn_notices import (
            PawnLoanNoticeError,
            create_pawn_loan_notice,
        )

        self.start_active_trial()
        loan = originate_current_state_loan(
            self.command(), actor=self.actor, initial_interest=20
        )

        def maturity_alert(target):
            snapshot = LoanRiskSnapshot.objects.create(
                workspace=self.tenant,
                loan=target,
                as_of_date=self.today,
                status="ERROR",
            )
            return LoanRiskAlert.objects.create(
                workspace=self.tenant,
                loan=target,
                source_event=LoanRiskEvent.objects.create(
                    workspace=self.tenant,
                    loan=target,
                    snapshot=snapshot,
                    event_type="MATURITY",
                    as_of_date=self.today,
                    trigger_key="risk-notice-presentation",
                ),
                alert_kind=LoanRiskAlert.Kind.MATURITY,
            )

        alert = maturity_alert(loan)
        retained_alert = maturity_alert(self.loan)
        client = self.make_workspace_client()
        client.force_login(self.actor)
        url = reverse(
            "workspace_loans:pawn_loan_notice_create", args=[self.tenant.slug, loan.pk]
        )
        legacy_detail = reverse(
            "workspace_loans:pawn_loan_detail", args=[self.tenant.slug, loan.pk]
        )
        risk_notice = reverse(
            "workspace_loans:pawn_risk_borrower_notice_create",
            args=[self.tenant.slug, alert.pk],
        )
        with override_settings(CURRENT_STATE_LENDING_ENABLED=False):
            self.assertNotContains(client.get(legacy_detail, follow=True), url)
            self.assertEqual(client.get(url).status_code, 404)
            report = client.get(
                reverse("workspace_loans:pawn_loan_reports", args=[self.tenant.slug])
            )
            self.assertContains(report, loan.loan_number)
            self.assertNotContains(report, url)
            with patch(
                "apps.tenant_apps.loans.web.operations.assess_risk_alert_communication_readiness"
            ) as readiness:
                readiness.return_value.channels = (
                    SimpleNamespace(channel="EMAIL", eligible=True),
                )
                portfolio = client.get(
                    reverse(
                        "workspace_loans:pawn_risk_portfolio", args=[self.tenant.slug]
                    )
                )
            readiness.assert_called_once_with(retained_alert.pk)
            self.assertContains(portfolio, "Preview email", count=1)
            self.assertNotContains(portfolio, risk_notice)
            rows = {
                row.pk: (email, whatsapp)
                for row, email, whatsapp in portfolio.context["open_alert_rows"]
            }
            self.assertEqual(rows[alert.pk], (None, None))
            with patch(
                "apps.tenant_apps.loans.web.risk_actions.preview_risk_borrower_notice"
            ) as preview:
                self.assertEqual(client.get(risk_notice).status_code, 404)
                self.assertEqual(client.post(risk_notice).status_code, 404)
                preview.assert_not_called()
            with self.assertRaisesMessage(PawnLoanNoticeError, "notices are retired"):
                create_pawn_loan_notice(
                    loan.pk,
                    notice_kind="OVERDUE_NOTICE",
                    channel="EMAIL",
                    request_key="current-loan-notice",
                    actor=self.actor,
                    dispatch_due=False,
                )

    def test_independent_selection_pages_dates_holds_and_permissions(self):
        from django.contrib.auth import get_user_model
        from apps.orgs.models import Membership, Role
        from apps.tenant_apps.loans.services.current_state_closure import (
            set_current_state_release_hold,
        )
        from apps.tenant_apps.loans.web.settlements import parse_selection

        self.start_active_trial()
        self.assertEqual(len(parse_selection(range(1, 201))), 200)
        with self.assertRaises(ValueError):
            parse_selection(range(1, 202))
        loans = [
            originate_current_state_loan(self.command(), actor=self.actor)
            for _ in range(51)
        ]
        url = reverse("workspace_loans:settlements", args=[self.tenant.slug])
        client = self.make_workspace_client()
        client.force_login(self.actor)
        ids = ",".join(str(loan.pk) for loan in loans)
        first = loans[0]
        search_url = reverse(
            "workspace_loans:release_batch_search", args=[self.tenant.slug]
        )
        self.assertContains(client.get(url), 'id="settlement-loans"')
        matches = client.get(
            search_url, {"q": "Simple borrower", "purpose": "independent"}
        ).json()
        self.assertEqual(len(matches["results"]), 50)
        self.assertTrue(matches["pagination"]["more"])
        pair = [loans[1].pk, first.pk]
        selection = client.post(
            url, {"loans": pair, "tickets": "", "day": self.today.isoformat()}
        )
        self.assertEqual(selection.status_code, 302)
        review = client.get(selection.url)
        self.assertEqual([row["loan"].pk for row in review.context["rows"]], pair)
        mixed = client.post(url, {"loans": pair, "tickets": loans[2].loan_number})
        self.assertEqual(mixed.status_code, 302)
        self.assertContains(
            client.post(url, {"loans": pair, "tickets": first.loan_number}),
            "already selected",
        )
        self.assertContains(
            client.post(url, {"ids": str(first.pk), "loans": pair, "tickets": ""}),
            "already selected",
        )
        self.assertEqual(
            client.post(
                url, {"loans": [first.pk, first.pk], "tickets": ""}
            ).status_code,
            400,
        )
        self.assertEqual(
            client.post(url, {"loans": [2**62], "tickets": ""}).status_code, 404
        )
        duplicate = client.post(
            url, dict(tickets=f"{first.loan_number} {first.loan_number}")
        )
        self.assertContains(duplicate, "Remove duplicate")
        self.assertEqual(
            client.get(url, dict(ids="9223372036854775807")).status_code, 404
        )
        page = client.get(url, dict(ids=ids))
        self.assertEqual(len(page.context["rows"]), 50)
        self.assertEqual(
            client.get(url, dict(ids=ids, page=2)).context["rows"][0]["loan"], loans[-1]
        )
        row = page.context["rows"][0]
        data = dict(
            loan_id=first.pk,
            token=row["token"],
            day=self.today,
            actual="0",
            confirmed="on",
            returned="on",
        )
        sequence = first.series.number_sequences.get(document_kind="PAWN_LOAN_RELEASE")
        next_number = sequence.next_number
        sequence.is_active = False
        sequence.save(update_fields=["is_active"])
        unavailable = client.get(url, {"ids": first.pk})
        self.assertContains(unavailable, "Release numbering required")
        self.assertContains(unavailable, "Record payment only")
        self.assertNotContains(unavailable, 'class="returned"')
        self.assertEqual(client.post(url, data).status_code, 409)
        self.assertFalse(first.current_state_payments.exists())
        sequence.refresh_from_db()
        self.assertEqual(sequence.next_number, next_number)
        sequence.is_active = True
        sequence.save(update_fields=["is_active"])
        self.assertContains(client.get(url, {"ids": first.pk}), 'class="returned"')
        viewer = get_user_model().objects.create_user(username="settlement-viewer")
        role, _ = Role.objects.get_or_create(name="Viewer")
        Membership.objects.create(company=self.tenant, user=viewer, role=role)
        client.force_login(viewer)
        self.assertEqual(client.get(url, dict(ids=ids)).status_code, 403)
        self.assertEqual(client.post(url, data).status_code, 403)
        client.force_login(self.actor)
        set_current_state_release_hold(
            first.pk,
            actor=self.actor,
            held=True,
            reference="H1",
            reason="Check packet",
            expected_revision=first.current_balance.revision,
        )
        self.assertEqual(client.post(url, data).status_code, 409)
        self.assertFalse(first.current_state_payments.exists())
        later = self.today + timedelta(days=40)
        with patch("django.utils.timezone.localdate", return_value=later):
            loan = loans[1]
            page = client.get(
                url,
                {
                    "ids": f"{loan.pk},{loans[2].pk}",
                    f"d{loans[2].pk}": self.today.isoformat(),
                },
            )
            row, earlier = page.context["rows"]
            self.assertGreater(row["interest"], 0)
            self.assertEqual(earlier["interest"], 0)
            data.update(loan_id=loan.pk, token=row["token"], actual=row["interest"])
            self.assertEqual(client.post(url, data).status_code, 409)
            data["day"] = later
            del data["returned"]
            response = client.post(url, data)
            self.assertEqual(response.status_code, 200, response.content)
            self.assertEqual(
                loan.current_state_payments.get().interest_paid, row["interest"]
            )
            pickup = client.get(url, {"ids": loan.pk}).context["rows"][0]
            self.assertEqual(pickup.get("interest"), 0, pickup.get("error"))
            data.update(returned="on", token=pickup["token"], actual="0")
            response = client.post(url, data)
            self.assertEqual(response.status_code, 200, response.content)
            self.assertEqual(loan.current_state_payments.count(), 1)

    def test_bulk_single_payment_rolls_back_and_replays(self):
        from uuid import uuid4
        from apps.tenant_apps.loans.models import PawnReleaseBatch

        self.start_active_trial()
        loans = [
            originate_current_state_loan(
                self.command(), actor=self.actor, initial_interest=20, initial_fees=5
            )
            for _ in range(2)
        ]
        client = self.make_workspace_client()
        client.force_login(self.actor)
        url = reverse("workspace_loans:settlements", args=[self.tenant.slug])
        page = client.get(url, {"ids": ",".join(str(loan.pk) for loan in loans)})
        data = dict(
            single_payment="on",
            request_key=str(uuid4()),
            paid_by="Test payer",
            payment_reference="Test ref",
            count=2,
            total="1045.00",
        )
        for i, row in enumerate(page.context["rows"]):
            for key, value in dict(
                loan_id=row["loan"].pk,
                day=str(row["day"]),
                actual="20" if i else "15",
                difference="" if i else "concession",
                token=row["token"],
                returned="on",
                confirmed="on",
            ).items():
                data[f"{i}-{key}"] = value
        for key, invalid in [
            ("1-returned", ""),
            ("1-loan_id", loans[0].pk),
            ("1-day", str(self.today - timedelta(days=1))),
            ("1-token", "stale"),
            ("total", "1046.00"),
            ("count", 21),
        ]:
            self.assertIn(
                client.post(url, {**data, key: invalid}).status_code, (400, 409)
            )
            self.assertFalse(PawnReleaseBatch.objects.exists())
            for loan in loans:
                loan.refresh_from_db()
                self.assertEqual(loan.state, "ACTIVE")
                self.assertFalse(loan.current_state_payments.exists())
                self.assertFalse(loan.releases.exists())
        result = client.post(url, data)
        self.assertEqual(result.status_code, 200, result.content)
        self.assertEqual(client.post(url, data).json(), result.json())
        self.assertEqual(
            client.post(url, {**data, "paid_by": "Changed"}).status_code, 409
        )
        batch = PawnReleaseBatch.objects.get()
        self.assertEqual(batch.total_amount, 1045)
        self.assertEqual(batch.paid_by, "Test payer")
        self.assertEqual(batch.payment_reference, "Test ref")
        self.assertEqual(batch.lines.count(), 2)
        self.assertEqual(client.get(result.json()["batch"]).status_code, 200)
        for loan in loans:
            self.assertEqual(loan.current_state_payments.count(), 1)
            self.assertEqual(loan.releases.count(), 1)

    def test_independent_settlements_actual_interest_hold_and_resume(self):
        self.start_active_trial()
        first, second = [
            originate_current_state_loan(
                self.command(), actor=self.actor, initial_interest=20, initial_fees=5
            )
            for _ in range(2)
        ]
        client = self.make_workspace_client()
        client.force_login(self.actor)
        url = reverse("workspace_loans:settlements", args=[self.tenant.slug])
        from apps.tenant_apps.loans.services.storage_operations import (
            create_storage_location,
            place_or_transfer_collateral,
        )
        from apps.tenant_apps.loans.services.physical_verification import (
            start_physical_verification,
            record_physical_verification_observation,
            complete_physical_verification,
            resolve_physical_verification_discrepancy,
        )
        from apps.tenant_apps.data_portability.simple_business_data import (
            export_simple_business_data,
        )
        from apps.tenant_apps.data_portability.simple_business_import import (
            preview_simple_business_data,
        )

        location = None
        for level in ("BRANCH", "VAULT", "CABINET", "BOX"):
            location = create_storage_location(
                workspace=self.tenant,
                level=level,
                code=level + "1",
                name=level + "1",
                parent=location,
                actor=self.actor,
            )
        item = first.collateral_items.get()
        place_or_transfer_collateral(
            item.pk, destination_id=location.pk, reason="", actor=self.actor
        )
        page = client.post(
            url,
            {
                "tickets": f"{first.loan_number}\t15\t{self.today}\n{second.loan_number}\t22\t{self.today:%d/%m/%Y}"
            },
        )
        self.assertContains(page, "BOX1")
        self.assertEqual(page.context["rows"][0]["actual"], 15)
        self.assertContains(
            client.post(url, {"tickets": f"{first.loan_number}\tinvalid"}),
            "Check interest",
        )
        self.assertContains(page, "Mark all selected as returned")
        rows = page.context["rows"]
        self.assertEqual(rows[0].get("interest"), Decimal("20"), rows[0].get("error"))
        data = dict(
            loan_id=first.pk,
            token=rows[0]["token"],
            day=self.today,
            confirmed="on",
            actual="15",
        )
        self.assertEqual(client.post(url, data).status_code, 409)
        data["difference"] = "concession"
        response = client.post(url, data)
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(client.post(url, data).status_code, 409)
        first.refresh_from_db()
        self.assertEqual(first.current_balance.total_due, 0)
        self.assertEqual(first.state, "ACTIVE")
        self.assertTrue(
            first.change_log.filter(
                reason__contains="Suggested interest 20.00, accepted 15.00"
            ).exists()
        )
        self.assertEqual(first.collateral_items.get().custody_state, "IN_VAULT")
        data.update(
            loan_id=second.pk, token=rows[1]["token"], returned="on", actual="22"
        )
        self.assertEqual(client.post(url, data).status_code, 409)
        data["difference"] = "correction"
        result = client.post(url, data)
        self.assertEqual(result.status_code, 200, result.content)
        second.refresh_from_db()
        self.assertEqual(second.state, "CLOSED")
        self.assertTrue(
            second.change_log.filter(
                reason__contains="Historical calculation correction"
            ).exists()
        )
        data.pop("difference")
        book = preview_simple_business_data(
            export_simple_business_data(
                workspace_id=self.tenant.pk, as_of_date=self.today
            )
        )
        for loan, interest in ((first, 15), (second, 22)):
            origin = next(
                r for r in book.rows["Loans"] if r["loan_number"] == loan.loan_number
            )
            self.assertEqual(origin["status"], loan.state)
            self.assertEqual(origin["principal_outstanding"], 0)
            collateral = next(
                r for r in book.rows["Collateral"] if r["loan_id"] == origin["loan_id"]
            )
            self.assertEqual(
                collateral["custody_state"], loan.collateral_items.get().custody_state
            )
            payments = [
                r["interest_paid"]
                for r in book.rows["Payments"]
                if r["loan_id"] == origin["loan_id"]
            ]
            self.assertEqual(payments, [interest])
        pickup_url = reverse(
            "workspace_loans:current_state_detail", args=[self.tenant.slug, first.pk]
        )
        available = client.get(pickup_url, {"tab": "payments", "action": "close"})
        self.assertContains(available, "borrower_handover_confirmed")
        payload = {
            f"close-{field}": value
            for field, value in available.context["closure_form"].initial.items()
        } | {"action": "close", "close-borrower_handover_confirmed": "on"}
        session = start_physical_verification(
            scope_location_id=location.pk, actor=self.actor
        )
        expectation = session.expectations.get()
        self.assertEqual(expectation.expected_location, location)
        self.assertTrue(expectation.paid_held)
        observation = record_physical_verification_observation(
            session.pk,
            collateral_item_id=item.pk,
            classification="MISSING",
            actor=self.actor,
        )
        complete_physical_verification(session.pk, actor=self.actor)
        late = client.post(pickup_url, payload)
        self.assertContains(late, "Release is blocked")
        self.assertNotContains(late, "borrower_handover_confirmed")
        self.assertFalse(first.releases.exists())
        pickup = client.get(pickup_url, {"tab": "payments", "action": "close"})
        self.assertContains(pickup, "Pickup blocked")
        self.assertNotContains(pickup, "borrower_handover_confirmed")
        blocked = client.get(url, {"ids": first.pk}).context["rows"][0]
        self.assertIn("error", blocked)
        resolve_physical_verification_discrepancy(
            observation.pk,
            outcome="CONFIRMED_FOUND",
            reason="Packet located and verified",
            actor=self.actor,
        )
        ready = client.get(pickup_url, {"tab": "payments", "action": "close"})
        self.assertContains(ready, "borrower_handover_confirmed")
        page = client.get(url, {"ids": f"{first.pk},{second.pk}"})
        self.assertContains(page, "Paid, still held")
        data.update(
            loan_id=first.pk, token=page.context["rows"][0]["token"], actual="0"
        )
        result = client.post(url, data)
        self.assertEqual(result.status_code, 200, result.content)
        self.assertEqual(client.post(url, data).status_code, 409)
        first.refresh_from_db()
        self.assertEqual(first.state, "CLOSED")
        self.assertEqual(first.current_state_payments.count(), 1)
        self.assertEqual(first.current_state_payments.get().interest_paid, 15)
        summary = client.get(url, {"ids": f"{first.pk},{second.pk}"})
        self.assertContains(summary, "New bulk settlement")
        self.assertContains(summary, "collected at release")
        self.assertNotContains(summary, "Complete settlements")
        self.assertEqual(
            summary.context["collected"], second.releases.get().settlement_amount
        )

    def test_f13_resume_selected_returns_after_independent_receipts_and_hold(self):
        from apps.tenant_apps.loans.services.current_state_closure import (
            set_current_state_release_hold,
        )

        self.start_active_trial()
        released, held, blocked = [
            originate_current_state_loan(self.command(), actor=self.actor)
            for _ in range(3)
        ]
        set_current_state_release_hold(
            blocked.pk,
            actor=self.actor,
            held=True,
            reference="A-13",
            reason="Do not release this packet",
            expected_revision=blocked.current_balance.revision,
        )
        ids = [released.pk, held.pk, blocked.pk]
        client = self.make_workspace_client()
        client.force_login(self.actor)
        url = reverse("workspace_loans:loan_closing_create", args=[self.tenant.slug])

        def review():
            return client.get(url, {"purpose": "CURRENT", "loans": ids})

        first = review()
        self.assertContains(first, "Refresh or resume this selection")
        self.assertContains(first, "Record payment only", count=2)
        self.assertNotContains(first, "Complete selected releases")
        self.assertEqual(first.context["preview"]["quote_token"], "")
        self.assertFalse(PawnLoanPayment.objects.filter(loan_id__in=ids).exists())
        from apps.tenant_apps.loans.services.current_state_closure import (
            release_custody_revision,
        )

        args = dict(
            actor=self.actor,
            effective_date=self.today,
            request_key="A-return",
            settlement_amount=released.current_balance.total_due,
            expected_custody_revision=release_custody_revision(
                released.collateral_items.all()
            ),
            expected_revision=released.current_balance.revision,
            confirmed_borrower_id=released.borrower_id,
        )
        close_current_state_loan(released.pk, **args)
        self.assertTrue(close_current_state_loan(released.pk, **args).already_closed)
        record_current_state_payment(
            held.pk,
            actor=self.actor,
            payment_date=self.today,
            principal_paid=500,
            expected_revision=held.current_balance.revision,
            recognize_interest=False,
        )
        vault = reverse(
            "workspace_loans:pawn_physical_verification_list", args=[self.tenant.slug]
        )
        stock = client.get(vault, {"stock": "paid"})
        self.assertContains(stock, "Paid and held")
        self.assertEqual(
            {item.loan_id for item in stock.context["stock_page"]}, {held.pk}
        )
        unplaced = client.get(vault, {"ticket": held.loan_number, "stock": "unplaced"})
        self.assertContains(unplaced, "Record placement")
        self.assertNotContains(unplaced, released.loan_number)
        client.logout()
        client.force_login(self.actor)
        for _ in range(2):
            resumed = review()
            self.assertContains(resumed, "Completed &middot; packet returned", count=1)
            self.assertContains(resumed, "Settled &middot; pickup pending", count=1)
            self.assertContains(resumed, "Blocked &middot; review required", count=1)
            self.assertNotContains(resumed, "Complete selected releases")
        self.assertCountEqual(
            PawnLoanPayment.objects.filter(loan_id__in=ids).values_list(
                "loan_id", flat=True
            ),
            [released.pk, held.pk],
        )
        self.assertEqual(
            PawnLoanRelease.objects.get(loan_id__in=ids).loan_id, released.pk
        )
        self.assertEqual(
            PawnCollateralItem.objects.filter(
                loan__in=[held, blocked], custody_state="IN_VAULT"
            ).count(),
            2,
        )

    def test_bulk_close_posts_current_loans_with_issuance_switch_off(self):
        self.start_active_trial()
        loans = [
            originate_current_state_loan(self.command(), actor=self.actor)
            for _ in range(2)
        ]
        client = self.make_workspace_client()
        client.force_login(self.actor)
        url = reverse("workspace_loans:loan_closing_create", args=[self.tenant.slug])
        ids = [loan.pk for loan in loans]
        with override_settings(
            CURRENT_STATE_LENDING_ENABLED=True,
            CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["current-state-origination"],
        ):
            for selection in ([ids[0], self.loan.pk], [self.loan.pk]):
                review = client.get(url, {"loans": selection})
                self.assertEqual(review.context["closing_purpose"], "")
                self.assertContains(review, "Record a settlement already completed")
                self.assertNotContains(review, "Complete selected releases")
        with override_settings(CURRENT_STATE_LENDING_ENABLED=False):
            response = client.get(url, {"loans": ids, "settlement_date": "invalid"})
            self.assertContains(
                response, "Enter a valid settlement date", status_code=400
            )
            review = client.get(
                url, {"loans": ids, "settlement_date": self.today.isoformat()}
            )
            self.assertContains(review, "Complete selected releases")
            self.assertTrue(review.context["closing_single_path"])
            self.assertContains(review, 'name="payment_and_handover_confirmed"')
            self.assertEqual(review.context["closing_purpose"], "CURRENT")
            mixed = client.get(url, {"loans": [ids[0], self.loan.pk]})
            self.assertEqual(mixed.context["closing_purpose"], "")
            self.assertNotContains(mixed, "Complete selected releases")
            confirm = {
                "purpose": "CURRENT",
                "action": "complete",
                "loans": ids,
                "payment_and_handover_confirmed": "on",
                "quote_token": review.context["preview"]["quote_token"],
                "request_key": review.context["confirmation_form"].initial[
                    "request_key"
                ],
            }
            for pk in ids:
                confirm[f"collector_{pk}-loan_id"] = pk
                confirm[f"collector_{pk}-collector_type"] = "borrower"
            old_form = confirm.copy()
            old_form.pop("payment_and_handover_confirmed")
            old_form["payment_confirmed"] = "on"
            self.assertContains(client.post(url, old_form), "Review the loan details")
            self.assertFalse(PawnLoanRelease.objects.filter(loan_id__in=ids).exists())
            for pk in ids:
                old_form[f"collector_{pk}-handover_confirmed"] = "on"
            response = client.post(url, old_form)
            self.assertEqual(response.status_code, 302)
            self.assertEqual(client.post(url, confirm).url, response.url)

        self.assertEqual(PawnLoanRelease.objects.filter(loan_id__in=ids).count(), 2)
        for loan in loans:
            self.assertEqual(PawnLoanCurrentBalance.objects.get(loan=loan).total_due, 0)

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["current-state-origination"],
    )
    def test_loan_record_navigation_and_release_search_feedback(self):
        self.start_active_trial()
        client = self.make_workspace_client()
        client.force_login(self.actor)
        routes = {
            "Loans": reverse("workspace_slug_loan_list", args=[self.tenant.slug]),
            "Releases": reverse(
                "workspace_loans:pawn_release_list", args=[self.tenant.slug]
            ),
            "Collateral": reverse(
                "workspace_loans:pawn_collateral_list", args=[self.tenant.slug]
            ),
        }
        for label, url in routes.items():
            with self.subTest(view=label):
                response = client.get(url)
                self.assertContains(response, 'aria-label="Loan records"')
                for tab, destination in routes.items():
                    current = ' aria-current="page"' if tab == label else ""
                    active = " active" if tab == label else ""
                    self.assertContains(
                        response,
                        f'<a class="nav-link{active}"{current} href="{destination}">{tab}</a>',
                        html=True,
                    )
        directory = client.get(routes["Loans"])
        self.assertContains(directory, "Paper books and source documents")
        self.assertContains(directory, "?records=review")
        self.assertContains(directory, "Retained source documents")
        self.assertNotContains(directory, "Record completed loan")

        for label in ("Releases", "Collateral"):
            ordered = client.get(
                routes[label],
                {"q": "sample", "sort": "-borrower"},
                headers={"HX-Request": "true"},
            )
            self.assertContains(ordered, 'class="list-tools"', count=1)
            self.assertContains(ordered, 'id="list-sort" name="sort"', count=1)
            self.assertContains(ordered, 'value="-borrower" selected')
            self.assertContains(ordered, 'value="sample"')
            self.assertEqual(list(ordered.context["table"].order_by), ["-borrower"])

        releases = client.get(routes["Releases"])
        self.assertContains(
            releases, "Releases appear here after you record a pledge handover."
        )
        self.assertNotContains(releases, ">All releases</a>")
        fragment = client.get(
            routes["Releases"], {"q": "missing release"}, headers={"HX-Request": "true"}
        )
        self.assertContains(fragment, "No releases match these filters.")
        self.assertNotContains(fragment, 'aria-label="Loan records"')
        invalid = client.get(routes["Releases"], {"date_from": "invalid"})
        self.assertContains(invalid, "Check the filters to see matching records.")
        collateral = client.get(routes["Collateral"], {"q": "missing pledge"})
        self.assertContains(collateral, "No collateral matches these filters.")

        from .test_staff_completion import StaffCompletionTests

        reader, _ = StaffCompletionTests.staff(
            self, "loan-record-reader", ("data_view",)
        )
        client.force_login(reader)
        read_only_releases = client.get(routes["Releases"])
        self.assertContains(read_only_releases, 'aria-label="Loan records"')
        self.assertNotContains(read_only_releases, ">Close / release loans</a>")

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["current-state-origination"],
    )
    def test_borrower_and_loan_screens_keep_counter_work_in_context(self):
        from urllib.parse import urlencode

        self.start_active_trial()
        loan = originate_current_state_loan(self.command(), actor=self.actor)
        record_current_state_payment(
            loan.pk,
            actor=self.actor,
            payment_date=self.today,
            principal_paid=100,
            expected_revision=loan.current_balance.revision,
            recognize_interest=False,
        )
        client = self.make_workspace_client()
        client.force_login(self.actor)
        slug = self.tenant.slug
        borrowers_url = reverse("workspace_slug_parties", args=[slug])
        borrowers = client.get(borrowers_url, {"q": loan.borrower.display_name})
        self.assertContains(
            borrowers, '<h1 id="directory-title">Borrowers</h1>', html=True
        )
        self.assertContains(borrowers, "Add borrower")
        borrower_url = reverse(
            "workspace_slug_party_detail", args=[slug, loan.borrower_id]
        )
        borrower = client.get(borrower_url)
        self.assertContains(borrower, "New loan")
        self.assertContains(borrower, "View active and closed loans")
        self.assertNotContains(borrower, "Prepare this customer")
        history = client.get(borrower_url, {"tab": "loans"})
        self.assertEqual(history.context["active_tab"], "loans")
        self.assertContains(history, loan.loan_number)
        self.assertEqual(
            client.get(borrower_url, {"tab": "unknown"}).context["active_tab"],
            "overview",
        )

        list_url = reverse("workspace_slug_loan_list", args=[slug])
        filters = {"q": loan.loan_number, "state": "", "amounts": "1"}
        directory = client.get(list_url, filters)
        self.assertContains(directory, f'href="{borrower_url}"')
        self.assertContains(
            directory, f'aria-label="Quick actions for loan {loan.loan_number}"'
        )
        self.assertContains(directory, "Recorded total")
        self.assertContains(directory, "&#8377;400")
        counter_target = reverse(
            "workspace_loans:current_state_detail", args=[slug, loan.pk]
        )
        self.assertContains(
            directory, f"{counter_target}?tab=payments&amp;action=payment"
        )
        return_to = list_url + "?" + urlencode(filters)
        detail_url = reverse("workspace_loans:pawn_loan_detail", args=[slug, loan.pk])
        detail = client.get(detail_url, {"return_to": return_to}, follow=True)
        self.assertContains(detail, f'href="{return_to.replace("&", "&amp;")}"')
        self.assertContains(detail, "Back to results")
        self.assertContains(detail, "More loan actions")
        self.assertNotContains(detail, "Recommended next action")
        dashboard_url = reverse("workspace_slug_dashboard", args=[slug])
        direct_detail = client.get(counter_target, {"return_to": dashboard_url})
        self.assertContains(direct_detail, "Back to loans")
        self.assertContains(direct_detail, f'href="{list_url}"')
        payment = client.get(
            counter_target,
            {
                "tab": "payments",
                "action": "payment",
                "return_to": return_to,
            },
        )
        self.assertContains(payment, f'href="{return_to.replace("&", "&amp;")}"')
        self.assertContains(payment, 'id="payment-action"')

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["current-state-origination"],
    )
    def test_top_up_renewal_reviews_cash_retains_pledge_and_retries_once(self):
        from apps.tenant_apps.loans.selectors.owner_reports import get_owner_report
        from apps.tenant_apps.loans.selectors.pledge_book import pledge_book_report
        from apps.tenant_apps.loans.services.chronological_issuance import (
            enable_chronological_tickets,
        )

        self.start_active_trial()
        source = originate_current_state_loan(
            self.command(), actor=self.actor, initial_interest=20, initial_fees=5
        )
        series = LoanSeries.objects.create(
            workspace=self.tenant, license=source.license, code="R", name="Renewals"
        )
        LoanNumberSequence.objects.create(
            workspace=self.tenant,
            series=series,
            document_kind="PAWN_LOAN",
            prefix="RN-",
            width=5,
            maximum_number=10000,
        )
        enable_chronological_tickets(series, minimum=51, actor=self.actor)
        from apps.tenant_apps.loans.models import PawnLendingSettings

        PawnLendingSettings.objects.create(
            workspace=self.tenant,
            license=source.license,
            series=series,
            overrides={"partial_month_method": "STARTED_WEEKS"},
        )
        source_terms = source.agreed_interest_terms.copy()
        item = source.collateral_items.get()
        client = self.make_workspace_client()
        client.force_login(self.actor)
        url = reverse(
            "workspace_loans:pawn_loan_renew", args=[self.tenant.slug, source.pk]
        )
        self.assertContains(client.get(url), "Renew with or without a top-up")
        data = {
            "top_up": "100.00",
            "series": series.pk,
            "tenure_months": 6,
        }
        with override_settings(CURRENT_STATE_LENDING_ENABLED=False):
            self.assertEqual(client.get(url).status_code, 404)
            self.assertEqual(
                client.post(url, data | {"entry_mode": "paper"}).status_code, 404
            )
        self.assertFalse(PawnLoanRenewal.objects.filter(source_loan=source).exists())
        self.assertFalse(series.pawn_loans.exists())
        reviewed = client.post(url, data | {"action": "preview"})
        self.assertContains(reviewed, "Settlement review")
        self.assertEqual(reviewed.context["review"].net_payout, Decimal("75.00"))
        token = reviewed.context["review_token"]
        confirmation = {"action": "renew", "confirmed": "on", "review_token": token}

        balance = source.current_balance
        record_current_state_payment(
            source.pk,
            actor=self.actor,
            payment_date=self.today,
            principal_paid=10,
            expected_revision=balance.revision,
        )
        self.assertContains(
            client.post(url, data | confirmation), "The renewal changed."
        )
        self.assertFalse(PawnLoanRenewal.objects.exists())

        reviewed = client.post(url, data | {"action": "preview"})
        confirmation["review_token"] = reviewed.context["review_token"]
        with patch(
            "apps.tenant_apps.loans.services.current_state_renewal.carry_storage_to_renewal_successor",
            side_effect=ValueError("Storage transfer failed."),
        ):
            self.assertContains(
                client.post(url, data | confirmation), "Storage transfer failed."
            )
        self.assertFalse(PawnLoanRenewal.objects.exists())
        self.assertFalse(series.pawn_loans.exists())
        self.assertEqual(LoanNumberSequence.objects.get(series=series).next_number, 1)
        source.refresh_from_db()
        self.assertEqual(source.state, "ACTIVE")
        self.assertEqual(source.current_balance.total_due, 515)
        self.assertIsNone(source.product_version_id)
        from apps.tenant_apps.loans.models import LegacyRepaymentTerms

        LegacyRepaymentTerms.objects.filter(pk=self.loan.product_version_id).update(
            status="RETIRED"
        )
        response = client.post(url, data | confirmation)
        self.assertEqual(response.status_code, 302)
        renewal = PawnLoanRenewal.objects.get(source_loan=source)
        successor = renewal.successor_loan
        self.assertRedirects(
            response,
            reverse(
                "workspace_loans:current_state_detail",
                args=[self.tenant.slug, successor.pk],
            ),
        )
        source.refresh_from_db()
        self.assertEqual(source.state, "CLOSED")
        self.assertEqual(source.current_balance.total_due, 0)
        self.assertEqual(successor.current_balance.total_due, 590)
        self.assert_live_exposure(source, None)
        self.assert_live_exposure(successor, 590)
        self.assertEqual(successor.series_id, series.pk)
        self.assertEqual(successor.sequence_number, 51)
        self.assertEqual(successor.loan_number, "RN-00051")
        self.assertEqual(source.agreed_interest_terms, source_terms)
        self.assertEqual(
            successor.advance_interest_deducted, renewal.successor_advance_interest
        )
        self.assertEqual(
            successor.fees_deducted_at_payout, renewal.successor_deducted_fees
        )
        self.assertEqual(
            successor.agreed_interest_terms["partial_month_method"], "STARTED_WEEKS"
        )
        self.assertEqual(LoanNumberSequence.objects.get(series=series).next_number, 1)
        self.assertNotEqual(source.loan_number, successor.loan_number)
        self.assertEqual(
            renewal.valuation_snapshot["net_cash_paid_to_customer"], "75.00"
        )
        self.assertIsNone(renewal.settlement_event_id)
        self.assertFalse(
            PawnLoanEvent.objects.filter(loan__in=[source, successor]).exists()
        )
        self.assertEqual(PawnLoanPayment.objects.filter(loan=source).count(), 1)
        item.refresh_from_db()
        self.assertEqual(item.custody_state, "RENEWAL_TRANSFERRED")
        self.assertEqual(
            successor.collateral_items.get(renewed_from=item).custody_state, "IN_VAULT"
        )
        self.assertRedirects(client.post(url, data | confirmation), response.url)
        self.assertIsNone(successor.product_version_id)
        self.assertRedirects(client.post(url, data | confirmation), response.url)
        self.assertEqual(PawnLoanRenewal.objects.filter(source_loan=source).count(), 1)
        memo = client.get(
            reverse(
                "workspace_loans:pawn_loan_renewal_pdf",
                args=[self.tenant.slug, renewal.pk],
            )
        )
        self.assertEqual(memo.status_code, 200)
        self.assertEqual(memo["Content-Type"], "application/pdf")
        options = dict(as_of_date=self.today, start_date=self.today)
        source_report = get_owner_report(
            section="cash_daybook",
            series_id=source.series_id,
            query=source.loan_number,
            **options,
        )
        successor_report = get_owner_report(
            section="cash_daybook",
            series_id=successor.series_id,
            query=successor.loan_number,
            **options,
        )
        combined = get_owner_report(
            section="cash_daybook",
            query=source.borrower.display_name,
            **options,
        )
        label = f"Renewal {renewal.renewal_number}"
        (row,) = [
            item["cells"] for item in combined["rows"] if item["cells"][3] == label
        ]
        self.assertEqual(row[4:9], (0, 75, 0, 0, 0))
        self.assertEqual(row[0], source.loan_number)
        self.assertEqual(source_report["totals"], combined["totals"])
        self.assertEqual(successor_report["totals"][4:11], (0,) * 7)
        self.assertIn(
            ("Known cash paid at renewal (INR)", Decimal("75"), 0), combined["details"]
        )
        self.assertIn(
            ("Known cash paid at renewal (INR)", Decimal("0"), 0),
            successor_report["details"],
        )
        book = pledge_book_report(
            workspace=self.tenant,
            actor=self.actor,
            license_id=source.license_id,
            start=self.today,
            end=self.today,
            cutoff=self.today,
        )
        entries = {entry["loan_id"]: entry for entry in book.entries}
        self.assertIn(
            "collateral retained in successor pledge", entries[source.pk]["closures"]
        )
        self.assertIn(
            f"Renewal {renewal.renewal_number}; principal carried Rs 490, actual net top-up paid Rs 75.",
            entries[successor.pk]["warnings"],
        )
        self.assertFalse(entries[successor.pk]["payments"])
        self.assertIn(source.loan_number, successor_report["rows"][0]["cells"][-1])
        origin = successor.change_log.get(event_kind="CURRENT_STATE_ORIGINATED")
        self.assertNotIn("payout", origin.metadata)
        LoanChangeLog.objects.create(
            workspace=self.tenant,
            loan=successor,
            event_kind=origin.event_kind,
            from_state=origin.from_state,
            to_state=origin.to_state,
            actor=self.actor,
            metadata=origin.metadata
            | {
                "payout": {
                    "date": self.today.isoformat(),
                    "principal": "590",
                    "net_cash": "590",
                    "advance_interest": "0",
                    "deducted_fees": "0",
                }
            },
        )
        self.assertEqual(
            get_owner_report(
                section="cash_daybook", query=source.borrower.display_name, **options
            )["totals"],
            combined["totals"],
        )
        for lookup, count in ((source.loan_number, 1), (successor.loan_number, 0)):
            monthly = get_owner_report(
                section="monthly_business", as_of_date=self.today, query=lookup
            )
            figures = {item["cells"][0]: item["cells"][1] for item in monthly["rows"]}
            self.assertEqual(figures["Renewals recorded"], count)
        activity = get_business_overview(
            workspace=self.tenant,
            activity_start=self.today,
            activity_end=self.today,
        )["activity"]
        self.assertEqual(activity["renewals"], 1)
        self.assertEqual(activity["new_loans"], 2)
        self.assertEqual(activity["new_loan_cash"], 1500)
        export = client.get(
            reverse(
                "workspace_loans:pawn_loan_report_export",
                args=[self.tenant.slug, "cash_daybook", "csv"],
            ),
            {"as_of": self.today, "from_date": self.today, "q": source.loan_number},
        )
        self.assertContains(export, label)

    def test_current_issue_cannot_omit_historical_only_measurements(self):
        from dataclasses import replace
        from django.core.exceptions import ValidationError

        command = self.command()
        for key in ("net_weight", "purity_percentage"):
            with (
                self.subTest(key=key),
                self.assertRaises((ValueError, ValidationError)),
            ):
                originate_current_state_loan(
                    replace(
                        command,
                        collateral=(replace(command.collateral[0], **{key: None}),),
                    ),
                    actor=self.actor,
                )
        self.assertFalse(
            PawnLoan.objects.filter(borrower_id=command.borrower_id).exists()
        )

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["current-state-origination"],
    )
    def test_f13_zero_top_up_refinances_only_principal_after_separate_interest(self):
        from dataclasses import replace
        from apps.tenant_apps.loans.services.current_state_renewal import (
            preview_current_state_renewal,
        )

        self.start_active_trial()
        command = self.command()
        item = replace(
            command.collateral[0],
            allocated_principal=Decimal("40000"),
            latest_appraised_value=Decimal("80000"),
        )
        loan = originate_current_state_loan(
            replace(
                command,
                product_version_id=None,
                principal_amount=Decimal("40000"),
                collateral=(item,),
            ),
            actor=self.actor,
            initial_interest=1000,
        )
        terms = dict(
            actor=self.actor,
            top_up=Decimal("0"),
            series_id=loan.series_id,
            tenure_months=6,
        )
        from .test_statutory_notices import on_day

        day = self.today + timedelta(days=1)
        self.enterContext(on_day(day))
        with self.assertRaisesMessage(ValueError, "interest separately"):
            preview_current_state_renewal(loan, **terms)
        record_current_state_payment(
            loan.pk,
            actor=self.actor,
            payment_date=day,
            interest_paid=1000,
            expected_revision=1,
            recognize_interest=False,
        )
        loan.refresh_from_db()
        from apps.tenant_apps.loans.services.current_state_renewal import (
            renew_current_state_loan,
        )
        from apps.tenant_apps.loans.selectors.owner_reports import get_owner_report

        client = self.make_workspace_client()
        client.force_login(self.actor)
        url = reverse(
            "workspace_loans:pawn_loan_renew", args=[self.tenant.slug, loan.pk]
        )
        form = {"top_up": "0", "series": loan.series_id, "tenure_months": 6}
        reviewed = client.post(url, form | {"action": "preview"})
        self.assertContains(reviewed, "Cash exchanged")
        self.assertContains(reviewed, "Principal carried forward")
        review = preview_current_state_renewal(loan, **terms)
        self.assertEqual(review.net_payout, 0)
        args = dict(
            **terms,
            expected_revision=review.revision,
            product_version_id=review.command.product_version_id,
        )
        self.assertEqual(
            client.post(
                url,
                form
                | {
                    "action": "renew",
                    "confirmed": "on",
                    "review_token": reviewed.context["review_token"],
                },
            ).status_code,
            302,
        )
        renewal = PawnLoanRenewal.objects.get(source_loan=loan)
        self.assertEqual(renew_current_state_loan(loan.pk, **args).pk, renewal.pk)
        loan.refresh_from_db()
        successor = renewal.successor_loan
        self.assertEqual(loan.state, "CLOSED")
        self.assertEqual(loan.current_balance.principal_outstanding, 0)
        self.assertEqual(successor.current_balance.principal_outstanding, 40000)
        self.assertEqual(renewal.source_principal_amount, 40000)
        self.assertEqual(renewal.principal_paid, 0)
        self.assertEqual(renewal.interest_settled, 0)
        self.assertNotEqual(loan.loan_number, successor.loan_number)
        self.assertEqual(loan.current_state_payments.get().total_paid, 1000)
        self.assertFalse(successor.current_state_payments.exists())
        item = successor.collateral_items.get()
        self.assertEqual(item.renewed_from_id, loan.collateral_items.get().pk)
        self.assertEqual(item.custody_state, "IN_VAULT")
        self.assertNotEqual(item.renewed_from.custody_state, "IN_VAULT")
        report = get_owner_report(
            section="cash_daybook",
            as_of_date=day,
            start_date=day,
            query="Simple borrower",
        )
        self.assertEqual(report["totals"][4:8], (1000, 0, 0, 1000))
        daily = get_owner_report(
            section="daily", as_of_date=day, query="Simple borrower"
        )
        totals = {name: amount for name, amount, _ in daily["details"]}
        self.assertEqual(totals["Opening principal"], 40000)
        self.assertEqual(totals["Principal originated"], 40000)
        self.assertEqual(totals["Principal settled"], 40000)
        self.assertEqual(totals["Closing principal"], 40000)
        self.assertEqual(totals["Physical handovers recorded"], 0)
        from apps.tenant_apps.loans.services.report_exports import (
            _recorded_renewal_cash,
        )

        self.assertIn("received 0.00, paid 0.00", _recorded_renewal_cash(renewal))
        from .test_pawn_recovery import PawnRecoveryTests

        PawnRecoveryTests.export(self)
        PawnRecoveryTests.empty(self)
        self.assertTrue(PawnRecoveryTests.restore(self, commit=True)["committed"])
        renewal.refresh_from_db()
        self.assertEqual(
            renewal.successor_loan.current_balance.principal_outstanding, 40000
        )
        self.assertEqual(
            renewal.source_loan.current_state_payments.get().interest_paid, 1000
        )
        self.assertEqual(
            renewal.successor_loan.collateral_items.get().renewed_from_id,
            item.renewed_from_id,
        )

    def test_owner_cash_report_records_net_renewal_collection(self):
        from apps.tenant_apps.loans.selectors.owner_reports import get_owner_report
        from apps.tenant_apps.loans.services.current_state_renewal import (
            preview_current_state_renewal,
            renew_current_state_loan,
        )

        self.start_active_trial()
        source = originate_current_state_loan(
            self.command(), actor=self.actor, initial_interest=30, initial_fees=5
        )
        terms = dict(
            top_up=Decimal("10"),
            series_id=source.series_id,
            tenure_months=6,
        )
        review = preview_current_state_renewal(source, actor=self.actor, **terms)
        self.assertEqual(review.net_payout, -25)
        renewal = renew_current_state_loan(
            source.pk,
            actor=self.actor,
            expected_revision=review.revision,
            product_version_id=review.command.product_version_id,
            **terms,
        )
        report = get_owner_report(
            section="cash_daybook",
            as_of_date=self.today,
            start_date=self.today,
            query=source.loan_number,
        )
        (row,) = [
            item["cells"]
            for item in report["rows"]
            if item["cells"][3] == f"Renewal {renewal.renewal_number}"
        ]
        self.assertEqual(row[4:9], (25, 0, None, None, None))
        self.assertEqual(report["totals"][4], 25)

    def test_customer_message_uses_accepted_balance_and_maturity(self):
        from django.core.exceptions import ValidationError
        from apps.tenant_apps.party.services.communications import message

        self.start_active_trial()
        loan = originate_current_state_loan(self.command(), actor=self.actor)
        self.assertIn("500.00", message(self.tenant, loan, "status", "en"))
        self.assertIn("due date", message(self.tenant, loan, "due", "en"))
        with patch(
            "django.utils.timezone.localdate",
            return_value=self.today + timedelta(days=365),
        ):
            with self.assertRaises(ValidationError):
                message(self.tenant, loan, "due", "en")

    def test_directory_orders_accepted_principal_and_interest(self):
        from apps.tenant_apps.loans.selectors.directory_metrics import borrower_ranking
        from apps.tenant_apps.loans.services.current_state_payoff import (
            suggest_current_state_interest,
        )

        self.start_active_trial()
        loan = originate_current_state_loan(self.command(), actor=self.actor)
        client = self.make_workspace_client()
        client.force_login(self.actor)
        url = reverse("workspace_loans:pawn_loan_list", args=[self.tenant.slug])
        for sort, first in (
            ("outstanding", loan.pk),
            ("outstanding_desc", self.loan.pk),
        ):
            rows = client.get(url, {"sort": sort}).context["directory_rows"]
            self.assertEqual(rows[0]["loan"].pk, first)
        query = {"borrower": loan.borrower_id}
        rows = client.get(url, {**query, "sort": "outstanding_desc"}).context[
            "directory_rows"
        ]
        self.assertEqual(rows[0]["metric"], Decimal("500"))
        snapshot = refresh_loan_risk_snapshot(loan.pk, as_of_date=self.today)
        rows = client.get(url, {**query, "sort": "ltv_desc"}).context["directory_rows"]
        snapshot.refresh_from_db()
        self.assertIsNotNone(snapshot.ltv_ratio)
        self.assertEqual(rows[0]["metric"], snapshot.ltv_ratio)
        ranking = borrower_ranking(
            type(loan.borrower).objects.filter(pk=loan.borrower_id),
            workspace_id=self.tenant.pk,
            key="ltv",
        )
        self.assertEqual(ranking[loan.borrower_id], (1, snapshot.ltv_ratio))
        later = self.today + timedelta(days=62)
        with patch("django.utils.timezone.localdate", return_value=later):
            stale = client.get(url, {**query, "sort": "ltv"}).context["directory_rows"]
            self.assertIsNone(stale[0]["metric"])
            rows = client.get(url, {**query, "sort": "interest_desc"}).context[
                "directory_rows"
            ]
        balance = loan.current_balance
        expected = balance.interest_outstanding + suggest_current_state_interest(
            loan, balance, payoff_date=later
        )
        self.assertGreater(expected, 0)
        self.assertEqual(rows[0]["metric"], expected)

    def command(self):
        borrower = Party.objects.create(display_name="Simple borrower")
        return CreatePawnDraftCommand(
            workspace_id=self.tenant.pk,
            borrower_id=borrower.pk,
            license_id=self.loan.license_id,
            series_id=self.loan.series_id,
            product_version_id=None,
            principal_amount=Decimal("500"),
            monthly_interest_rate=Decimal("2"),
            loan_date=self.today,
            tenure_months=6,
            collateral=(
                CollateralDraftInput(
                    description="Gold chain",
                    metal="GOLD",
                    gross_weight=Decimal("1"),
                    net_weight=Decimal("1"),
                    purity_percentage=Decimal("100"),
                    latest_appraised_value=Decimal("1000"),
                    allocated_principal=Decimal("500"),
                ),
            ),
        )

    def test_f06_native_recovery_reconciles_product_free_partial_receipt(self):
        from dataclasses import replace
        from .test_pawn_recovery import PawnRecoveryTests

        loan = originate_current_state_loan(
            replace(self.command(), product_version_id=None), actor=self.actor
        )
        payment = record_current_state_payment(
            loan.pk,
            actor=self.actor,
            payment_date=self.today,
            principal_paid=100,
            expected_revision=1,
        )
        original = PawnRecoveryTests.export(self)
        row = next(row for row in original["reconciliation"] if row["id"] == loan.pk)
        self.assertEqual(Decimal(row["principal"]), 400)
        PawnRecoveryTests.empty(self)
        self.assertFalse(PawnRecoveryTests.restore(self)["committed"])
        self.assertTrue(PawnRecoveryTests.restore(self, commit=True)["committed"])
        loan.refresh_from_db()
        self.assertIsNone(loan.product_version_id)
        self.assertEqual(loan.current_balance.principal_outstanding, 400)
        payment.refresh_from_db()
        self.assertEqual(payment.principal_paid, 100)
        restored = PawnRecoveryTests.export(self)
        for key in ("tables", "reconciliation", "files"):
            self.assertEqual(original[key], restored[key])

    def test_f02_product_free_item_terms_survive_default_changes(self):
        from dataclasses import replace
        from apps.tenant_apps.loans.models import PawnLendingSettings

        settings = PawnLendingSettings.objects.create(
            workspace=self.tenant,
            license=self.loan.license,
            series=self.loan.series,
            overrides={
                "gold_monthly_interest_rate": "0.75",
                "silver_monthly_interest_rate": "1",
            },
            updated_by=self.actor,
        )
        command = self.command()
        gold = replace(
            command.collateral[0],
            allocated_principal=Decimal("40000"),
            latest_appraised_value=Decimal("60000"),
        )
        silver = replace(
            gold,
            metal="SILVER",
            description="Silver chain",
            allocated_principal=Decimal("10000"),
            latest_appraised_value=Decimal("20000"),
        )
        loan = originate_current_state_loan(
            replace(
                command,
                product_version_id=None,
                collateral=(gold, silver),
                principal_amount=Decimal("50000"),
            ),
            actor=self.actor,
        )
        settings.overrides = {
            "gold_monthly_interest_rate": "2",
            "silver_monthly_interest_rate": "3",
        }
        settings.save()
        loan.refresh_from_db()
        self.assertEqual(loan.principal_amount, Decimal("50000"))
        amounts = {
            item.metal: item.allocated_principal * item.monthly_interest_rate / 100
            for item in loan.collateral_items.all()
        }
        self.assertEqual(amounts, {"GOLD": Decimal("300"), "SILVER": Decimal("100")})
        self.assertEqual(sum(amounts.values()), Decimal("400"))

    def test_current_issue_saves_terms_without_a_catalogue_lookup(self):
        from dataclasses import replace
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        from apps.tenant_apps.loans.models import LegacyRepaymentTerms

        command = replace(self.command(), product_version_id=None)
        with CaptureQueriesContext(connection) as queries:
            loan = originate_current_state_loan(command, actor=self.actor)
        self.assertFalse(
            any(LegacyRepaymentTerms._meta.db_table in q["sql"] for q in queries)
        )
        loan.refresh_from_db()
        self.assertIsNone(loan.product_version_id)
        self.assertIsNone(loan.agreed_repayment_terms)
        self.assertEqual(loan.tenure_months, command.tenure_months)
        self.assertTrue(loan.agreed_interest_terms)
        self.assertEqual(
            loan.collateral_items.get().allocated_principal, loan.principal_amount
        )

    def test_workspace_interest_preference_is_frozen_at_issue(self):
        from apps.tenant_apps.loans.services.current_lending_settings import (
            resolve_current_lending_defaults,
            save_current_lending_defaults,
        )

        def choose(basis):
            defaults = resolve_current_lending_defaults(workspace_id=self.tenant.pk)
            effective = resolve_current_lending_defaults(
                workspace_id=self.tenant.pk,
                license_id=self.loan.license_id,
                series_id=self.loan.series_id,
            )
            save_current_lending_defaults(
                workspace=self.tenant,
                license_id=None,
                series_id=None,
                actor=self.actor,
                overrides=dict(effective.values, interest_basis=basis),
                expected_revision=defaults.revision,
            )

        self.start_active_trial()
        first = originate_current_state_loan(self.command(), actor=self.actor)
        choose("ORIGINAL")
        second = originate_current_state_loan(self.command(), actor=self.actor)
        choose("OUTSTANDING")
        third = originate_current_state_loan(self.command(), actor=self.actor)
        for loan, expected in (
            (first, "OUTSTANDING"),
            (second, "ORIGINAL"),
            (third, "OUTSTANDING"),
        ):
            loan.refresh_from_db()
            self.assertEqual(loan.agreed_interest_terms["interest_basis"], expected)

    def assert_live_exposure(self, loan, expected):
        from apps.tenant_apps.loans.selectors.live_risk import live_risk
        from apps.tenant_apps.loans.selectors.rate_impact import projected_positions

        rows, errors = live_risk([loan.pk])
        self.assertFalse(errors)
        projected, compatibility = projected_positions(
            PawnLoan.objects.filter(pk=loan.pk, state="ACTIVE"), today=self.today
        )
        self.assertFalse(compatibility)
        self.assertFalse(LoanRiskSnapshot.objects.filter(loan=loan).exists())
        if expected is None:
            self.assertFalse(rows)
            self.assertFalse(projected)
            return
        self.assertEqual(rows[loan.pk].exposure, expected)
        self.assertEqual(projected[loan.pk].recorded_due, expected)
        self.assertEqual(projected[loan.pk].ltv, rows[loan.pk].collateral.ltv.ltv_ratio)
        return projected[loan.pk].collateral

    def test_product_free_partial_payment_has_one_recorded_position(self):
        from dataclasses import replace
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        from apps.tenant_apps.loans.selectors.current_position import (
            get_current_loan_position,
        )
        from apps.tenant_apps.loans.selectors.exposure import get_pawn_loan_exposure
        from apps.tenant_apps.loans.selectors.delinquency import (
            get_pawn_loan_delinquency,
        )

        loan = originate_current_state_loan(
            replace(self.command(), product_version_id=None), actor=self.actor
        )
        self.assert_live_exposure(loan, 500)
        record_current_state_payment(
            loan.pk,
            actor=self.actor,
            payment_date=self.today,
            principal_paid=100,
            expected_revision=1,
        )
        # This payment recognized the first period. Only accepted interest
        # joins the remaining principal in live exposure.
        loan.current_balance.refresh_from_db()
        self.assertEqual(loan.current_balance.interest_outstanding, 10)
        self.assert_live_exposure(loan, 410)
        with CaptureQueriesContext(connection) as queries:
            position = get_current_loan_position(loan.pk, as_of_date=self.today)
            self.assertEqual(position.principal_outstanding, Decimal("400"))
            for reader, expected in (
                (get_pawn_loan_exposure, position.exposure),
                (get_pawn_loan_delinquency, position.delinquency),
            ):
                self.assertEqual(reader(loan.pk, as_of_date=self.today), expected)
                with self.assertRaisesMessage(ValueError, "before their position date"):
                    reader(loan.pk, as_of_date=self.today - timedelta(days=1))
        self.assertFalse(
            any(
                (
                    "loans_loanproduct" in q["sql"]
                    or "loans_legacyrepaymentterms" in q["sql"]
                )
                for q in queries
            )
        )

    def test_current_issue_cannot_lose_saved_rules_or_acquire_a_version(self):
        from dataclasses import replace
        from django.core.exceptions import ValidationError
        from django.db import IntegrityError, transaction

        loan = originate_current_state_loan(
            replace(self.command(), product_version_id=None), actor=self.actor
        )
        for missing in (None, {}):
            with self.assertRaises(IntegrityError), transaction.atomic():
                PawnLoan.objects.filter(pk=loan.pk).update(
                    agreed_interest_terms=missing
                )
        with self.assertRaises(IntegrityError), transaction.atomic():
            PawnLoan.objects.filter(pk=loan.pk).update(
                agreed_interest_terms=None,
                unknown_rules_recorded_on=loan.loan_date + timedelta(days=1),
            )
        loan.product_version_id = self.loan.product_version_id
        with self.assertRaisesMessage(ValidationError, "immutable"):
            loan.save()

    def test_current_issue_rejects_any_explicit_version_without_catalogue_reads(self):
        from dataclasses import replace
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        from apps.tenant_apps.loans.services.pawn_drafts import PawnDraftError

        for version_id in (self.loan.product_version_id, 99999999):
            command = replace(self.command(), product_version_id=version_id)
            with CaptureQueriesContext(connection) as queries:
                with self.assertRaisesMessage(PawnDraftError, "Use saved terms"):
                    originate_current_state_loan(command, actor=self.actor)
            self.assertFalse(
                any(
                    (
                        "loans_loanproduct" in q["sql"]
                        or "loans_legacyrepaymentterms" in q["sql"]
                    )
                    for q in queries
                )
            )
            self.assertFalse(
                PawnLoan.objects.filter(borrower_id=command.borrower_id).exists()
            )

    def test_numbering_preflight_counts_existing_tickets_and_reports_reversed_dates(
        self,
    ):
        from apps.tenant_apps.loans.selectors.series_chronology import (
            inventory_series_chronology,
        )

        later_number = originate_current_state_loan(self.command(), actor=self.actor)
        self.start_active_trial()
        client = self.make_workspace_client()
        client.force_login(self.actor)
        url = reverse(
            "workspace_loans:series_update",
            args=[self.tenant.slug, self.loan.series_id],
        )
        rollout = {
            "CURRENT_STATE_LENDING_ENABLED": True,
            "CURRENT_STATE_LENDING_WORKSPACE_SLUGS": [self.tenant.slug],
        }
        with override_settings(**rollout):
            self.assertContains(client.get(url), "Check this register")
            ready = client.get(url, {"check_tickets": "1"})
            self.assertContains(ready, "Stored tickets passed")
        self.assertEqual(
            inventory_series_chronology(self.tenant.pk, summary_only=True)[
                "reversed_date_boundaries"
            ],
            0,
        )
        # Simulate an already stored, out-of-order record before any migration.
        PawnLoan.objects.filter(pk=later_number.pk).update(
            loan_date=self.today - timedelta(days=1)
        )
        report = inventory_series_chronology(self.tenant.pk)
        self.assertEqual(report["counts"]["parsed_numbers"], 2)
        summary = inventory_series_chronology(self.tenant.pk, by_series=True)
        self.assertEqual(summary["counts"], report["counts"])
        self.assertEqual(
            summary["series_counts"][self.loan.series_id], report["counts"]
        )
        self.assertFalse(
            summary["sequence_status"][self.loan.series_id]["chronological"]
        )
        status = summary["sequence_status"][self.loan.series_id]
        self.assertEqual(status["licence_id"], self.loan.license_id)
        self.assertEqual(status["additional_historical_claims"], 0)
        self.assertEqual(status["reviewed_reserved_count"], 0)
        self.assertEqual(status["skipped_count"], 0)
        self.assertNotIn("issues", summary)
        self.assertEqual(
            report["issues"],
            [
                {
                    "kind": "reversed_date_boundaries",
                    "series_id": self.loan.series_id,
                    "loan_id": later_number.pk,
                    "lower_loan_id": self.loan.pk,
                }
            ],
        )
        with self.assertRaisesMessage(ValueError, "selected Workspace context"):
            inventory_series_chronology(self.tenant.pk + 1)
        from django.db import transaction

        with transaction.atomic():
            PawnLoan.objects.filter(pk=later_number.pk).update(sequence_number=999)
            summary = inventory_series_chronology(self.tenant.pk, by_series=True)
            transaction.set_rollback(True)
        self.assertEqual(
            summary["series_counts"][self.loan.series_id][
                "mismatched_numeric_identity"
            ],
            1,
        )
        with override_settings(**rollout):
            blocked = client.get(url, {"check_tickets": "1"})
            from urllib.parse import urlencode

            origin = url + "?check_tickets=1#ticket-review"
            for loan in (self.loan, later_number):
                detail_url = reverse(
                    "workspace_loans:pawn_loan_detail", args=[self.tenant.slug, loan.pk]
                )
                detail_url += "?" + urlencode({"return_to": origin})
                self.assertContains(blocked, detail_url)
                detail = client.get(detail_url, follow=True)
                self.assertContains(detail, "Back to register review")
                self.assertContains(detail, origin)
        self.assertContains(blocked, "The higher number has an earlier issue date")
        for loan in (self.loan, later_number):
            self.assertContains(blocked, loan.loan_number)
        later_number.refresh_from_db()
        self.assertEqual(later_number.loan_date, self.today - timedelta(days=1))
        self.assertIsNone(later_number.sequence_number)

        sequence = self.loan.series.number_sequences.get(document_kind="PAWN_LOAN")
        extra_loans = PawnLoan.objects.bulk_create(
            [
                PawnLoan(
                    workspace=self.tenant,
                    series=self.loan.series,
                    license=self.loan.license,
                    borrower=self.loan.borrower,
                    product_version=self.loan.product_version,
                    principal_amount=self.loan.principal_amount,
                    monthly_interest_rate=self.loan.monthly_interest_rate,
                    loan_number=f"{sequence.prefix}{number:0{sequence.width}d}",
                    loan_date=self.today - timedelta(days=number - 1),
                )
                for number in range(3, 45)
            ]
        )
        last_loan_url = reverse(
            "workspace_loans:pawn_loan_detail",
            args=[self.tenant.slug, extra_loans[-1].pk],
        )
        with override_settings(**rollout):
            first = client.get(url, {"check_tickets": "1"})
            self.assertContains(first, "Showing 1–40 of 43 issues")
            self.assertNotContains(first, last_loan_url)
            self.assertContains(
                first, "?check_tickets=1&amp;ticket_issue_page=2#ticket-review"
            )
            last = client.get(url, {"check_tickets": "1", "ticket_issue_page": "2"})
            self.assertContains(last, "Showing 41–43 of 43 issues")
            self.assertContains(last, last_loan_url)
            self.assertContains(last, "Previous issues")
            self.assertNotContains(last, "Next issues")

    def test_numeric_ticket_date_correction_preserves_sequence_chronology(self):
        from django.core.exceptions import ValidationError

        from apps.tenant_apps.loans.domain.series_numbering import TicketNumberError
        from apps.tenant_apps.loans.selectors.series_chronology import (
            read_ticket_register,
        )

        loan = originate_current_state_loan(self.command(), actor=self.actor)
        scope = dict(workspace_id=self.tenant.pk, series_id=loan.series_id)
        with self.assertRaisesMessage(TicketNumberError, "Reconcile"):
            read_ticket_register(**scope)
        earlier = self.today - timedelta(days=2)
        PawnLoan.objects.filter(pk=self.loan.pk).update(
            sequence_number=1, loan_date=earlier
        )
        PawnLoan.objects.filter(pk=loan.pk).update(sequence_number=2)
        self.assertEqual(read_ticket_register(**scope).next_number(), 3)
        from apps.tenant_apps.loans.domain import LoanDocumentKind

        sequences = LoanNumberSequence.objects.select_related("series").filter(
            series_id=loan.series_id
        )
        pawn_sequence = sequences.get(document_kind=LoanDocumentKind.PAWN_LOAN)
        with self.assertNumQueries(1):
            self.assertEqual(
                read_ticket_register(**scope, sequence=pawn_sequence).next_number(), 3
            )
        release_sequence = sequences.get(
            document_kind=LoanDocumentKind.PAWN_LOAN_RELEASE
        )
        with (
            self.assertNumQueries(0),
            self.assertRaisesMessage(
                TicketNumberError, "Choose the pawn ticket sequence for this register"
            ),
        ):
            read_ticket_register(**scope, sequence=release_sequence)
        with self.assertRaisesMessage(ValueError, "selected Workspace"):
            read_ticket_register(**(scope | {"workspace_id": self.tenant.pk + 1}))

        balance = loan.current_balance
        values = dict(
            actor=self.actor,
            reason="Correct issue date from paper ticket",
            expected_revision=balance.revision,
            loan_date=earlier - timedelta(days=1),
            principal_amount=loan.principal_amount,
            monthly_interest_rate=loan.monthly_interest_rate,
            tenure_months=loan.tenure_months,
            principal_outstanding=balance.principal_outstanding,
            interest_outstanding=balance.interest_outstanding,
            fees_outstanding=balance.fees_outstanding,
            position_date=balance.position_date,
        )
        with self.assertRaisesMessage(CurrentStateCorrectionError, "cannot precede"):
            correct_current_state_position(loan.pk, **values)
        with self.assertRaisesMessage(ValidationError, "cannot be changed"):
            correct_current_state_position(loan.pk, loan_number="OTHER", **values)
        loan.refresh_from_db()
        self.assertEqual(loan.loan_date, self.today)
        self.assertEqual(loan.current_balance.revision, balance.revision)

        # Stopping issue must not stop an authorized correction for an issued loan.
        LoanSeries.objects.filter(pk=loan.series_id).update(is_active=False)
        correct_current_state_position(loan.pk, **(values | {"loan_date": earlier}))
        loan.refresh_from_db()
        self.assertEqual(loan.loan_date, earlier)
        self.assertEqual(loan.sequence_number, 2)
        self.assertEqual(loan.current_balance.revision, balance.revision + 1)

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True, CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"]
    )
    def test_date_correction_preserves_payout_and_issued_ticket_revisions(self):
        import fitz
        from apps.tenant_apps.loans.models import LoanDocumentIssue
        from apps.tenant_apps.loans.selectors.owner_reports import get_owner_report

        self.start_active_trial()
        client = self.make_workspace_client()
        client.force_login(self.actor)
        loan = originate_current_state_loan(self.command(), actor=self.actor)
        balance = loan.current_balance
        earlier = self.today - timedelta(days=2)
        ticket = reverse(
            "workspace_loans:pawn_loan_ticket_pdf", args=[self.tenant.slug, loan.pk]
        )
        preview_url = reverse(
            "workspace_loans:pawn_loan_ticket_preview", args=[self.tenant.slug, loan.pk]
        )
        issues = LoanDocumentIssue.objects.filter(
            workspace=self.tenant, document_type="loan_ticket", source_id=str(loan.pk)
        )
        preview = client.get(preview_url)
        self.assertEqual(preview.status_code, 200)
        self.assertEqual(preview["X-Rokkad-Preview"], "true")
        self.assertIn("no-store", preview["Cache-Control"])
        self.assertFalse(issues.exists())
        with fitz.open(stream=preview.content, filetype="pdf") as document:
            for page in document:
                self.assertIn("PREVIEW / NOT AN OFFICIAL ISSUE", page.get_text())
        original = client.get(ticket)
        self.assertEqual(original.status_code, 200)
        original_id = original["X-Rokkad-Document-Issue"]
        with patch.object(
            PawnLoanDocumentProjectionBuilder,
            "loan_ticket",
            side_effect=AssertionError("An issued ticket should skip projection"),
        ):
            self.assertEqual(client.get(ticket).content, original.content)
            self.assertEqual(client.get(preview_url).content, original.content)
        self.assertEqual(issues.count(), 1)
        changes = dict(
            actor=self.actor,
            reason="Date verified against the customer ticket",
            expected_revision=balance.revision,
            loan_date=earlier,
            principal_amount=loan.principal_amount,
            monthly_interest_rate=loan.monthly_interest_rate,
            tenure_months=loan.tenure_months,
            principal_outstanding=balance.principal_outstanding,
            interest_outstanding=balance.interest_outstanding,
            fees_outstanding=balance.fees_outstanding,
            position_date=balance.position_date,
        )
        from .test_statutory_notices import on_day

        tomorrow = self.today + timedelta(days=1)
        with (
            on_day(tomorrow),
            self.assertRaisesMessage(
                CurrentStateCorrectionError, "cannot follow its recorded payout"
            ),
        ):
            correct_current_state_position(
                loan.pk,
                **(changes | {"loan_date": tomorrow, "position_date": tomorrow}),
            )
        correct_current_state_position(loan.pk, **changes)
        loan.refresh_from_db()
        self.assertEqual(loan.loan_date, earlier)
        revised = client.get(ticket)
        self.assertEqual(revised.status_code, 200)
        revised_id = revised["X-Rokkad-Document-Issue"]
        self.assertNotEqual(original_id, revised_id)
        self.assertNotEqual(original.content, revised.content)
        self.assertEqual(client.get(preview_url).content, revised.content)
        with fitz.open(stream=revised.content, filetype="pdf") as corrected_pdf:
            self.assertIn(earlier.strftime("%d/%m/%Y"), corrected_pdf[0].get_text())
        self.assertEqual(
            client.get(ticket, {"issued": original_id}).content, original.content
        )
        revised_issue = LoanDocumentIssue.objects.get(pk=revised_id)
        self.assertIn(":correction:", revised_issue.source_fingerprint)
        detail = reverse(
            "workspace_loans:current_state_detail", args=[self.tenant.slug, loan.pk]
        )
        self.assertContains(
            client.get(detail, {"tab": "documents"}), f"?issued={original_id}"
        )
        other = originate_current_state_loan(self.command(), actor=self.actor)
        other_ticket = reverse(
            "workspace_loans:pawn_loan_ticket_pdf", args=[self.tenant.slug, other.pk]
        )
        self.assertEqual(
            client.get(other_ticket, {"issued": original_id}).status_code, 404
        )

        paid = self.today - timedelta(days=1)
        record_current_state_payment(
            loan.pk,
            actor=self.actor,
            payment_date=paid,
            principal_paid=100,
            expected_revision=loan.current_balance.revision,
        )
        loan.current_balance.refresh_from_db()
        self.assertEqual(client.get(ticket)["X-Rokkad-Document-Issue"], revised_id)
        correct_current_state_position(
            loan.pk,
            **(
                changes
                | {
                    "expected_revision": loan.current_balance.revision,
                    "principal_outstanding": loan.current_balance.principal_outstanding,
                    "interest_outstanding": loan.current_balance.interest_outstanding
                    + 1,
                }
            ),
        )
        loan.current_balance.refresh_from_db()
        self.assertEqual(client.get(ticket)["X-Rokkad-Document-Issue"], revised_id)
        with self.assertRaisesMessage(
            CurrentStateCorrectionError, "cannot follow an existing payment"
        ):
            correct_current_state_position(
                loan.pk,
                **(
                    changes
                    | {
                        "loan_date": self.today,
                        "principal_outstanding": loan.current_balance.principal_outstanding,
                        "interest_outstanding": loan.current_balance.interest_outstanding,
                        "expected_revision": loan.current_balance.revision,
                    }
                ),
            )
        loan.refresh_from_db()
        self.assertEqual(loan.loan_date, earlier)
        payout = loan.change_log.get(event_kind="CURRENT_STATE_ORIGINATED").metadata[
            "payout"
        ]
        self.assertEqual(payout["date"], self.today.isoformat())
        report = get_owner_report(
            section="cash_daybook",
            as_of_date=self.today,
            start_date=self.today,
            query=loan.loan_number,
        )
        self.assertEqual(report["totals"][5], Decimal(payout["net_cash"]))

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"],
    )
    def test_bulk_release_records_prior_settlement_date_and_date_only_handover(self):
        self.start_active_trial()
        loans = [
            originate_current_state_loan(self.command(), actor=self.actor)
            for _ in range(2)
        ]
        client = self.make_workspace_client()
        client.force_login(self.actor)
        url = reverse("workspace_loans:loan_closing_create", args=[self.tenant.slug])
        start = client.get(url)
        self.assertContains(start, "Actual settlement date")
        self.assertNotContains(start, "Record a settlement already completed")
        ids = [loan.pk for loan in loans]
        with patch(
            "django.utils.timezone.localdate",
            return_value=self.today + timedelta(days=1),
        ):
            blocked = client.get(
                url,
                {
                    "loans": ids,
                    "settlement_date": (self.today - timedelta(days=1)).isoformat(),
                },
            )
            self.assertContains(
                blocked, "cannot precede the loan or its recorded balance date"
            )
            self.assertNotContains(blocked, "Complete selected releases")
            later_paid_loan = originate_current_state_loan(
                self.command(), actor=self.actor
            )
            later_balance = PawnLoanCurrentBalance.objects.get(loan=later_paid_loan)
            record_current_state_payment(
                later_paid_loan.pk,
                actor=self.actor,
                payment_date=self.today + timedelta(days=1),
                principal_paid=Decimal("100"),
                expected_revision=later_balance.revision,
            )
            blocked_after_payment = client.get(
                url,
                {
                    "loans": [ids[0], later_paid_loan.pk],
                    "settlement_date": self.today.isoformat(),
                },
            )
            self.assertContains(
                blocked_after_payment,
                "cannot precede the loan or its recorded balance date",
            )
            self.assertNotContains(blocked_after_payment, "Complete selected releases")
            reviewed = client.get(
                url, {"loans": ids, "settlement_date": self.today.isoformat()}
            )
            self.assertContains(reviewed, "Total received")
            self.assertContains(reviewed, "all selected collateral was handed over")
            self.assertContains(
                reviewed, "Add a payer name or payment reference (optional)"
            )
            self.assertFalse(
                reviewed.context["confirmation_form"]["paid_by"].field.required
            )
            self.assertNotContains(reviewed, "-handover_confirmed")
            self.assertNotContains(reviewed, "What are you doing?")
            single_review = client.get(
                url, {"loans": [ids[0]], "settlement_date": self.today.isoformat()}
            )
            self.assertTrue(
                single_review.context["confirmation_form"]["paid_by"].field.required
            )
            confirm = {
                "purpose": "CURRENT",
                "action": "complete",
                "loans": ids,
                "payment_and_handover_confirmed": "on",
                "quote_token": reviewed.context["preview"]["quote_token"],
                "request_key": reviewed.context["confirmation_form"].initial[
                    "request_key"
                ],
            }
            for pk in ids:
                confirm.update(
                    {
                        f"collector_{pk}-loan_id": pk,
                        f"collector_{pk}-collector_type": "borrower",
                    }
                )
            unconfirmed = confirm.copy()
            del unconfirmed["payment_and_handover_confirmed"]
            self.assertContains(
                client.post(url, unconfirmed), "This field is required."
            )
            self.assertFalse(PawnLoanRelease.objects.filter(loan_id__in=ids).exists())
            response = client.post(url, confirm)
            self.assertEqual(response.status_code, 302)
            retry = client.post(url, confirm)
            self.assertEqual(retry.url, response.url)
            self.assertContains(client.get(response.url), "Not recorded")
        for loan in loans:
            release = PawnLoanRelease.objects.get(loan=loan)
            self.assertEqual(release.effective_date, self.today)
            self.assertEqual(release.batch_line.batch.effective_date, self.today)
            self.assertEqual(release.batch_line.batch.paid_by, "")
            self.assertIn(
                ("Paid by", "Not recorded"),
                PawnLoanDocumentProjectionBuilder.release_memo(release).details,
            )
            self.assertIsNone(release.items.get().returned_at)
            self.assertEqual(release.custody_events.get().effective_date, self.today)
            self.assertEqual(
                PawnLoanPayment.objects.get(loan=loan).payment_date, self.today
            )
            self.assertEqual(PawnLoanCurrentBalance.objects.get(loan=loan).total_due, 0)

    def test_origination_creates_current_rows_without_lifecycle_evidence(self):
        import fitz
        from django.db import DatabaseError, connection, transaction
        from django.test.utils import CaptureQueriesContext

        from apps.tenant_apps.loans.documents.pledge_book import render_pledge_book
        from apps.tenant_apps.loans.models import PawnLendingSettings, PawnLoanFeePolicy
        from apps.tenant_apps.loans.selectors.owner_reports import get_owner_report
        from apps.tenant_apps.loans.selectors.pledge_book import pledge_book_report

        PawnLendingSettings.objects.create(
            workspace=self.tenant,
            license=self.loan.license,
            series=self.loan.series,
            overrides={"advance_interest_periods": 1},
        )
        PawnLoanFeePolicy.objects.create(
            workspace=self.tenant,
            license=self.loan.license,
            code="DOC",
            name="Document fee",
            calculation_type="FIXED",
            value=Decimal("15"),
            effective_from=self.today,
        )
        with CaptureQueriesContext(connection) as queries:
            loan = originate_current_state_loan(
                self.command(), actor=self.actor, initial_interest=20, initial_fees=5
            )
        audit_table = connection.ops.quote_name(LoanChangeLog._meta.db_table)
        audit_writes = [
            query["sql"]
            for query in queries
            if query["sql"].startswith(
                (f"INSERT INTO {audit_table}", f"DELETE FROM {audit_table}")
            )
        ]
        self.assertEqual(len(audit_writes), 1)
        self.assertIn("CURRENT_STATE_ORIGINATED", audit_writes[0])
        self.assertEqual(loan.state, "ACTIVE")
        self.assertTrue(loan.loan_number)
        balance = PawnLoanCurrentBalance.objects.get(loan=loan)
        self.assertEqual(balance.source, "CURRENT_STATE")
        self.assertEqual(balance.principal_outstanding, 500)
        self.assertEqual(balance.interest_outstanding, 20)
        self.assertEqual(balance.fees_outstanding, 5)
        self.assertEqual(
            balance.source_fingerprint, balance.accepted_fingerprint(loan.state)
        )
        loan.refresh_from_db()
        self.assertEqual(loan.advance_interest_deducted, 10)
        self.assertEqual(loan.fees_deducted_at_payout, 15)
        self.assertFalse(PawnLoanEvent.objects.filter(loan=loan).exists())
        self.assertFalse(PawnLoanApprovalSnapshot.objects.filter(loan=loan).exists())
        self.assertFalse(PawnLoanDisbursalSnapshot.objects.filter(loan=loan).exists())
        self.assertFalse(RepaymentScheduleVersion.objects.filter(loan=loan).exists())
        audit = LoanChangeLog.objects.get(loan=loan)
        self.assertEqual(audit.event_kind, "CURRENT_STATE_ORIGINATED")
        self.assertEqual(audit.metadata["profile"], "current-state-origination/1")
        cash = get_owner_report(
            section="cash_daybook", as_of_date=self.today, query=loan.loan_number
        )
        self.assertEqual(cash["totals"][4:11], (0, 475, 0, 0, 0, 10, 15))
        self.assertIn(
            (
                "Known original principal backed by a confirmed payout (INR)",
                Decimal("500"),
                0,
            ),
            cash["details"],
        )
        month = get_owner_report(
            section="monthly_business", as_of_date=self.today, query=loan.loan_number
        )
        figures = {row["cells"][0]: row["cells"][1] for row in month["rows"]}
        self.assertEqual(figures["Actual cash paid"], 475)
        self.assertEqual(figures["Interest withheld at payout"], 10)
        self.assertEqual(figures["Fees withheld at payout"], 15)
        register = pledge_book_report(
            workspace=self.tenant,
            actor=self.actor,
            license_id=loan.license_id,
            start=self.today,
            end=self.today,
            cutoff=self.today,
        )
        entry = next(entry for entry in register.entries if entry["loan_id"] == loan.pk)
        self.assertEqual(entry["principal"], "Rs 500")
        self.assertIn(
            "Original net cash paid Rs 475. The payout withheld Rs 10 in advance interest and Rs 15 in fees.",
            entry["warnings"],
        )
        self.assertFalse(entry["payments"])
        with fitz.open(stream=render_pledge_book(register), filetype="pdf") as pdf:
            self.assertIn(
                "Original net cash paid Rs 475",
                "\n".join(page.get_text() for page in pdf),
            )
        with transaction.atomic(), connection.cursor() as cursor:
            cursor.execute(
                "CREATE ROLE payout_guard_test NOLOGIN NOSUPERUSER NOBYPASSRLS"
            )
            cursor.execute("GRANT USAGE ON SCHEMA public TO payout_guard_test")
            cursor.execute(
                "GRANT SELECT, UPDATE, DELETE ON loans_loanchangelog TO payout_guard_test"
            )
            cursor.execute("SET LOCAL ROLE payout_guard_test")
            with (
                self.assertRaisesMessage(
                    DatabaseError, "payout evidence is append only"
                ),
                transaction.atomic(),
            ):
                LoanChangeLog.objects.filter(pk=audit.pk).update(metadata={})
            with (
                self.assertRaisesMessage(
                    DatabaseError, "payout evidence is append only"
                ),
                transaction.atomic(),
            ):
                LoanChangeLog.objects.filter(pk=audit.pk).delete()
            cursor.execute("RESET ROLE")
            transaction.set_rollback(True)

        position = get_current_loan_position(loan.pk, as_of_date=self.today)
        self.assertEqual(position.recorded_total_due, 525)
        snapshot = refresh_loan_risk_snapshot(loan.pk, as_of_date=self.today)
        self.assertEqual(snapshot.status, "CURRENT")
        self.assertEqual(snapshot.exposure, 525)
        self.assertGreater(snapshot.collateral_value, 0)
        self.assertEqual(
            snapshot.source_provenance["valuation"]["method"], "CALCULATED_METAL_VALUE"
        )
        payment = record_current_state_payment(
            loan.pk,
            actor=self.actor,
            payment_date=self.today,
            principal_paid=100,
            expected_revision=balance.revision,
        )
        self.assertEqual(payment.principal_paid, 100)
        balance.refresh_from_db()
        self.assertEqual(balance.principal_outstanding, 400)

    def test_accepted_balance_requires_explicit_interest_and_fees(self):
        values = dict(
            accepted_principal=400,
            accepted_balance_date=self.today,
            initial_interest=0,
            initial_fees=0,
        )
        before = PawnLoanCurrentBalance.objects.count()
        for missing in values:
            with (
                self.subTest(missing=missing),
                self.assertRaisesMessage(
                    CurrentStateOriginationError, "Enter the accepted principal"
                ),
            ):
                originate_current_state_loan(
                    self.command(), actor=self.actor, **{**values, missing: None}
                )
        self.assertEqual(PawnLoanCurrentBalance.objects.count(), before)
        loan = originate_current_state_loan(self.command(), actor=self.actor, **values)
        self.assertEqual(loan.current_balance.total_due, 400)

    def test_accepted_balance_does_not_replay_earlier_payments(self):
        sequence = LoanNumberSequence.objects.get(
            series=self.loan.series, document_kind="PAWN_LOAN"
        )
        sequence.width = 2
        sequence.starting_number = sequence.next_number = 120
        sequence.live_start_date = self.today
        sequence.save()
        next_number = sequence.next_number
        loan = originate_current_state_loan(
            self.command(),
            actor=self.actor,
            accepted_principal=400,
            accepted_balance_date=self.today,
            initial_interest=12,
            initial_fees=3,
        )
        self.assertEqual(
            loan.loan_number, f"{sequence.prefix}{next_number:0{sequence.width}d}"
        )
        automatic = originate_current_state_loan(self.command(), actor=self.actor)
        self.assertEqual(
            automatic.loan_number,
            f"{sequence.prefix}{next_number + 1:0{sequence.width}d}",
        )
        sequence.refresh_from_db()
        self.assertEqual(sequence.next_number, next_number + 2)
        self.assertEqual(loan.principal_amount, 500)
        self.assertEqual(loan.current_balance.total_due, 415)
        self.assertFalse(PawnLoanPayment.objects.filter(loan=loan).exists())
        self.assertFalse(PawnLoanEvent.objects.filter(loan=loan).exists())
        record_current_state_payment(
            loan.pk,
            actor=self.actor,
            payment_date=self.today,
            principal_paid=100,
            expected_revision=1,
        )
        loan.current_balance.refresh_from_db()
        self.assertEqual(loan.current_balance.total_due, 315)

    def test_invalid_opening_amount_fails_before_creating_a_loan(self):
        before = self.tenant.pawn_loans.count()
        with self.assertRaisesMessage(CurrentStateOriginationError, "nonnegative"):
            originate_current_state_loan(
                self.command(), actor=self.actor, initial_fees=-1
            )
        self.assertEqual(self.tenant.pawn_loans.count(), before)

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True, CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"]
    )
    def test_mistaken_issuance_cancels_unfunded_loan_and_retains_original_ticket(self):
        from io import BytesIO
        from openpyxl import load_workbook
        from django.db import DatabaseError, transaction
        from apps.tenant_apps.data_portability.simple_business_data import (
            export_simple_business_data,
        )
        from apps.tenant_apps.loans.models import LoanDocumentIssue
        from apps.tenant_apps.loans.selectors.owner_reports import get_owner_report
        from apps.tenant_apps.loans.services.current_state_cancellation import (
            issuance_cancellations,
        )

        self.start_active_trial()
        client = self.make_workspace_client()
        client.force_login(self.actor)
        loan = originate_current_state_loan(self.command(), actor=self.actor)
        original_number = loan.loan_number
        origin = loan.change_log.get(event_kind="CURRENT_STATE_ORIGINATED")
        original_evidence = origin.metadata
        args = [self.tenant.slug, loan.pk]
        detail_url = reverse("workspace_loans:current_state_detail", args=args)
        ticket_url = reverse("workspace_loans:pawn_loan_ticket_pdf", args=args)
        url = reverse("workspace_loans:current_state_cancel_issuance", args=args)
        original = client.get(ticket_url)
        self.assertEqual(original.status_code, 200)
        self.assertContains(client.get(detail_url), "Cancel mistaken issuance")
        review = client.get(url)
        self.assertContains(review, "After cancellation")
        data = dict(
            review.context["form"].initial,
            no_cash_paid="on",
            no_pledge_received="on",
            reason="Duplicate key entry checked against the cash drawer and pledge",
        )
        self.assertContains(
            client.post(url, data | {"no_cash_paid": ""}), "This field is required"
        )
        self.assertContains(
            client.post(url, data | {"expected_custody_revision": "stale"}),
            "Verify and reconcile",
        )
        self.assertRedirects(client.post(url, data), detail_url)
        self.assertRedirects(client.post(url, data), detail_url)
        loan.refresh_from_db()
        origin.refresh_from_db()
        self.assertEqual(origin.metadata, original_evidence)
        self.assertEqual(
            (loan.state, loan.loan_number, loan.current_balance.total_due),
            ("CANCELLED", original_number, 0),
        )
        self.assertEqual(loan.collateral_items.get().custody_state, "WITH_CUSTOMER")
        self.assertFalse(loan.releases.exists())
        self.assertEqual(issuance_cancellations().filter(loan=loan).count(), 1)
        retained = client.get(ticket_url)
        self.assertEqual(retained.content, original.content)
        self.assertEqual(
            retained["X-Rokkad-Document-Issue"], original["X-Rokkad-Document-Issue"]
        )
        self.assertEqual(
            LoanDocumentIssue.objects.filter(
                source_type="PawnLoan", source_id=str(loan.pk)
            ).count(),
            1,
        )
        report = get_owner_report(
            section="cash_daybook",
            as_of_date=self.today,
            start_date=self.today,
            query=original_number,
        )
        self.assertIn("Cancelled issuance", str(report["rows"]))
        self.assertEqual(report["totals"][5], 0)
        with (
            self.assertRaisesMessage(
                DatabaseError, "cancellation evidence is immutable"
            ),
            transaction.atomic(),
        ):
            issuance_cancellations().filter(loan=loan).update(reason="Rewrite")
        workbook = load_workbook(
            BytesIO(export_simple_business_data(workspace_id=self.tenant.pk)),
            read_only=True,
        )
        self.addCleanup(workbook.close)
        sheet = workbook["Loans"]
        columns = next(sheet.values)
        rows = sheet.iter_rows(min_row=2, max_col=len(columns), values_only=True)
        saved = next(
            dict(zip(columns, row, strict=True))
            for row in rows
            if original_number in row
        )
        self.assertEqual(saved["status"], "CANCELLED")
        self.assertEqual(saved["principal_outstanding"], 0)
        pledge_url = reverse(
            "workspace_loans:pledge_book_preview", args=[self.tenant.slug]
        )
        printed_register = client.get(
            pledge_url,
            {
                "license": loan.license_id,
                "series": loan.series_id,
                "start": self.today,
                "end": self.today,
                "cutoff": self.today,
            },
        )
        self.assertContains(printed_register, "Cancelled issuance. No payout or pledge")

        unprinted = originate_current_state_loan(self.command(), actor=self.actor)
        unprinted_args = [self.tenant.slug, unprinted.pk]
        unprinted_url = reverse(
            "workspace_loans:current_state_cancel_issuance", args=unprinted_args
        )
        unprinted_review = client.get(unprinted_url)
        self.assertEqual(
            client.post(
                unprinted_url, data | unprinted_review.context["form"].initial
            ).status_code,
            302,
        )
        self.assertContains(
            client.get(
                reverse("workspace_loans:pawn_loan_ticket_pdf", args=unprinted_args)
            ),
            "No issued ticket is available",
            status_code=409,
        )

        genuine = originate_current_state_loan(self.command(), actor=self.actor)
        self.assertNotEqual(genuine.loan_number, original_number)
        genuine_url = reverse(
            "workspace_loans:current_state_cancel_issuance",
            args=[self.tenant.slug, genuine.pk],
        )
        genuine_review = client.get(genuine_url)
        record_current_state_payment(
            genuine.pk,
            actor=self.actor,
            payment_date=self.today,
            principal_paid=100,
            expected_revision=genuine.current_balance.revision,
        )
        genuine.current_balance.refresh_from_db()
        genuine_due = genuine.current_balance.total_due
        forged = data | genuine_review.context["form"].initial
        self.assertContains(
            client.post(genuine_url, forged), "Review later activity separately"
        )
        genuine.refresh_from_db()
        self.assertEqual(
            (genuine.state, genuine.current_balance.total_due), ("ACTIVE", genuine_due)
        )
        self.assertEqual(genuine.current_balance.principal_outstanding, 400)

    def test_zero_balance_closure_releases_collateral_and_builds_document(self):
        self.start_active_trial()
        loan = originate_current_state_loan(
            self.command(), actor=self.actor, initial_interest=20, initial_fees=5
        )
        balance = loan.current_balance
        record_current_state_payment(
            loan.pk,
            actor=self.actor,
            payment_date=self.today,
            principal_paid=500,
            interest_paid=20,
            fees_paid=5,
            expected_revision=balance.revision,
        )
        balance.refresh_from_db()
        result = close_current_state_loan(
            loan.pk,
            actor=self.actor,
            effective_date=self.today,
            request_key="close-1",
            expected_revision=balance.revision,
        )
        result.loan.refresh_from_db()
        balance.refresh_from_db()
        self.assertEqual(result.loan.state, "CLOSED")
        self.assert_live_exposure(result.loan, None)
        self.assertEqual(balance.total_due, 0)
        self.assertEqual(
            balance.source_fingerprint, balance.accepted_fingerprint(result.loan.state)
        )
        self.assertIsNone(result.release.loan_event)
        self.assertEqual(result.release.settlement_amount, 0)
        self.assertEqual(PawnLoanRelease.objects.filter(loan=loan).count(), 1)
        self.assertEqual(
            PawnLoanReleaseItem.objects.filter(release=result.release).count(), 1
        )
        self.assertEqual(
            PawnCollateralCustodyEvent.objects.get(release=result.release).to_state,
            "WITH_CUSTOMER",
        )
        self.assertEqual(loan.collateral_items.get().custody_state, "WITH_CUSTOMER")
        payload = PawnLoanDocumentProjectionBuilder.release_memo(result.release)
        self.assertEqual(payload.document_type, "release_memo")
        self.assertIn(("Record basis", "Current accepted rows"), payload.details)
        client = self.make_workspace_client()
        client.force_login(self.actor)
        memo_url = reverse(
            "workspace_loans:pawn_release_memo_pdf",
            args=[self.tenant.slug, result.release.pk],
        )
        # Issue the old projection first, then reprint with the new formatter.
        with patch("apps.tenant_apps.loans.documents.payloads.display_date", str):
            original = client.get(memo_url)
        self.assertEqual(original.status_code, 200)
        reprint = client.get(memo_url)
        self.assertEqual(reprint.status_code, 200)
        self.assertEqual(reprint.content, original.content)
        self.assertEqual(
            reprint["X-Rokkad-Document-Issue"], original["X-Rokkad-Document-Issue"]
        )
        with patch.object(
            PawnLoanDocumentProjectionBuilder,
            "release_memo",
            wraps=PawnLoanDocumentProjectionBuilder.release_memo,
        ) as project_release:
            recovery = client.get(memo_url, {"renderer": "fixed"})
        self.assertEqual(recovery.status_code, 200)
        self.assertEqual(recovery["Content-Type"], "application/pdf")
        self.assertEqual(recovery["X-Rokkad-Verification-ID"], payload.verification_id)
        self.assertNotIn("X-Rokkad-Document-Issue", recovery)
        project_release.assert_called_once()
        self.assertEqual(client.get(memo_url).content, original.content)
        repeated = close_current_state_loan(
            loan.pk,
            actor=self.actor,
            effective_date=self.today,
            request_key="close-1",
            expected_revision=balance.revision,
        )
        self.assertTrue(repeated.already_closed)
        self.assertEqual(repeated.release.pk, result.release.pk)

    def test_owner_cash_reports_reconcile_release_with_or_without_payment(self):
        from copy import copy
        from dataclasses import replace

        import fitz

        from apps.tenant_apps.loans.selectors.business_overview import (
            get_daily_counter_activity,
        )
        from apps.tenant_apps.loans.selectors.loan_cash import current_release_payment
        from apps.tenant_apps.loans.selectors.owner_reports import get_owner_report
        from .test_statutory_notices import on_day

        trial = self.start_active_trial()
        set_workspace_trial_end(
            self.tenant, ends_at=trial.trial_end_date + timedelta(days=31)
        )
        export_url = reverse(
            "workspace_loans:pawn_loan_report_export",
            args=[self.tenant.slug, "cash_daybook", "csv"],
        )
        next_month = (self.today.replace(day=28) + timedelta(days=4)).replace(day=1)
        for paid_before_release, payer in (
            (False, "Fictional payer"),
            (False, ""),
            (True, "Fictional payer"),
        ):
            with self.subTest(paid_before_release=paid_before_release, payer=payer):
                loan = originate_current_state_loan(self.command(), actor=self.actor)
                if paid_before_release:
                    record_current_state_payment(
                        loan.pk,
                        actor=self.actor,
                        payment_date=self.today,
                        principal_paid=500,
                        expected_revision=loan.current_balance.revision,
                        recognize_interest=False,
                    )
                    loan.current_balance.refresh_from_db()
                amount = Decimal("0") if paid_before_release else Decimal("500")
                with on_day(next_month):
                    client = self.make_workspace_client()
                    client.force_login(self.actor)
                    prior = get_daily_counter_activity(workspace=self.tenant)
                    release = close_current_state_loan(
                        loan.pk,
                        actor=self.actor,
                        effective_date=next_month,
                        request_key=f"cash-report-release-{loan.pk}",
                        expected_revision=loan.current_balance.revision,
                        settlement_amount=amount,
                        expected_custody_revision=release_custody_revision(
                            loan.collateral_items.all()
                        ),
                        confirmed_borrower_id=loan.borrower_id,
                        paid_by=payer,
                    ).release
                    detail = client.get(
                        reverse(
                            "workspace_loans:pawn_release_detail",
                            args=[self.tenant.slug, release.pk],
                        )
                    )
                    self.assertContains(detail, "Records for the redemption receipt")
                    self.assertNotContains(detail, "Release memo PDF")
                    form_h_url = reverse(
                        "workspace_loans:pawn_form_h_pdf",
                        args=[self.tenant.slug, release.pk],
                    )
                    self.assertContains(detail, form_h_url)
                    loan_url = reverse(
                        "workspace_loans:current_state_detail",
                        args=[self.tenant.slug, loan.pk],
                    )
                    completed = client.get(
                        loan_url, {"tab": "documents", "release": release.pk}
                    )
                    self.assertContains(completed, form_h_url, count=1)
                    self.assertNotContains(completed, "Open release memo")
                    self.assertContains(
                        client.get(loan_url, {"tab": "documents"}), form_h_url, count=1
                    )
                    form_h = client.get(form_h_url)
                    self.assertEqual(form_h.status_code, 200)
                    self.assertEqual(form_h["Cache-Control"], "private, no-store")
                    self.assertEqual(client.post(form_h_url).status_code, 405)
                    with patch(
                        "apps.subscriptions.access_policy.workspace_activity",
                        return_value=WorkspaceActivity(
                            "read_only", "Read-only test workspace"
                        ),
                    ):
                        self.assertEqual(client.get(form_h_url).status_code, 200)
                    with fitz.open(stream=form_h.content, filetype="pdf") as document:
                        self.assertEqual(len(document), 1)
                        printed = " ".join(document[0].get_text().split())
                    for value in (
                        "Form H",
                        release.release_number,
                        loan.loan_number,
                        loan.license.license_number,
                        "Signature of pawnbroker or agent",
                    ):
                        self.assertIn(value, printed)
                    if paid_before_release:
                        self.assertIn("No payment recorded at handover.", printed)
                        self.assertNotIn("Fictional payer", printed)
                        self.assertContains(
                            detail, "No new payment was recorded at handover"
                        )
                        self.assertNotContains(detail, "Open payment receipt PDF")
                    else:
                        self.assertIn("500 00", printed)
                        if payer:
                            self.assertIn(payer, printed)
                            self.assertNotIn("Payer unrecorded", printed)
                            self.assertContains(detail, f"Paid by {payer}")
                        else:
                            self.assertNotIn("Fictional payer", printed)
                            self.assertIn(
                                "Payer unrecorded. Verify before completing.", printed
                            )
                        payment = loan.current_state_payments.get()
                        receipt_url = reverse(
                            "workspace_loans:current_state_payment_receipt",
                            args=[self.tenant.slug, loan.pk, payment.pk],
                        )
                        self.assertContains(detail, receipt_url)
                        self.assertContains(
                            client.get(receipt_url),
                            b"%PDF",
                        )
                        disputed = copy(release)
                        disputed.loan_id = self.loan.pk
                        self.assertIsNone(current_release_payment(disputed))
                        disputed = copy(release)
                        disputed.effective_date = self.today
                        self.assertIsNone(current_release_payment(disputed))
                    memo_url = reverse(
                        "workspace_loans:pawn_release_memo_pdf",
                        args=[self.tenant.slug, release.pk],
                    )
                    payload = PawnLoanDocumentProjectionBuilder.release_memo(release)
                    legacy_payload = replace(
                        payload,
                        fields=tuple(
                            (
                                replace(field, value="Release memo / Form H equivalent")
                                if field.label == "Document"
                                else field
                            )
                            for field in payload.fields
                        ),
                    )
                    with patch.object(
                        PawnLoanDocumentProjectionBuilder,
                        "release_memo",
                        return_value=legacy_payload,
                    ):
                        first_memo = client.get(memo_url)
                    self.assertEqual(first_memo["Content-Type"], "application/pdf")
                    reprinted = client.get(memo_url)
                    self.assertEqual(
                        reprinted["X-Rokkad-Document-Issue"],
                        first_memo["X-Rokkad-Document-Issue"],
                    )
                    self.assertEqual(reprinted.content, first_memo.content)
                    options = dict(as_of_date=next_month, query=loan.loan_number)
                    report = get_owner_report(
                        section="cash_daybook", start_date=next_month, **options
                    )
                    cells = [row["cells"] for row in report["rows"]]
                    self.assertEqual(report["totals"][4:9], (amount, 0, amount, 0, 0))
                    counter = get_daily_counter_activity(workspace=self.tenant)
                    self.assertEqual(counter["total"] - prior["total"], amount)
                    self.assertEqual(
                        counter["receipts_count"] - prior["receipts_count"],
                        int(bool(amount)),
                    )
                    self.assertEqual(len(cells), 1 if paid_before_release else 2)
                    self.assertEqual(
                        cells[-1][3], f"Collateral release {release.release_number}"
                    )
                    self.assertEqual(cells[-1][4], 0)
                    export = client.get(
                        export_url,
                        {
                            "as_of": next_month,
                            "from_date": next_month,
                            "q": loan.loan_number,
                        },
                    )
                    self.assertContains(
                        export, f"Collateral release {release.release_number}"
                    )
                    self.assertIn(
                        (
                            "no payment at release"
                            if paid_before_release
                            else "payment receipt"
                        ),
                        cells[-1][-1],
                    )
                    monthly = get_owner_report(section="monthly_business", **options)
                    figures = {
                        row["cells"][0]: row["cells"][1] for row in monthly["rows"]
                    }
                    self.assertEqual(figures["Actual cash received"], amount)
                    self.assertEqual(figures["Full closures recorded"], 1)

    def test_closure_rejects_nonzero_balance_without_releasing_collateral(self):
        loan = originate_current_state_loan(self.command(), actor=self.actor)
        with self.assertRaisesMessage(CurrentStateClosureError, "Pay"):
            close_current_state_loan(
                loan.pk,
                actor=self.actor,
                effective_date=self.today,
                request_key="close-unpaid",
                expected_revision=loan.current_balance.revision,
            )
        loan.refresh_from_db()
        self.assertEqual(loan.state, "ACTIVE")
        self.assertEqual(loan.collateral_items.get().custody_state, "IN_VAULT")
        self.assertFalse(PawnLoanRelease.objects.filter(loan=loan).exists())

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True, CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"]
    )
    def test_mistaken_current_release_reopens_loan_and_retains_evidence(self):
        from apps.tenant_apps.data_portability.simple_business_data import (
            export_simple_business_data,
        )
        from apps.tenant_apps.data_portability.simple_business_import import (
            preview_simple_business_data,
        )
        from apps.tenant_apps.loans.models import LoanDocumentIssue
        from apps.tenant_apps.loans.selectors.owner_reports import get_owner_report
        from apps.tenant_apps.loans.selectors.recorded_custody import (
            current_custody_history,
        )

        def exported_loan_and_item(loan):
            content = export_simple_business_data(
                workspace_id=self.tenant.pk, as_of_date=self.today
            )
            workbook = preview_simple_business_data(content)
            row = next(
                row
                for row in workbook.rows["Loans"]
                if row["loan_number"] == loan.loan_number
            )
            item = next(
                item
                for item in workbook.rows["Collateral"]
                if item["loan_id"] == row["loan_id"]
            )
            return row, item

        self.start_active_trial()
        client = self.make_workspace_client()
        client.force_login(self.actor)
        original_create_release = PawnLoanRelease.objects.create
        for previous_payment, older_release in (
            (100, False),
            (500, False),
            (100, True),
        ):
            with self.subTest(
                previous_payment=previous_payment, older_release=older_release
            ):
                loan = originate_current_state_loan(self.command(), actor=self.actor)
                balance = loan.current_balance
                prior = record_current_state_payment(
                    loan.pk,
                    actor=self.actor,
                    payment_date=self.today,
                    principal_paid=previous_payment,
                    expected_revision=balance.revision,
                )
                balance.refresh_from_db()
                previous_position = balance.interest_position
                due = balance.total_due
                loan_url = reverse(
                    "workspace_loans:current_state_detail",
                    args=[self.tenant.slug, loan.pk],
                )
                handover = client.get(loan_url, {"tab": "payments", "action": "close"})
                handover_data = {
                    f"close-{field}": value
                    for field, value in handover.context["closure_form"].initial.items()
                } | {"action": "close", "close-borrower_handover_confirmed": "on"}

                def create_release(**fields):
                    if older_release:
                        fields["valuation_snapshot"].pop("position_before")
                    return original_create_release(**fields)

                with patch.object(
                    PawnLoanRelease.objects, "create", side_effect=create_release
                ):
                    release = close_current_state_loan(
                        loan.pk,
                        actor=self.actor,
                        effective_date=self.today,
                        request_key=f"current-state-close:{loan.pk}" if due else None,
                        expected_revision=balance.revision,
                        settlement_amount=due,
                        expected_custody_revision=release_custody_revision(
                            loan.collateral_items.all()
                        ),
                        confirmed_borrower_id=loan.borrower_id,
                    ).release
                self.assertRedirects(
                    client.post(loan_url, handover_data),
                    f"{loan_url}?tab=documents&release={release.pk}#release-complete",
                )
                args = [self.tenant.slug, release.pk]
                detail_url = reverse("workspace_loans:pawn_release_detail", args=args)
                url = reverse("workspace_loans:pawn_release_correct", args=args)
                memo_url = reverse("workspace_loans:pawn_release_memo_pdf", args=args)
                memo = client.get(memo_url)
                self.assertEqual(memo.status_code, 200)
                self.assertContains(
                    client.get(detail_url), "Correct a mistaken release"
                )
                review = client.get(url)
                self.assertContains(review, "After correction")
                data = dict(
                    review.context["form"].initial,
                    reason="Checked the false release",
                    no_payment_received="on",
                    collateral_never_left="on",
                )
                self.assertContains(
                    client.post(url, data | {"no_payment_received": ""}),
                    "This field is required",
                )
                self.assertContains(
                    client.post(
                        url, data | {"expected_revision": data["expected_revision"] - 1}
                    ),
                    "latest closed loan",
                )
                self.assertRedirects(client.post(url, data), detail_url)
                self.assertRedirects(client.post(url, data), detail_url)
                form_h_url = reverse("workspace_loans:pawn_form_h_pdf", args=args)
                self.assertNotContains(client.get(detail_url), form_h_url)
                self.assertEqual(client.get(form_h_url).status_code, 404)
                loan.refresh_from_db()
                balance.refresh_from_db()
                prior.refresh_from_db()
                item = loan.collateral_items.get()
                self.assertEqual(
                    (loan.state, balance.total_due, item.custody_state),
                    ("ACTIVE", due, "IN_VAULT"),
                )
                self.assertEqual(
                    balance.interest_position,
                    None if older_release else previous_position,
                )
                self.assertEqual(balance.interest_review_required, older_release)
                self.assertEqual(prior.status, "RECORDED")
                if due:
                    self.assertEqual(
                        loan.current_state_payments.exclude(pk=prior.pk).get().status,
                        "VOID",
                    )
                self.assertEqual(
                    list(row.to_state for row in current_custody_history(item)),
                    ["IN_VAULT"],
                )
                self.assertContains(client.get(detail_url), "Reversed")
                revised = client.get(memo_url)
                self.assertNotEqual(
                    revised["X-Rokkad-Document-Issue"], memo["X-Rokkad-Document-Issue"]
                )
                self.assertTrue(
                    LoanDocumentIssue.objects.filter(
                        pk=memo["X-Rokkad-Document-Issue"]
                    ).exists()
                )
                report = get_owner_report(
                    section="cash_daybook",
                    as_of_date=self.today,
                    start_date=self.today,
                    query=loan.loan_number,
                )
                self.assertIn("Release recorded by mistake", str(report["rows"]))
                self.assertEqual(
                    report["totals"][4], previous_payment, report["warnings"]
                )
                snapshot = refresh_loan_risk_snapshot(loan.pk, as_of_date=self.today)
                row, collateral = exported_loan_and_item(loan)
                self.assertEqual(row["status"], "ACTIVE")
                self.assertEqual(
                    row["principal_outstanding"], balance.principal_outstanding
                )
                self.assertEqual(snapshot.exposure, due)
                self.assertFalse(row["release_number"])
                self.assertIsNone(row["release_date"])
                self.assertEqual(collateral["custody_state"], "IN_VAULT")
                self.assertFalse(collateral["release_item_number"])
                self.assertFalse(collateral["returned_at"])
                if not older_release:
                    self.assertContains(
                        client.post(loan_url, handover_data),
                        (
                            "The loan balance changed"
                            if due
                            else "That release was corrected"
                        ),
                    )
                    handover = client.get(
                        loan_url, {"tab": "payments", "action": "close"}
                    )
                    new_data = handover_data | {
                        f"close-{field}": value
                        for field, value in handover.context[
                            "closure_form"
                        ].initial.items()
                    }
                    completed = client.post(loan_url, new_data)
                    new_release = loan.releases.exclude(pk=release.pk).get()
                    completed_url = f"{loan_url}?tab=documents&release={new_release.pk}#release-complete"
                    self.assertRedirects(completed, completed_url)
                    self.assertRedirects(client.post(loan_url, new_data), completed_url)
                    self.assertNotEqual(
                        new_release.release_number, release.release_number
                    )
                    self.assertEqual(loan.releases.count(), 2)
                    row, collateral = exported_loan_and_item(loan)
                    self.assertEqual(row["status"], "CLOSED")
                    self.assertEqual(row["release_number"], new_release.release_number)
                    self.assertEqual(
                        collateral["release_item_number"], new_release.release_number
                    )
                    self.assertContains(client.get(detail_url), "Reversed")
                    completed_page = client.get(completed_url)
                    if due:
                        self.assertContains(completed_page, "Open payment receipt")
                    else:
                        self.assertContains(
                            completed_page, "No payment was recorded at handover."
                        )
                    self.assertNotContains(
                        client.get(
                            loan_url, {"tab": "documents", "release": release.pk}
                        ),
                        "Open release memo",
                    )

    def test_owner_can_correct_current_position_and_collateral_with_one_revision(self):
        from apps.tenant_apps.loans.selectors.owner_reports import get_owner_report

        loan = originate_current_state_loan(self.command(), actor=self.actor)
        balance = loan.current_balance
        corrected = correct_current_state_position(
            loan.pk,
            actor=self.actor,
            reason="Corrected the counter entry",
            expected_revision=balance.revision,
            loan_date=self.today - timedelta(days=1),
            principal_amount=600,
            monthly_interest_rate="1.5",
            tenure_months=8,
            principal_outstanding=450,
            interest_outstanding=30,
            fees_outstanding=10,
            position_date=self.today,
        )
        self.assertEqual(corrected.revision, 2)
        position = get_current_loan_position(loan.pk, as_of_date=self.today)
        self.assertEqual(position.recorded_total_due, 490)
        self.assertEqual(self.assert_live_exposure(loan, 490), Decimal("3000"))
        loan.refresh_from_db()
        self.assertEqual(loan.principal_amount, 600)
        self.assertEqual(loan.monthly_interest_rate, Decimal("1.500000"))
        self.assertEqual(loan.tenure_months, 8)
        original_net = (
            500 - loan.advance_interest_deducted - loan.fees_deducted_at_payout
        )
        report = get_owner_report(
            section="cash_daybook",
            as_of_date=self.today,
            start_date=self.today,
            query=loan.loan_number,
        )
        self.assertEqual(report["rows"][0]["cells"][1], self.today)
        self.assertEqual(report["totals"][5], original_net)

        item = loan.collateral_items.get()
        original_terms = (
            item.allocated_principal,
            item.monthly_interest_rate,
            item.interest_rate_policy_id,
            item.interest_rate_override,
        )
        self.assertNotEqual(item.monthly_interest_rate, loan.monthly_interest_rate)
        corrected_item = correct_current_state_collateral(
            item.pk,
            actor=self.actor,
            reason="Corrected measured weight",
            expected_revision=corrected.revision,
            description="Gold chain corrected",
            quantity=2,
            metal="GOLD",
            gross_weight="2.0000",
            net_weight="1.8000",
            purity_percentage="91.6000",
            appraised_value="1200.00",
        )
        self.assertEqual(self.assert_live_exposure(loan, 490), Decimal("4946.40"))
        self.assertEqual(corrected_item.description, "Gold chain corrected")
        self.assertEqual(corrected_item.net_weight, Decimal("1.8000"))
        self.assertEqual(
            (
                corrected_item.allocated_principal,
                corrected_item.monthly_interest_rate,
                corrected_item.interest_rate_policy_id,
                corrected_item.interest_rate_override,
            ),
            original_terms,
        )
        corrected.refresh_from_db()
        self.assertEqual(corrected.revision, 3)
        audits = LoanChangeLog.objects.filter(
            loan=loan, event_kind="CURRENT_STATE_CORRECTED"
        ).order_by("pk")
        self.assertEqual(audits.count(), 2)
        self.assertEqual(
            audits[0].metadata["profile"],
            "current-state-position-correction/1",
        )
        self.assertEqual(
            audits[1].metadata["profile"],
            "current-state-collateral-correction/1",
        )

    def test_omitted_articles_retain_managed_interest_and_recover(self):
        from dataclasses import replace
        from .test_pawn_recovery import PawnRecoveryTests
        from apps.tenant_apps.loans.services.current_state_payoff import (
            project_managed_interest,
        )

        self.start_active_trial()
        loan = originate_current_state_loan(
            replace(self.command(), product_version_id=None), actor=self.actor
        )
        terms = loan.agreed_interest_terms

        def add(description):
            balance = loan.current_balance
            rows = [
                dict(
                    item_id=i.pk,
                    description=i.description,
                    quantity=i.quantity,
                    metal=i.metal,
                    gross_weight=i.gross_weight,
                    net_weight=i.net_weight,
                    purity_percentage=i.purity_percentage,
                    allocated_principal=i.allocated_principal,
                    monthly_interest_rate=i.monthly_interest_rate,
                    appraised_value=i.latest_appraised_value,
                )
                for i in loan.collateral_items.order_by("pk")
            ]
            rows.append(
                dict(
                    rows[0],
                    item_id=None,
                    description=description,
                    quantity=1,
                    allocated_principal=Decimal("100"),
                    monthly_interest_rate=Decimal("3"),
                )
            )
            correct_current_state_position(
                loan.pk,
                actor=self.actor,
                expected_revision=balance.revision,
                loan_date=loan.loan_date,
                loan_number=loan.loan_number,
                borrower_id=loan.borrower_id,
                principal_amount=loan.principal_amount,
                monthly_interest_rate=loan.monthly_interest_rate,
                tenure_months=loan.tenure_months,
                principal_outstanding=balance.principal_outstanding,
                interest_outstanding=balance.interest_outstanding,
                fees_outstanding=balance.fees_outstanding,
                position_date=balance.position_date,
                use_suggested_principal=True,
                collateral=rows,
                reason="Original article omitted from entry",
            )
            loan.refresh_from_db()

        add("Ring")
        self.assertEqual(loan.principal_amount, 600)
        projected = project_managed_interest(
            loan, loan.current_balance, payoff_date=self.today
        )
        self.assertIsNotNone(projected)
        self.assertEqual(len(projected[2]), 2)
        payment = record_current_state_payment(
            loan.pk,
            actor=self.actor,
            payment_date=self.today,
            principal_paid=50,
            expected_revision=loan.current_balance.revision,
        )
        loan.refresh_from_db()
        prior = loan.current_balance.interest_position["items"]
        add("Bangle")
        self.assertEqual(loan.agreed_interest_terms, terms)
        self.assertEqual(loan.current_balance.principal_outstanding, 650)
        amounts = loan.current_balance.interest_position["items"]
        self.assertEqual({key: amounts[key] for key in prior}, prior)
        self.assertEqual(
            len(
                project_managed_interest(
                    loan, loan.current_balance, payoff_date=self.today
                )[2]
            ),
            3,
        )
        original = PawnRecoveryTests.export(self)
        PawnRecoveryTests.empty(self)
        self.assertTrue(PawnRecoveryTests.restore(self, commit=True)["committed"])
        payment.refresh_from_db()
        self.assertEqual(payment.principal_paid, 50)
        restored = PawnRecoveryTests.export(self)
        for key in ("tables", "reconciliation", "files"):
            self.assertEqual(original[key], restored[key])

    def test_omitted_article_preserves_receipt_and_prints_updated_label(self):
        import fitz

        self.start_active_trial()
        loan = originate_current_state_loan(
            self.command(), actor=self.actor, initial_interest=12
        )
        record_current_state_payment(
            loan.pk,
            actor=self.actor,
            payment_date=self.today,
            principal_paid=100,
            expected_revision=loan.current_balance.revision,
        )
        loan.refresh_from_db()
        item = loan.collateral_items.get()
        client = self.make_workspace_client()
        client.force_login(self.actor)
        url = reverse(
            "workspace_loans:current_state_edit", args=[self.tenant.slug, loan.pk]
        )
        entry = client.get(url)
        self.assertNotContains(entry, "Product:")
        self.assertContains(entry, "+ Add collateral")
        data = {
            "borrower": loan.borrower_id,
            "loan_number": loan.loan_number,
            "loan_date": loan.loan_date.isoformat(),
            "position_date": self.today.isoformat(),
            "tenure_months": 6,
            "principal_outstanding": "400",
            "interest_outstanding": "12",
            "fees_outstanding": "0",
            "use_suggested_principal": "on",
            "expected_revision": loan.current_balance.revision,
            "collateral-TOTAL_FORMS": 1,
            "collateral-INITIAL_FORMS": 1,
            "collateral-0-item_id": item.pk,
            "collateral-0-description": item.description,
            "collateral-0-quantity": 1,
            "collateral-0-metal": "GOLD",
            "collateral-0-gross_weight": 1,
            "collateral-0-net_weight": 1,
            "collateral-0-purity_percentage": 100,
            "collateral-0-appraised_value": 1000,
            "collateral-0-allocated_principal": 500,
            "collateral-0-monthly_interest_rate": 2,
        }
        extra = client.post(url, dict(data, action="add_collateral"))
        self.assertContains(extra, 'name="collateral-1-description"')
        data.update(
            {
                "collateral-TOTAL_FORMS": 2,
                "collateral-1-description": "Silver coin",
                "collateral-1-quantity": 1,
                "collateral-1-metal": "SILVER",
                "collateral-1-gross_weight": 10,
                "collateral-1-net_weight": 9,
                "collateral-1-purity_percentage": 92,
                "collateral-1-appraised_value": 400,
                "collateral-1-allocated_principal": 100,
                "collateral-1-monthly_interest_rate": 5,
            }
        )
        self.assertContains(client.post(url, data), "Explain the omitted article")
        data["reason"] = "Coin and original advance omitted from ticket"
        self.assertContains(
            client.post(url, dict(data, **{"collateral-1-item_id": item.pk})),
            "list changed",
        )
        self.assertContains(
            client.post(url, dict(data, interest_outstanding=0)),
            "keep the recorded interest",
        )
        self.assertEqual(loan.collateral_items.count(), 1)
        saved = client.post(url, data)
        self.assertEqual(
            saved.status_code,
            302,
            (
                (saved.context["form"].errors, saved.context["formset"].errors)
                if saved.status_code == 200
                else saved.status_code
            ),
        )
        loan.refresh_from_db()
        self.assertEqual(loan.principal_amount, 600)
        self.assertEqual(loan.monthly_interest_rate, Decimal("2.5"))
        self.assertEqual(loan.current_balance.principal_outstanding, 500)
        self.assertEqual(loan.current_balance.interest_outstanding, 12)
        added = loan.collateral_items.get(description="Silver coin")
        self.assertEqual(added.custody_state, "IN_VAULT")
        self.assertNotEqual(item.packet_number, added.packet_number)
        history = loan.change_log.get(event_kind="CURRENT_STATE_CORRECTED")
        self.assertEqual(history.metadata["omitted_articles"][0]["item_id"], added.pk)
        self.assertEqual(len(history.metadata["before"]["collateral"]), 1)
        self.assertContains(client.post(url, data), "current row changed")
        self.assertEqual(loan.collateral_items.count(), 2)
        for route in ("loan_collateral_label", "pawn_loan_ticket_pdf"):
            response = client.get(
                reverse("workspace_loans:" + route, args=[self.tenant.slug, loan.pk])
            )
            self.assertEqual(response.status_code, 200, response.content[:150])
            with fitz.open(stream=response.content, filetype="pdf") as pdf:
                self.assertIn("Silver coin", " ".join(page.get_text() for page in pdf))

    def test_edit_loan_saves_original_row_and_rejects_duplicate_number(self):
        import fitz

        self.start_active_trial()
        loan = originate_current_state_loan(
            self.command(), actor=self.actor, initial_interest=12
        )
        record_current_state_payment(
            loan.pk,
            actor=self.actor,
            payment_date=self.today,
            principal_paid=100,
            expected_revision=loan.current_balance.revision,
        )
        loan.refresh_from_db()
        item = loan.collateral_items.get()
        item.allocated_principal = Decimal("300")
        item.save(update_fields=("allocated_principal",))
        silver = PawnCollateralItem.objects.create(
            workspace=self.tenant,
            loan=loan,
            description="Silver ring",
            quantity=1,
            metal="SILVER",
            gross_weight=1,
            net_weight=1,
            purity_percentage=100,
            allocated_principal=200,
            monthly_interest_rate=2,
        )
        borrower = Party.objects.create(display_name="Corrected borrower")
        client = self.make_workspace_client()
        client.force_login(self.actor)
        url = reverse(
            "workspace_loans:current_state_edit", args=[self.tenant.slug, loan.pk]
        )
        entry = client.get(url)
        self.assertContains(entry, "Edit Loan")
        self.assertContains(entry, "Save Changes")
        self.assertContains(entry, "Suggested principal outstanding")
        self.assertContains(entry, "Edit note (optional)")
        suggested = client.get(
            url, {"rate_for": "GOLD", "loan_date": self.today.isoformat()}
        )
        self.assertEqual(suggested.status_code, 200)
        self.assertIsNotNone(suggested.json()["rate"])
        missing = client.get(
            url, {"rate_for": "invalid", "loan_date": self.today.isoformat()}
        )
        self.assertIsNone(missing.json()["rate"])
        original_number = loan.loan_number
        data = {
            "borrower": borrower.pk,
            "loan_number": self.loan.loan_number,
            "loan_date": self.today.isoformat(),
            "principal_amount": "999",
            "tenure_months": "6",
            "principal_outstanding": "400",
            "interest_outstanding": "12",
            "use_suggested_principal": "on",
            "fees_outstanding": "0",
            "position_date": self.today.isoformat(),
            "expected_revision": loan.current_balance.revision,
            "collateral-TOTAL_FORMS": "2",
            "collateral-INITIAL_FORMS": "2",
            "collateral-0-item_id": item.pk,
            "collateral-0-description": "Corrected chain",
            "collateral-0-quantity": item.quantity,
            "collateral-0-metal": item.metal,
            "collateral-0-gross_weight": str(item.gross_weight),
            "collateral-0-net_weight": str(item.net_weight),
            "collateral-0-purity_percentage": str(item.purity_percentage),
            "collateral-0-appraised_value": str(item.latest_appraised_value),
            "collateral-0-allocated_principal": "300",
            "collateral-0-monthly_interest_rate": "3",
            "collateral-1-item_id": silver.pk,
            "collateral-1-description": silver.description,
            "collateral-1-quantity": "1",
            "collateral-1-metal": "SILVER",
            "collateral-1-gross_weight": "1",
            "collateral-1-net_weight": "1",
            "collateral-1-purity_percentage": "100",
            "collateral-1-appraised_value": "",
            "collateral-1-allocated_principal": "200",
            "collateral-1-monthly_interest_rate": "2",
        }
        for number in (self.loan.loan_number, self.loan.loan_number.swapcase()):
            duplicate = client.post(url, dict(data, loan_number=number))
            self.assertContains(duplicate, "Another loan already uses this number.")
        self.assertContains(duplicate, "Corrected chain")
        loan.refresh_from_db()
        item.refresh_from_db()
        self.assertEqual(loan.loan_number, original_number)
        self.assertNotEqual(item.description, "Corrected chain")

        data["loan_number"] = "CORRECTED-REGISTER-1"
        data["collateral-0-allocated_principal"] = ""
        invalid = client.post(url, data)
        self.assertContains(
            invalid, "Enter the principal and rate for every collateral item."
        )
        item.refresh_from_db()
        self.assertNotEqual(item.description, "Corrected chain")

        data["collateral-0-allocated_principal"] = "280"
        from urllib.parse import parse_qs, urlencode, urlsplit

        origin = (
            reverse(
                "workspace_loans:series_update", args=[self.tenant.slug, loan.series_id]
            )
            + "?check_tickets=1&ticket_issue_page=2#ticket-review"
        )
        contextual_edit = url + "?" + urlencode({"return_to": origin})
        response = client.post(contextual_edit, data)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(parse_qs(urlsplit(response.url).query)["return_to"], [origin])
        edit = loan.change_log.get(event_kind="CURRENT_STATE_CORRECTED")
        self.assertEqual(edit.actor, self.actor)
        self.assertEqual(edit.reason, "")
        self.assertEqual(edit.metadata["before"]["loan_number"], original_number)
        self.assertEqual(edit.metadata["after"]["loan_number"], data["loan_number"])
        self.assertEqual(
            edit.metadata["after"]["collateral"][0]["description"], "Corrected chain"
        )
        detail = client.get(response.url)
        self.assertContains(detail, "Back to register review")
        loan.refresh_from_db()
        item.refresh_from_db()
        self.assertEqual(loan.borrower, borrower)
        self.assertEqual(loan.loan_number, data["loan_number"])
        self.assertEqual(loan.principal_amount, Decimal("480"))
        self.assertEqual(loan.monthly_interest_rate, Decimal("2.583333"))
        self.assertEqual(item.description, "Corrected chain")
        self.assertEqual(item.monthly_interest_rate, Decimal("3"))
        silver.refresh_from_db()
        self.assertEqual(silver.monthly_interest_rate, Decimal("2"))
        self.assertEqual(loan.current_balance.revision, 3)
        self.assertEqual(loan.current_balance.principal_outstanding, Decimal("380"))
        self.assertEqual(loan.current_balance.interest_outstanding, Decimal("12"))
        self.assertEqual(PawnLoanPayment.objects.filter(loan=loan).count(), 1)

        data.pop("use_suggested_principal")
        data.update(
            expected_revision=3, principal_outstanding="370", interest_outstanding="14"
        )
        self.assertEqual(client.post(url, data).status_code, 302)
        loan.current_balance.refresh_from_db()
        self.assertEqual(loan.current_balance.principal_outstanding, Decimal("370"))
        self.assertEqual(loan.current_balance.interest_outstanding, Decimal("14"))
        self.assertEqual(PawnLoanPayment.objects.filter(loan=loan).count(), 1)

        ticket_url = reverse(
            "workspace_loans:pawn_loan_ticket_pdf", args=[self.tenant.slug, loan.pk]
        )
        prior_ticket = client.get(ticket_url)
        self.assertEqual(prior_ticket.status_code, 200)
        prior_issue = prior_ticket["X-Rokkad-Document-Issue"]
        data.update(expected_revision=loan.current_balance.revision)
        data["collateral-0-allocated_principal"] = "270"
        self.assertEqual(client.post(url, data).status_code, 302)
        loan.refresh_from_db()
        self.assertEqual(loan.principal_amount, Decimal("470"))

        corrected_ticket = client.get(ticket_url)
        self.assertEqual(corrected_ticket.status_code, 200)
        self.assertNotEqual(corrected_ticket["X-Rokkad-Document-Issue"], prior_issue)
        for response, principal in ((prior_ticket, "480"), (corrected_ticket, "470")):
            with fitz.open(stream=response.content, filetype="pdf") as document:
                printed = " ".join(document[0].get_text().split())
            self.assertIn(f"INR {principal}", printed)
            self.assertIn(loan.loan_number, printed)
        self.assertEqual(
            client.get(ticket_url, {"issued": prior_issue}).content,
            prior_ticket.content,
        )

    def test_stale_correction_is_rejected_without_partial_change(self):
        loan = originate_current_state_loan(self.command(), actor=self.actor)
        balance = loan.current_balance
        with self.assertRaisesMessage(CurrentStateCorrectionError, "changed"):
            correct_current_state_position(
                loan.pk,
                actor=self.actor,
                reason="Stale correction",
                expected_revision=balance.revision + 1,
                loan_date=self.today,
                principal_amount=500,
                monthly_interest_rate=2,
                tenure_months=6,
                principal_outstanding=400,
                interest_outstanding=0,
                fees_outstanding=0,
                position_date=self.today,
            )
        balance.refresh_from_db()
        self.assertEqual(balance.principal_outstanding, 500)
        self.assertFalse(
            LoanChangeLog.objects.filter(
                loan=loan, event_kind="CURRENT_STATE_CORRECTED"
            ).exists()
        )

    def test_ordinary_aggregates_prefer_accepted_current_rows(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        loan = originate_current_state_loan(self.command(), actor=self.actor)
        PawnLoanCurrentBalance.objects.filter(loan=loan).update(
            principal_outstanding="321.00",
            interest_outstanding="12.00",
            fees_outstanding="3.00",
        )
        with CaptureQueriesContext(connection) as borrower_queries:
            borrower = borrower_position_summary(
                workspace=self.tenant,
                party=loan.borrower,
                as_of_date=self.today,
            )
        self.assertFalse(
            any("loans_pawnloanevent" in query["sql"] for query in borrower_queries)
        )
        self.assertEqual(borrower["totals"]["total"], Decimal("336.00"))
        self.assertEqual(borrower["unavailable"], 0)
        self.assertEqual(borrower["custody_count"], 0)
        self.assertEqual(borrower["past_due"], 0)
        history = get_party_pawn_loan_history_summary(loan.borrower)
        self.assertEqual(history["counts"]["active_outstanding"], Decimal("336.00"))
        self.assertEqual(history["active_loans"][0].principal_due, Decimal("321.00"))
        dashboard = get_workspace_pawn_loan_dashboard_summary(workspace=self.tenant)
        self.assertTrue(dashboard["totals_complete"])
        with CaptureQueriesContext(connection) as queries:
            portfolio = get_pawn_portfolio_summary(as_of_date=self.today)
        event_reads = [
            query["sql"]
            for query in queries
            if f'FROM "{PawnLoanEvent._meta.db_table}"' in query["sql"]
        ]
        self.assertEqual(len(event_reads), 1)
        self.assertIn(f'"loan_id" IN ({self.loan.pk})', event_reads[0])
        self.assertEqual(portfolio.balance_error_count, 0)
        overview = get_business_overview(workspace=self.tenant)
        self.assertEqual(overview["unavailable_balance_count"], 0)

    def test_current_state_workspace_rejects_legacy_origination_routes(self):
        self.start_active_trial()
        client = self.make_workspace_client()
        client.force_login(self.actor)
        routes = (
            "pawn_loan_update",
            "pawn_loan_split",
            "pawn_loan_replace_draft",
            "pawn_loan_approve",
            "pawn_loan_reopen",
            "pawn_loan_disburse",
            "pawn_loan_review_disburse",
            "pawn_loan_record_completed_payout",
            "pawn_loan_record_earlier_payout",
            "pawn_loan_correct_origination",
        )
        with override_settings(
            CURRENT_STATE_LENDING_ENABLED=True,
            CURRENT_STATE_LENDING_WORKSPACE_SLUGS=[self.tenant.slug],
        ):
            for name in routes:
                with self.subTest(route=name):
                    url = reverse(
                        f"workspace_loans:{name}", args=[self.tenant.slug, self.loan.pk]
                    )
                    if name in {"pawn_loan_split", "pawn_loan_replace_draft"}:
                        self.assertEqual(client.get(url).status_code, 404)
                    self.assertEqual(client.post(url).status_code, 404)

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["different-workspace"],
    )
    def test_current_state_routes_are_hidden_outside_the_pilot(self):
        self.start_active_trial()
        LoanEntryPreference.objects.update_or_create(
            workspace=self.tenant,
            license=None,
            series=None,
            defaults={"purpose": "DIRECT"},
        )
        client = self.make_workspace_client()
        client.force_login(self.actor)
        response = client.get(
            reverse(
                "workspace_loans:current_state_create",
                kwargs={"workspace_slug": self.tenant.slug},
            )
        )
        self.assertEqual(response.status_code, 404)
        entry = client.get(
            reverse(
                "workspace_slug_loan_create",
                kwargs={"workspace_slug": self.tenant.slug},
            )
        )
        self.assertTemplateUsed(entry, "loans/pawn/routine_entry.html")
        self.assertContains(entry, 'name="effective_date"')
        self.assertNotContains(entry, "Save Loan")
        LoanEntryPreference.objects.filter(workspace=self.tenant).update(
            purpose="PAPER"
        )
        paper_entry = client.get(
            reverse(
                "workspace_slug_loan_create",
                kwargs={"workspace_slug": self.tenant.slug},
            )
        )
        self.assertContains(paper_entry, 'name="intent_token"')
        self.assertNotContains(paper_entry, "Save Loan")

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["current-state-origination"],
    )
    def test_new_loan_reuses_claims_only_within_one_get(self):
        from apps.tenant_apps.loans.services import recorded_numbers

        self.start_active_trial()
        client = self.make_workspace_client()
        client.force_login(self.actor)
        url = reverse("workspace_loans:current_state_create", args=[self.tenant.slug])
        with patch.object(
            recorded_numbers,
            "retained_ticket_references",
            wraps=recorded_numbers.retained_ticket_references,
        ) as read:
            first = client.get(url)
            self.assertContains(first, "Automatic ticket number")
            self.assertContains(first, "data-payout-strip", count=1)
            self.assertContains(first, "Save Loan &amp; record payout")
            self.assertContains(first, 'inputmode="decimal"')
            self.assertContains(first, 'inputmode="numeric"')
            self.assertEqual(read.call_count, 1)
            initial = first.context["selected_number_preview"]["value"]
            issued = originate_current_state_loan(self.command(), actor=self.actor)
            self.assertEqual(issued.loan_number, initial)
            read.reset_mock()
            second = client.get(url)
            self.assertContains(second, "Automatic ticket number")
            self.assertEqual(read.call_count, 1)
            self.assertNotEqual(
                second.context["selected_number_preview"]["value"], initial
            )

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["current-state-origination"],
    )
    def test_pilot_new_loan_has_only_live_numbering(self):
        self.start_active_trial()
        client = self.make_workspace_client()
        client.force_login(self.actor)
        url = reverse(
            "workspace_loans:current_state_create",
            kwargs={"workspace_slug": self.tenant.slug},
        )
        entry = client.get(
            url, {"series": self.loan.series_id, "numbering_lane": "earlier"}
        )
        self.assertContains(entry, "Automatic ticket number")
        self.assertContains(
            entry,
            "Next available number assigned on save.",
        )
        self.assertNotContains(entry, 'name="sequence_number"')
        self.assertNotContains(entry, "Record an earlier loan")
        self.assertNotContains(entry, "Skip this number")
        setup = client.get(
            reverse("workspace_loans:license_list", args=[self.tenant.slug])
        )
        self.assertContains(setup, "What applies by register today")
        self.assertContains(setup, "Next ticket preview")
        self.assertContains(setup, "Staff appraisal required.")
        self.assertNotContains(setup, "Review repayment type")
        directory = client.get(
            reverse("workspace_loans:pawn_loan_list", args=[self.tenant.slug])
        )
        self.assertEqual(directory.status_code, 200)
        send_url = reverse(
            "workspace_notify:notify_v2_batch_send_digital",
            args=[self.tenant.slug, 1],
        )
        with patch("apps.tenant_apps.notify_v2.views.get_object_or_404") as lookup:
            self.assertEqual(client.post(send_url).status_code, 404)
        lookup.assert_not_called()
        for name, ids in (
            ("pawn_loan_notice_create", [self.loan.pk]),
            ("pawn_loan_notice_retry", [self.loan.pk, 1]),
            ("pawn_risk_borrower_notice_create", [1]),
        ):
            notice_url = reverse(
                f"workspace_loans:{name}", args=[self.tenant.slug, *ids]
            )
            self.assertEqual(client.post(notice_url).status_code, 404)
        from apps.tenancy.context import workspace_context
        from apps.tenant_apps.loans.services import pawn_notices

        with (
            workspace_context(self.tenant.pk),
            patch.object(
                pawn_notices,
                "dispatch_due_notices",
                wraps=pawn_notices.dispatch_due_notices,
            ) as dispatch,
        ):
            self.assertEqual(pawn_notices.dispatch_due_pawn_loan_notices().due_count, 0)
        self.assertTrue(dispatch.call_args.args[0].query.is_empty())
        self.assertNotContains(
            directory,
            f'href="{reverse("workspace_slug_notifications", args=[self.tenant.slug])}"',
        )
        self.assertNotContains(directory, 'value="DRAFT"')
        self.assertNotContains(directory, 'value="APPROVED"')
        self.assertNotContains(directory, "Awaiting payout")
        for state in ("ACTIVE", "CLOSED", "CANCELLED"):
            self.assertContains(directory, f'value="{state}"')
        setup = client.get(
            reverse(
                "workspace_loans:series_update",
                kwargs={"workspace_slug": self.tenant.slug, "pk": self.loan.series_id},
            )
        )
        self.assertContains(setup, "Import earlier loans through Business Data.")
        self.assertNotContains(setup, "Use an existing register and reserve")
        workflow_url = reverse(
            "workspace_loans:loan_workflow_settings", args=[self.tenant.slug]
        )
        economics = client.get(
            reverse("workspace_loans:pawn_economics_setup", args=[self.tenant.slug])
        )
        self.assertContains(economics, "Defaults for new loans")
        self.assertContains(economics, "Dated rules")
        self.assertContains(economics, "section=fees")
        self.assertNotContains(economics, workflow_url)
        self.assertNotContains(economics, "#workspace-entry-path")
        self.assertEqual(client.get(workflow_url).status_code, 404)
        self.assertEqual(
            client.post(workflow_url, {"mode": "EXTENDED"}).status_code, 404
        )
        controls_url = reverse(
            "workspace_loans:origination_settings", args=[self.tenant.slug]
        )
        controls = client.get(controls_url)
        self.assertContains(controls, "Collateral photographs")
        self.assertContains(controls, "Maximum buying-quote age")
        self.assertContains(controls, "when recording a new loan")
        self.assertNotContains(controls, "when approving a payout now")
        with override_settings(CURRENT_STATE_LENDING_ENABLED=False):
            self.assertEqual(client.get(workflow_url).status_code, 200)
            self.assertContains(client.get(controls_url), "when approving a payout now")
        checklist = client.get(
            reverse("workspace_slug_settings_setup", args=[self.tenant.slug]),
            {"step": "lending"},
        )
        self.assertContains(
            checklist, "Set the interest, tenure and valuation defaults"
        )
        self.assertNotContains(checklist, "Review repayment type")
        self.assertNotContains(checklist, workflow_url)
        self.assertNotContains(checklist, "Existing paper loans")
        with override_settings(SIMPLE_BUSINESS_EXCHANGE_ENABLED=True):
            workbook_url = reverse(
                "workspace_portability:simple_business_exchange",
                args=[self.tenant.slug],
            )
            economics = client.get(
                reverse("workspace_loans:pawn_economics_setup", args=[self.tenant.slug])
            )
            self.assertContains(economics, f'href="{workbook_url}"')
            self.assertNotContains(
                economics,
                reverse("workspace_portability:loan_upload", args=[self.tenant.slug]),
            )
            for name in (
                "guided_upload",
                "archive_upload",
                "loan_upload",
                "restore_borrowers",
                "loan_setup",
                "upload",
            ):
                url = reverse(f"workspace_portability:{name}", args=[self.tenant.slug])
                self.assertRedirects(
                    client.get(url), workbook_url, fetch_redirect_response=False
                )
                self.assertEqual(client.post(url).status_code, 405)
            batch_id = "00000000-0000-0000-0000-000000000001"
            for name in (
                "guided_batch",
                "archive_batch",
                "opening_batch",
                "restore_batch",
                "loan_batch",
                "bundle_history",
                "batch",
            ):
                url = reverse(
                    f"workspace_portability:{name}", args=[self.tenant.slug, batch_id]
                )
                self.assertEqual(client.post(url).status_code, 405)
            self.assertEqual(
                client.post(
                    reverse("workspace_portability:bundle", args=[self.tenant.slug])
                ).status_code,
                405,
            )
            starting = client.get(
                reverse("workspace_slug_settings_setup", args=[self.tenant.slug]),
                {"step": "starting"},
            )
            first_loan_setup = client.get(
                reverse("workspace_slug_settings_setup", args=[self.tenant.slug]),
                {"step": "review"},
            )
        self.assertEqual(starting.context["journey"]["step"], "license")
        self.assertContains(starting, "Licence and series")
        self.assertContains(first_loan_setup, "Import earlier loans in Business Data")
        self.assertNotContains(starting, "Work alongside paper books")
        self.assertNotContains(starting, "?entry=paper")

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"],
    )
    def test_new_loan_ltv_confirmation_uses_policy_and_actual_collateral(self):
        self.start_active_trial()
        client = self.make_workspace_client()
        client.force_login(self.actor)
        borrower = Party.objects.create(display_name="LTV confirmation borrower")
        url = reverse("workspace_slug_loan_create", args=[self.tenant.slug])
        entry = client.get(url)
        self.assertContains(entry, 'name="confirm_ltv_exception"')
        self.assertNotContains(entry, 'name="ltv_override_ratio"')
        self.assertNotContains(entry, 'name="ltv_override_reason"')
        payload = {
            "borrower": borrower.pk,
            "series": self.loan.series_id,
            "product_version": self.loan.product_version_id,
            "loan_date": self.today.isoformat(),
            "tenure_months": 6,
            "action": "complete",
            "submission_token": entry.context["submission_token"],
            "collateral-TOTAL_FORMS": 1,
            "collateral-INITIAL_FORMS": 0,
            "collateral-0-description": "Gold chain",
            "collateral-0-quantity": 1,
            "collateral-0-metal": "GOLD",
            "collateral-0-gross_weight": 1,
            "collateral-0-net_weight": 1,
            "collateral-0-purity_percentage": 100,
            "collateral-0-latest_appraised_value": "1000",
            "collateral-0-allocated_principal": "900",
        }
        unconfirmed = client.post(
            url, payload | {"ltv_override_ratio": "1", "ltv_override_reason": "forged"}
        )
        self.assertContains(
            unconfirmed, "Tick Proceed above the LTV limit and save again"
        )
        self.assertFalse(
            PawnLoanCurrentBalance.objects.filter(loan__borrower=borrower).exists()
        )
        appraisal = client.get(
            reverse(
                "workspace_loans:collateral_appraisal_suggestion",
                args=[self.tenant.slug],
            ),
            {
                "series": self.loan.series_id,
                "as_of": self.today.isoformat(),
                "request_key": 1,
                "metal": "GOLD",
                "gross_weight": 1,
                "net_weight": 1,
                "purity": 100,
                "appraisal": 1000,
                "principal": 900,
                "show_metal_estimate": 1,
            },
        )
        self.assertContains(appraisal, "data-above-ltv-limit")
        self.assertContains(appraisal, "Requested LTV: 90%")

        from .test_staff_completion import StaffCompletionTests

        staff, _ = StaffCompletionTests.staff(
            self, "ltv-checkbox-counter", ("data_view", "data_create", "loan_disburse")
        )
        staff_client = self.make_workspace_client()
        staff_client.force_login(staff)
        staff_entry = staff_client.get(url)
        self.assertNotContains(staff_entry, 'name="confirm_ltv_exception"')
        denied = staff_client.post(
            url,
            payload
            | {
                "submission_token": staff_entry.context["submission_token"],
                "confirm_ltv_exception": "on",
            },
        )
        self.assertContains(denied, "exceeds its maximum")
        above_value = client.post(
            url,
            payload
            | {
                "confirm_ltv_exception": "on",
                "collateral-0-allocated_principal": "1001",
            },
        )
        self.assertContains(
            above_value, "Reduce the principal to the eligible collateral value or less"
        )
        self.assertFalse(
            PawnLoanCurrentBalance.objects.filter(loan__borrower=borrower).exists()
        )
        payload["confirm_ltv_exception"] = "on"
        payload["payout_review"] = self._live_payout_review(client, payload)
        confirmed = client.post(url, payload)
        self.assertEqual(
            confirmed.status_code, 302, getattr(confirmed, "context", None)
        )
        loan = PawnLoanCurrentBalance.objects.get(loan__borrower=borrower).loan
        self.assertEqual(loan.ltv_override_ratio, Decimal("0.9"))
        log = LoanChangeLog.objects.get(
            loan=loan, event_kind="CURRENT_STATE_ORIGINATED"
        )
        self.assertEqual(log.actor, self.actor)
        confirmation = log.metadata["ltv_confirmation"]
        self.assertEqual(Decimal(confirmation["policy_ltv_ratio"]), Decimal("0.8"))
        self.assertEqual(Decimal(confirmation["actual_loan_ltv_ratio"]), Decimal("0.9"))

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["current-state-origination"],
    )
    def test_owner_ui_completes_current_state_loan_journey(self):
        self._owner_ui_completes_loan_journey()

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["current-state-origination"],
    )
    def test_owner_ui_releases_to_borrower_after_ticket_loss(self):
        self._owner_ui_completes_loan_journey(lost_ticket=True)

    def test_portfolio_breakdowns_follow_accepted_balance_and_inventory(self):
        from apps.tenant_apps.loans.selectors.owner_reports import get_owner_report
        from apps.tenant_apps.loans.selectors.portfolio_analysis import (
            get_portfolio_analysis,
        )
        from .test_statutory_notices import on_day

        self.start_active_trial()
        sections = {
            "license_totals": 2,
            "series_totals": 2,
            "maturity": 2,
            "year_totals": 6,
        }

        def principal(section, on=self.today):
            report = get_portfolio_analysis(section=section, as_of_date=on)
            return report["totals"][sections[section]], report["incomplete_count"]

        before = {section: principal(section) for section in sections}
        day_before = self.today - timedelta(days=1)
        unavailable_before = principal("series_totals", day_before)[1]
        loan = originate_current_state_loan(self.command(), actor=self.actor)
        self.assertEqual(
            principal("series_totals", day_before)[1], unavailable_before + 1
        )
        record_current_state_payment(
            loan.pk,
            actor=self.actor,
            payment_date=self.today,
            principal_paid=100,
            expected_revision=loan.current_balance.revision,
            recognize_interest=False,
        )
        self.assertFalse(loan.loan_events.exists())
        position = get_current_loan_position(loan.pk, as_of_date=self.today)
        self.assertEqual(position.principal_outstanding, 400)
        for section in sections:
            with self.subTest(section=section):
                self.assertEqual(
                    principal(section),
                    (
                        before[section][0] + position.principal_outstanding,
                        before[section][1],
                    ),
                )
        borrower = get_owner_report(
            section="borrower_concentration",
            as_of_date=self.today,
            query=loan.loan_number,
        )
        self.assertEqual(
            borrower["rows"][0]["cells"][2:4],
            (400, position.recorded_interest_outstanding),
        )
        with on_day(position.maturity_date):
            upcoming = get_owner_report(
                section="upcoming_maturities",
                as_of_date=position.maturity_date,
                query=loan.loan_number,
            )
        self.assertEqual(
            upcoming["rows"][0]["cells"][2:5], (position.maturity_date, 0, 400)
        )

        client = self.make_workspace_client()
        client.force_login(self.actor)
        report_url = reverse(
            "workspace_loans:pawn_loan_reports", args=[self.tenant.slug]
        )
        inventory = client.get(report_url, {"section": "collateral_totals"})
        self.assertEqual(inventory.status_code, 200)
        group = next(
            row
            for row in inventory.context["analysis"]["rows"]
            if row["filters"]
            == {
                "metal": "GOLD",
                "custody_state": "IN_VAULT",
                "loan_state": "ACTIVE",
            }
        )
        listed = client.get(group["url"])
        self.assertContains(listed, loan.loan_number)
        self.assertEqual(listed.context["table"].paginator.count, group["cells"][1])
        years = client.get(report_url, {"section": "year_totals"})
        year = next(
            row
            for row in years.context["analysis"]["rows"]
            if row["cells"][0] == str(self.today.year)
        )
        directory = client.get(year["url"])
        self.assertEqual(
            directory.context["page_obj"].paginator.count, year["cells"][1]
        )
        export_url = reverse(
            "workspace_loans:pawn_loan_report_export",
            args=[self.tenant.slug, "series_totals", "csv"],
        )
        self.assertContains(client.get(export_url), "Principal outstanding")

    def test_borrower_statement_uses_accepted_balance_only_from_its_position_date(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        from apps.tenant_apps.loans.selectors.reports import (
            get_pawn_loan_reports,
            get_pawn_party_statement,
        )
        from apps.tenant_apps.loans.services.report_exports import (
            build_pawn_loan_report_dataset,
        )

        loan = originate_current_state_loan(
            self.command(), actor=self.actor, initial_interest=20
        )
        with CaptureQueriesContext(connection) as queries:
            current = get_pawn_party_statement(
                party_id=loan.borrower_id, as_of_date=self.today
            )
        self.assertFalse(
            any(
                'FROM "loans_pawnloancurrentbalance"' in query["sql"]
                for query in queries
            )
        )
        self.assertEqual(current.total_principal_outstanding, Decimal("500"))
        self.assertEqual(current.total_due, loan.current_balance.total_due)

        report = get_pawn_loan_reports(as_of_date=self.today)
        row = next(row for row in report.portfolio if row.loan.pk == loan.pk)
        self.assertEqual(row.balance, current.loans[0].balance)
        self.assertNotIn(
            "MISSING_DISBURSAL_EVENT",
            {issue.code for issue in report.issues if issue.loan.pk == loan.pk},
        )
        dataset = build_pawn_loan_report_dataset(report, "interest_due")
        exported = next(row for row in dataset.rows if row[0] == loan.loan_number)
        self.assertEqual(exported[2:7], (row.balance.due_date, 500, 20, 0, 520))

        earlier = get_pawn_party_statement(
            party_id=loan.borrower_id, as_of_date=self.today - timedelta(days=1)
        )
        self.assertIsNone(earlier.loans[0].balance)
        self.assertIsNone(earlier.total_due)
        self.assertIsNone(earlier.total_principal_outstanding)
        past_report = get_pawn_loan_reports(as_of_date=earlier.as_of_date)
        past_row = next(row for row in past_report.portfolio if row.loan.pk == loan.pk)
        self.assertIsNone(past_row.balance)
        self.assertIn("before their position date", past_row.balance_error)

    def test_monthly_statement_reads_accepted_balance_without_projecting_backwards(
        self,
    ):
        from apps.tenant_apps.loans.selectors.owner_reports import get_owner_report
        from .test_statutory_notices import on_day

        trial = self.start_active_trial()
        set_workspace_trial_end(
            self.tenant, ends_at=trial.trial_end_date + timedelta(days=31)
        )
        loan = originate_current_state_loan(
            self.command(), actor=self.actor, initial_interest=20
        )

        def statement(on):
            report = get_owner_report(
                section="monthly_business",
                as_of_date=on,
                monthly_cutoff=on,
                query=loan.loan_number,
            )
            return report, {row["cells"][0]: row["cells"][1:] for row in report["rows"]}

        report, metrics = statement(self.today)
        self.assertEqual(metrics["Principal outstanding at start"], (0, 0))
        self.assertEqual(metrics["Principal outstanding at end"], (500, 0))
        self.assertEqual(
            metrics["Actual cash paid"][0],
            500 - loan.advance_interest_deducted - loan.fees_deducted_at_payout,
        )
        self.assertIsNone(
            metrics["Principal opened, including renewals (net of reversals)"][0]
        )
        self.assertTrue(
            any("accepted balance" in warning for warning in report["warnings"])
        )

        next_month = (self.today.replace(day=28) + timedelta(days=4)).replace(day=1)
        with on_day(next_month):
            payment = record_current_state_payment(
                loan.pk,
                actor=self.actor,
                payment_date=next_month,
                principal_paid=100,
                interest_paid=5,
                expected_revision=loan.current_balance.revision,
                recognize_interest=False,
            )
            report, metrics = statement(next_month)
            self.assertEqual(metrics["Principal outstanding at start"], (None, 0))
            self.assertEqual(metrics["Principal outstanding at end"], (400, None))
            self.assertEqual(metrics["Actual cash received"][0], 105)
            self.assertIsNone(
                metrics["Principal settled, including renewals (net of reversals)"][0]
            )
            self.assertEqual(report["details"][1][1:], (400, 0))
            client = self.make_workspace_client()
            client.force_login(self.actor)
            export_url = reverse(
                "workspace_loans:pawn_loan_report_export",
                args=[self.tenant.slug, "monthly_business", "csv"],
            )
            export = client.get(
                export_url, {"q": loan.loan_number, "as_of": next_month}
            )
            self.assertContains(
                export, "Principal outstanding at end,400.00,Unavailable"
            )
            ageing_options = dict(
                section="interest_ageing", as_of_date=next_month, query=loan.loan_number
            )
            earlier = get_owner_report(**(ageing_options | {"as_of_date": self.today}))[
                "rows"
            ][0]["cells"]
            self.assertEqual(earlier[2:5], (None, None, None))
            self.assertEqual(earlier[9], "Unavailable before balance date")
            aged = get_owner_report(**ageing_options)["rows"][0]["cells"]
            self.assertEqual(aged[2:5], (400, 15, 415))
            self.assertIsNone(aged[6])
            self.assertEqual(aged[8], next_month)
            balance = loan.current_balance
            balance.refresh_from_db()
            void_current_state_payment(
                payment.pk,
                actor=self.actor,
                reason="Correct the receipt",
                expected_revision=balance.revision,
            )
            aged = get_owner_report(**ageing_options)["rows"][0]["cells"]
            self.assertEqual(aged[2:5], (500, 20, 520))
            self.assertEqual(aged[8], "No later interest receipt recorded")

    def test_cash_reports_reconcile_current_state_payout_receipt_and_void(self):
        from apps.tenant_apps.loans.selectors.business_overview import (
            get_daily_counter_activity,
        )
        from apps.tenant_apps.loans.selectors.owner_reports import get_owner_report
        from apps.tenant_apps.loans.selectors.pledge_book import pledge_book_report
        from .test_statutory_notices import on_day

        trial = self.start_active_trial()
        set_workspace_trial_end(
            self.tenant, ends_at=trial.trial_end_date + timedelta(days=31)
        )
        prior = get_daily_counter_activity(workspace=self.tenant)
        loan = originate_current_state_loan(self.command(), actor=self.actor)
        options = dict(
            as_of_date=self.today, start_date=self.today, query=loan.loan_number
        )
        daybook = get_owner_report(section="cash_daybook", **options)
        advance = loan.advance_interest_deducted
        fees = loan.fees_deducted_at_payout
        net = 500 - advance - fees
        counter = get_daily_counter_activity(workspace=self.tenant)
        self.assertEqual(counter["new_loans"], prior["new_loans"] + 1)
        self.assertEqual(counter["proceeds"], prior["proceeds"] + net)
        self.assertEqual(daybook["totals"][4:11], (0, net, 0, 0, 0, advance, fees))
        self.assertIn("Loan payout", daybook["rows"][0]["cells"][3])
        month = get_owner_report(section="monthly_business", **options)
        amounts = {row["cells"][0]: row["cells"][1] for row in month["rows"]}
        self.assertEqual(amounts["Actual cash paid"], net)
        self.assertEqual(amounts["New loan payouts recorded"], 1)
        self.assertEqual(
            get_owner_report(
                section="cash_daybook", **(options | {"query": "missing"})
            )["totals"][4:11],
            (0,) * 7,
        )
        client = self.make_workspace_client()
        client.force_login(self.actor)
        url = reverse(
            "workspace_loans:pawn_loan_report_export",
            args=[self.tenant.slug, "cash_daybook", "csv"],
        )
        response = client.get(
            url, {"q": loan.loan_number, "as_of": self.today, "from_date": self.today}
        )
        self.assertContains(response, "Loan payout")
        next_day = (self.today.replace(day=28) + timedelta(days=4)).replace(day=1)
        entered_on = next_day + timedelta(days=1)
        register_filters = dict(
            workspace=self.tenant,
            actor=self.actor,
            license_id=loan.license_id,
            start=self.today,
            end=self.today,
        )
        with on_day(entered_on):
            client = self.make_workspace_client()
            client.force_login(self.actor)
            payment = record_current_state_payment(
                loan.pk,
                actor=self.actor,
                payment_date=next_day,
                principal_paid=100,
                expected_revision=loan.current_balance.revision,
                recognize_interest=False,
            )
            self.assertEqual(payment.total_paid, 100)
            counter = get_daily_counter_activity(
                workspace=self.tenant, as_of_date=next_day
            )
            self.assertEqual((counter["receipts_count"], counter["total"]), (1, 100))
            receipts_only = get_owner_report(
                section="cash_daybook",
                as_of_date=next_day,
                start_date=next_day,
                query=loan.loan_number,
            )
            self.assertEqual(receipts_only["totals"][4:9], (100, 0, 100, 0, 0))
            self.assertIn("Payment receipt", receipts_only["rows"][0]["cells"][3])
            self.assertFalse(receipts_only["warnings"])
            export = client.get(
                url, {"q": loan.loan_number, "as_of": next_day, "from_date": next_day}
            )
            self.assertContains(export, f"Payment receipt #{payment.pk}")
            monthly = get_owner_report(
                section="monthly_business", as_of_date=next_day, query=loan.loan_number
            )
            amounts = {row["cells"][0]: row["cells"][1] for row in monthly["rows"]}
            self.assertEqual(amounts["Actual cash received"], 100)
            self.assertEqual(amounts["Actual cash paid"], 0)
            register = pledge_book_report(**register_filters, cutoff=entered_on)
            entry = next(
                entry for entry in register.entries if entry["loan_id"] == loan.pk
            )
            self.assertIn(
                f"{next_day:%d/%m/%Y} Payment: Rs 100 (principal Rs 100, interest Rs 0, fees Rs 0); receipt {payment.pk}",
                entry["payments"],
            )
            with self.settings(CURRENT_STATE_LENDING_ENABLED=False):
                filters = {"section": "daily", "as_of": next_day, "q": loan.loan_number}
                daily_url = reverse(
                    "workspace_loans:pawn_loan_reports", args=[self.tenant.slug]
                )
                response = client.get(daily_url, filters)
                self.assertContains(response, "Recorded date")
                daily = response.context["owner_report"]
                (row,) = daily["rows"]
                self.assertEqual(row["cells"][1:3], (next_day, entered_on))
                self.assertEqual(row["cells"][5], 100)
                self.assertIn(("Opening principal", 500, 0), daily["details"])
                self.assertIn(("Principal settled", 100, 0), daily["details"])
                self.assertIn(("Closing principal", 400, 0), daily["details"])
                self.assertIn(("Physical handovers recorded", 0, 0), daily["details"])
                daily_export = reverse(
                    "workspace_loans:pawn_loan_report_export",
                    args=[self.tenant.slug, "daily", "csv"],
                )
                self.assertContains(
                    client.get(daily_export, filters), f"{next_day},{entered_on}"
                )
                for format_, signature in (("xlsx", b"PK"), ("pdf", b"%PDF")):
                    daily_export = reverse(
                        "workspace_loans:pawn_loan_report_export",
                        args=[self.tenant.slug, "daily", format_],
                    )
                    exported = client.get(daily_export, filters)
                    self.assertEqual(exported.status_code, 200)
                    self.assertTrue(exported.content.startswith(signature))
        void_day = entered_on + timedelta(days=1)
        with on_day(void_day):
            loan.current_balance.refresh_from_db()
            void_current_state_payment(
                payment.pk,
                actor=self.actor,
                reason="Receipt needs cash reconciliation",
                expected_revision=loan.current_balance.revision,
            )
            voided = get_owner_report(
                section="daily", as_of_date=next_day, query=loan.loan_number
            )
            self.assertIn(("Principal settled", None, 1), voided["details"])
            unresolved = get_owner_report(
                section="cash_daybook",
                as_of_date=void_day,
                start_date=next_day,
                query=loan.loan_number,
            )
            self.assertEqual(
                [row["cells"][1] for row in unresolved["rows"]], [next_day, void_day]
            )
            self.assertIsNone(unresolved["totals"][4])
            self.assertIsNone(unresolved["totals"][5])
            self.assertIn(
                ("Known principal received (INR)", Decimal("0"), 2),
                unresolved["details"],
            )
            month = get_owner_report(
                section="monthly_business",
                as_of_date=void_day,
                query=loan.loan_number,
            )
            figures = {row["cells"][0]: row["cells"][1] for row in month["rows"]}
            self.assertIsNone(figures["Actual cash received"])
            self.assertIsNone(figures["Net recorded cash movement"])
            register = pledge_book_report(**register_filters, cutoff=void_day)
            entry = next(
                entry for entry in register.entries if entry["loan_id"] == loan.pk
            )
            self.assertTrue(entry["payments"].startswith(f"VOID {next_day:%d/%m/%Y}"))
            self.assertIn(f"receipt {payment.pk}", entry["payments"])
            self.assertIsNone(
                get_daily_counter_activity(workspace=self.tenant)["total"]
            )
            self.assertIsNone(
                get_daily_counter_activity(workspace=self.tenant, as_of_date=next_day)[
                    "total"
                ]
            )
            self.assertIn(
                "actual cash resolution is unconfirmed",
                unresolved["rows"][1]["cells"][-1],
            )

    def test_overdue_queue_uses_the_accepted_balance_and_contractual_maturity(self):
        from dateutil.relativedelta import relativedelta
        from apps.tenant_apps.loans.selectors.counter_work import (
            get_workspace_counter_work,
        )
        from apps.tenancy.testing import set_workspace_trial_end
        from .test_statutory_notices import on_day

        self.start_active_trial()
        set_workspace_trial_end(
            self.tenant, ends_at=native.timezone.now() + timedelta(days=365)
        )
        loan = originate_current_state_loan(self.command(), actor=self.actor)
        record_current_state_payment(
            loan.pk,
            actor=self.actor,
            payment_date=self.today,
            principal_paid=100,
            expected_revision=loan.current_balance.revision,
            recognize_interest=False,
        )
        maturity = self.today + relativedelta(months=loan.tenure_months)
        client = self.make_workspace_client()
        client.force_login(self.actor)
        detail = client.get(
            reverse(
                "workspace_loans:current_state_detail", args=[self.tenant.slug, loan.pk]
            )
        )
        self.assertContains(detail, 'value="second_reminder"', count=1)
        from apps.tenant_apps.loans.selectors.borrower_maturity import (
            borrower_maturities,
            summarize,
        )

        for day, expected in (
            (maturity - timedelta(days=1), None),
            (maturity, "due"),
            (maturity + timedelta(days=1), "overdue"),
        ):
            with self.subTest(day=day):
                with patch("django.utils.timezone.localdate", return_value=day):
                    with self.assertNumQueries(1):
                        entry = borrower_maturities(self.tenant.pk, [loan.borrower_id])[
                            loan.borrower_id
                        ]
                    self.assertEqual(entry, summarize([loan])[loan.borrower_id])
                    self.assertEqual(entry.overdue, int(expected == "overdue"))
                    self.assertEqual(entry.unknown, 0)
                    self.assertEqual(entry.longest, max(0, (day - maturity).days))
                queues = get_workspace_counter_work(
                    workspace=self.tenant, as_of_date=day
                )["queues"]
                matches = [
                    (key, row)
                    for key, queue in queues.items()
                    for row in queue["rows"]
                    if row["loan"].pk == loan.pk
                ]
                self.assertEqual(
                    [key for key, _ in matches], [expected] if expected else []
                )
                if expected:
                    self.assertEqual(matches[0][1]["amount"], 400)
                    self.assertEqual(matches[0][1]["date"], maturity)
                with on_day(day):
                    client = self.make_workspace_client()
                    client.force_login(self.actor)
                    directory = client.get(
                        reverse("workspace_slug_loan_list", args=[self.tenant.slug]),
                        {"q": loan.loan_number, "performance": "overdue"},
                    )
                    self.assertEqual(
                        [row["loan"].pk for row in directory.context["directory_rows"]],
                        [loan.pk] if expected == "overdue" else [],
                    )
                    if expected == "overdue":
                        self.assertContains(directory, "Print second reminders")
                    preview = client.post(
                        reverse(
                            "workspace_loans:pawn_loan_selected_action",
                            args=[self.tenant.slug],
                        ),
                        {"action": "second_reminder", "loans": [loan.pk]},
                    )
                    self.assertContains(preview, "Second reminder preview")
                    self.assertContains(preview, loan.loan_number)
                    self.assertEqual(preview.context["pages"][0]["balance"], 400)
        with on_day(maturity + timedelta(days=1)):
            client = self.make_workspace_client()
            client.force_login(self.actor)
            page = client.get(
                reverse("workspace_loans:overdue_payments", args=[self.tenant.slug])
            )
            self.assertContains(page, loan.loan_number)
            self.assertContains(page, "Recorded balance at maturity")

    def test_dashboard_live_debt_coverage_and_worklists_do_not_need_refresh(self):
        from apps.tenant_apps.loans.domain.monthly_contract import add_calendar_months
        from apps.tenant_apps.loans.selectors.dashboard_health import (
            get_dashboard_risk_context,
        )
        from apps.tenant_apps.rates.models import Rate
        from .test_statutory_notices import on_day

        self.start_active_trial()
        loan = originate_current_state_loan(
            self.command(), actor=self.actor, initial_interest=15, initial_fees=20
        )

        def read(work):
            return get_dashboard_risk_context(workspace=self.tenant, work=work)

        before = read("assessment")
        totals = before["dashboard_health"]
        self.assertEqual(totals["live_count"], 1)
        self.assertEqual(totals["economic_exposure"], 535)
        self.assertEqual(totals["projected_interest"], 0)
        self.assertEqual(totals["collateral_value"], 3000)
        self.assertEqual(totals["transaction_unknown_count"], 1)
        self.assertFalse(totals["transactions_complete"])
        self.assertEqual([row.pk for row in before["risk_page"]], [self.loan.pk])
        self.assertFalse(LoanRiskSnapshot.objects.filter(loan=loan).exists())

        legacy = refresh_loan_risk_snapshot(self.loan.pk, as_of_date=self.today)
        current = refresh_loan_risk_snapshot(loan.pk, as_of_date=self.today)
        mixed = read("transactions")
        expected = legacy.exposure + current.exposure
        self.assertEqual(mixed["dashboard_health"]["economic_exposure"], expected)
        self.assertEqual(
            mixed["dashboard_health"]["collateral_value"],
            legacy.collateral_value + current.collateral_value,
        )
        self.assertEqual(
            mixed["dashboard_health"]["oldest_assessed_at"], legacy.assessed_at
        )
        registers = mixed["risk_summary"]["by_register"]
        self.assertEqual(len(registers), 1)
        self.assertEqual(
            (registers[0]["exposure"], registers[0]["count"]), (expected, 2)
        )
        self.assertIn(loan.pk, [row.pk for row in mixed["risk_page"]])

        Rate.objects.create(rate_source=self.source, buying_rate=500, selling_rate=520)
        short = read("shortfall")
        self.assertEqual(short["dashboard_health"]["full_shortfall"], 35)
        self.assertEqual([row.pk for row in short["risk_page"]], [loan.pk])
        self.assertIn(loan.pk, [row.pk for row in read("measured")["risk_page"]])
        record_current_state_payment(
            loan.pk,
            actor=self.actor,
            payment_date=self.today,
            principal_paid=100,
            expected_revision=loan.current_balance.revision,
        )
        self.assertEqual(read("shortfall")["risk_page"].paginator.count, 0)
        self.assertEqual(
            get_business_overview(workspace=self.tenant)["health"][
                "undercovered_count"
            ],
            0,
        )

        maturity = add_calendar_months(loan.loan_date, loan.tenure_months)
        for dpd, work, field in (
            (1, "dpd1", "dpd_1_29"),
            (30, "dpd30", "dpd_30_59"),
            (60, "dpd60", "dpd_60_89"),
            (90, "dpd90", "dpd_90_plus"),
        ):
            with self.subTest(dpd=dpd), on_day(maturity + timedelta(days=dpd)):
                data = read(work)
                totals = data["dashboard_health"]
                self.assertEqual(totals[field], 1)
                self.assertEqual(totals["economic_exposure"], 435)
                self.assertEqual(totals["stale_count"], 1)
                self.assertEqual(totals["unknown_coverage_count"], 1)
                self.assertIsNone(totals["collateral_value"])
                self.assertEqual(
                    [(row.pk, row.dashboard_dpd) for row in data["risk_page"]],
                    [(loan.pk, dpd)],
                )
                self.assertEqual(
                    [row.pk for row in read("evidence")["risk_page"]], [loan.pk]
                )
        current.refresh_from_db()
        self.assertEqual(current.exposure, 535)
        PawnLoanCurrentBalance.objects.filter(loan=loan).update(
            interest_review_required=True
        )
        disputed = read("assessment")
        self.assertIn(loan.pk, [row.pk for row in disputed["risk_page"]])
        self.assertEqual(disputed["dashboard_health"]["live_count"], 0)

    def test_counter_tabs_only_prepare_visible_sections_and_keep_validation(self):
        self.start_active_trial()
        client = self.make_workspace_client()
        client.force_login(self.actor)
        loan = originate_current_state_loan(self.command(), actor=self.actor)
        url = reverse(
            "workspace_loans:current_state_detail", args=[self.tenant.slug, loan.pk]
        )
        view = "apps.tenant_apps.loans.web.current_state_actions"
        with (
            patch(f"{view}._recent_changes", side_effect=AssertionError),
            patch(f"{view}.CurrentStateClosureForm", side_effect=AssertionError),
        ):
            overview = client.get(url, {"tab": "unknown"})
            self.assertContains(overview, "Live calculation")
            self.assertContains(overview, "tab=payments")
            self.assertContains(overview, "tab=documents")
            self.assertNotContains(overview, 'id="payment-action"')
            self.assertNotContains(overview, 'id="change-history"')
            self.assertNotContains(overview, 'id="collateral-gallery"')

        with (
            patch(f"{view}.current_detail_monitoring", side_effect=AssertionError),
            patch(f"{view}.party_identification", side_effect=AssertionError),
        ):
            for tab, marker in (
                ("documents", "change-history"),
                ("collateral", "collateral-gallery"),
                ("payments", "payment-action"),
            ):
                with self.subTest(tab=tab):
                    page = client.get(url, {"tab": tab})
                    self.assertContains(page, f'id="{marker}"')
                    self.assertNotContains(page, 'id="monitoring-heading"')
            payoff = client.get(url, {"payoff_date": self.today.isoformat()})
            self.assertEqual(payoff.context["active_tab"], "payments")
            self.assertContains(payoff, 'href="?tab=overview"')
            invalid = client.post(url + "?tab=documents", {"action": "close"})
            self.assertContains(invalid, "This field is required.")
            self.assertEqual(invalid.context["active_tab"], "payments")
            self.assertFalse(loan.releases.exists())

    def test_counter_detail_reads_live_coverage_without_refresh(self):
        from apps.tenant_apps.rates.models import Rate
        from apps.tenant_apps.loans.selectors.live_risk import current_detail_monitoring

        self.start_active_trial()
        client = self.make_workspace_client()
        client.force_login(self.actor)
        loan = originate_current_state_loan(self.command(), actor=self.actor)
        url = reverse(
            "workspace_loans:current_state_detail", args=[self.tenant.slug, loan.pk]
        )
        first = client.get(url)
        self.assertContains(first, "Live calculation")
        self.assertEqual(first.context["risk_value"], 3000)
        self.assertFalse(LoanRiskSnapshot.objects.filter(loan=loan).exists())
        original = refresh_loan_risk_snapshot(loan.pk, as_of_date=self.today)
        self.assertEqual(
            original.assessment_fingerprint, first.context["risk"].fingerprint
        )
        with self.assertRaises(ValueError):
            current_detail_monitoring(
                self.loan, loan.current_balance, today=self.today, blocked_ids=set()
            )
        Rate.objects.create(rate_source=self.source, buying_rate=400, selling_rate=450)
        changed = client.get(url)
        self.assertContains(changed, "Last assessed")
        self.assertContains(changed, "CRITICAL")
        self.assertEqual(changed.context["risk_ratio"], Decimal("1.25"))
        balance = PawnLoanCurrentBalance.objects.get(loan=loan)
        balance.revision -= 1
        outdated = current_detail_monitoring(
            loan, balance, today=self.today, blocked_ids=set()
        )
        self.assertFalse(outdated["risk_is_current"])
        PawnCollateralItem.objects.filter(loan=loan).update(
            custody_state="WITH_CUSTOMER"
        )
        blocked = client.get(url)
        self.assertFalse(blocked.context["risk_coverage_usable"])
        self.assertIn("VALUATION_UNKNOWN", blocked.context["risk"].flags)
        PawnLoanCurrentBalance.objects.filter(loan=loan).update(
            interest_review_required=True
        )
        disputed = client.get(url)
        self.assertContains(disputed, "Live risk unavailable")
        self.assertFalse(disputed.context["risk_financial_usable"])
        self.assertIsNone(disputed.context["risk_ratio"])
        original.refresh_from_db()
        self.assertEqual(original.collateral_value, 3000)

    def test_detail_appraisal_still_requires_complete_current_evidence(self):
        from .test_monitoring_valuation_basis import MonitoringValuationTests
        from apps.tenant_apps.loans.services.monitoring_policies import (
            create_loan_monitoring_policy,
        )

        self.start_active_trial()
        client = self.make_workspace_client()
        client.force_login(self.actor)
        loan = originate_current_state_loan(self.command(), actor=self.actor)
        create_loan_monitoring_policy(
            workspace=self.tenant,
            actor=self.actor,
            **MonitoringValuationTests.data(self, valuation_basis="LATEST_APPRAISAL"),
        )
        detail_url = reverse(
            "workspace_loans:current_state_detail", args=[self.tenant.slug, loan.pk]
        )
        self.assertContains(client.get(detail_url), "Not yet assessed.")
        from apps.tenant_apps.loans.selectors.risk_portfolio import SNAPSHOT_CONTRACT

        snapshot = LoanRiskSnapshot.objects.create(
            workspace=self.tenant,
            loan=loan,
            status="CURRENT",
            as_of_date=self.today,
            days_past_due=3,
            collateral_value=1000,
            exposure=500,
            ltv_ratio=Decimal("0.5"),
            assessment_fingerprint="preview-fixture",
            source_provenance={"calculation_contract": SNAPSHOT_CONTRACT},
        )
        outdated = client.get(detail_url)
        self.assertFalse(outdated.context["risk_is_current"])
        inputs = outdated.context["monitoring_inputs"]
        snapshot.source_provenance["valuation"] = {
            "monitoring_policy_id": inputs.policy.pk,
            "method": inputs.method.value,
        }
        snapshot.source_provenance["financial"] = {
            "recorded_total_due": "500",
            "projected_interest": "0",
            "integrity_findings": [],
            "calculation_status": "SUPPORTED",
        }
        snapshot.source_provenance["coverage"] = {
            "exposure": "500",
            "shortfall": "0",
            "blockers": [],
            "status": "WITHIN_LIMIT",
        }
        snapshot.save(update_fields=["source_provenance"])
        monitored = client.get(detail_url)
        self.assertContains(monitored, "Days overdue")
        self.assertContains(monitored, "50")
        self.assertTrue(monitored.context["risk_coverage_usable"])
        from apps.tenant_apps.loans.selectors.live_risk import current_detail_monitoring

        hold = current_detail_monitoring(
            loan,
            loan.current_balance,
            today=self.today,
            blocked_ids={loan.collateral_items.get().pk},
        )
        self.assertFalse(hold["risk_is_current"])
        snapshot.source_provenance["financial"]["calculation_status"] = None
        snapshot.save(update_fields=["source_provenance"])
        unsupported = client.get(detail_url)
        self.assertTrue(unsupported.context["risk_is_current"])
        self.assertFalse(unsupported.context["risk_financial_usable"])
        self.assertFalse(unsupported.context["risk_coverage_usable"])
        self.assertContains(unsupported, "lacks usable financial evidence")
        LoanRiskSnapshot.objects.filter(pk=snapshot.pk).update(status="STALE")
        stale = client.get(detail_url)
        self.assertContains(stale, "No current assessment")
        self.assertFalse(stale.context["risk_is_current"])
        self.assertContains(stale, "Days overdue")
        self.assertContains(stale, "Unavailable")

    def test_dashboard_policy_switch_requires_saved_appraisal_evidence(self):
        from .test_monitoring_valuation_basis import MonitoringValuationTests
        from apps.tenant_apps.loans.services.monitoring_policies import (
            create_loan_monitoring_policy,
        )
        from apps.tenant_apps.loans.selectors.dashboard_health import (
            get_dashboard_risk_context,
        )

        self.start_active_trial()
        loan = originate_current_state_loan(self.command(), actor=self.actor)
        original = refresh_loan_risk_snapshot(loan.pk, as_of_date=self.today)
        self.assertEqual(original.collateral_value, 3000)
        self.policy = create_loan_monitoring_policy(
            workspace=self.tenant,
            actor=self.actor,
            **MonitoringValuationTests.data(self, valuation_basis="LATEST_APPRAISAL"),
        )
        client = self.make_workspace_client()
        client.force_login(self.actor)
        url = reverse(
            "workspace_loans:current_state_detail", args=[self.tenant.slug, loan.pk]
        )
        self.assertContains(client.get(url), "No current assessment")
        pending = get_dashboard_risk_context(workspace=self.tenant, work="assessment")
        self.assertEqual(pending["dashboard_health"]["live_count"], 0)
        self.assertIsNone(pending["dashboard_health"]["economic_exposure"])
        self.assertIn(loan.pk, [row.pk for row in pending["risk_page"]])
        refreshed = refresh_loan_risk_snapshot(loan.pk, as_of_date=self.today)
        detail = client.get(url)
        self.assertNotContains(detail, "Live calculation")
        self.assertTrue(detail.context["risk_is_current"])
        self.assertEqual(detail.context["risk"], refreshed)
        context = get_dashboard_risk_context(workspace=self.tenant, work="transactions")
        health = context["dashboard_health"]
        self.assertEqual(health["live_count"], 0)
        self.assertEqual(health["current_count"], 1)
        self.assertEqual(health["economic_exposure"], refreshed.exposure)
        self.assertEqual(health["collateral_value"], refreshed.collateral_value)
        self.assertEqual(context["risk_summary"]["by_register"][0]["count"], 1)
        self.assertEqual([row.pk for row in context["risk_page"]], [loan.pk])

    def test_owner_coverage_and_exports_use_live_amounts_with_explicit_unknowns(self):
        from apps.tenant_apps.loans.selectors.owner_reports import get_owner_report
        from apps.tenant_apps.loans.web.reports import _owner_dataset
        from apps.tenant_apps.loans.services.report_exports import render_report_dataset
        from apps.tenant_apps.rates.models import Rate

        self.start_active_trial()
        loan = originate_current_state_loan(
            self.command(), actor=self.actor, initial_interest=15, initial_fees=20
        )

        def report(**kwargs):
            return get_owner_report(
                section="collateral_exposure", as_of_date=self.today, **kwargs
            )

        def cells():
            return report(query=loan.loan_number)["rows"][0]["cells"]

        first = cells()
        self.assertEqual(first[2:6], (535, 3000, Decimal("17.833333"), 0))
        self.assertEqual(first[7], "Live")
        self.assertFalse(LoanRiskSnapshot.objects.filter(loan=loan).exists())
        before = refresh_loan_risk_snapshot(loan.pk, as_of_date=self.today)
        Rate.objects.create(rate_source=self.source, buying_rate=400, selling_rate=450)
        legacy = refresh_loan_risk_snapshot(self.loan.pk, as_of_date=self.today)
        screen = report()
        exported = report(export=True)
        self.assertEqual(exported["rows"], screen["rows"])
        mixed = {r["loan_id"]: r["cells"] for r in exported["rows"]}
        self.assertEqual(mixed[self.loan.pk][7], legacy.assessed_at)
        self.assertEqual(mixed[loan.pk][2:6], (535, 400, Decimal("133.75"), 135))
        self.assertIn("Ltv critical", mixed[loan.pk][8])
        self.assertEqual(mixed[loan.pk][9], "Provisional / unknown activity")
        data = _owner_dataset("collateral_exposure", exported, self.today)
        self.assertEqual(data.rows[1][2:6], mixed[loan.pk][2:6])
        for kind in ("csv", "xlsx", "pdf"):
            content, _ = render_report_dataset(data, kind)
            self.assertTrue(content)
        PawnCollateralItem.objects.filter(loan=loan).update(
            custody_state="WITH_CUSTOMER"
        )
        blocked = cells()
        self.assertEqual(blocked[2:6], (535, None, None, None))
        self.assertIn("Valuation unknown", blocked[8])
        PawnLoanCurrentBalance.objects.filter(loan=loan).update(
            interest_review_required=True
        )
        self.assertEqual(cells()[2:6], (None,) * 4)
        before.refresh_from_db()
        self.assertEqual(before.collateral_value, 3000)

    def test_live_metal_batch_is_bounded_and_preserves_unknowns(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        from apps.tenant_apps.loans.selectors.live_risk import live_risk

        self.start_active_trial()
        command = self.command()
        loans = [
            originate_current_state_loan(command, actor=self.actor) for _ in range(4)
        ]
        ids = [loan.pk for loan in loans]
        with CaptureQueriesContext(connection) as single:
            live_risk(ids[:1])
        with CaptureQueriesContext(connection) as batch:
            readings, errors = live_risk(ids + [self.loan.pk])
        self.assertEqual(len(single), len(batch))
        self.assertLessEqual(len(batch), 8)
        self.assertEqual(set(readings), set(ids))
        self.assertFalse(errors)
        self.assertFalse(LoanRiskSnapshot.objects.filter(loan_id__in=ids).exists())
        shocks, _ = live_risk(ids, trial_rates={"GOLD": Decimal("2400")})
        self.assertEqual(
            shocks[ids[0]].collateral.eligible_collateral_value, Decimal("2400")
        )
        self.assertEqual(
            readings[ids[0]].collateral.eligible_collateral_value, Decimal("3000")
        )
        with self.assertRaises(ValueError):
            live_risk(ids, trial_rates={"GOLD": Decimal("NaN")})
        PawnLoanCurrentBalance.objects.filter(loan_id=ids[0]).update(
            interest_review_required=True
        )
        PawnCollateralItem.objects.filter(loan_id=ids[1]).update(
            custody_state="WITH_CUSTOMER"
        )
        readings, errors = live_risk(ids)
        self.assertEqual(errors[ids[0]], "INTEREST_REVIEW_REQUIRED")
        self.assertNotIn(ids[0], readings)
        from apps.tenant_apps.loans.selectors.rate_impact import get_live_rate_impact

        impact = get_live_rate_impact(trial_rates={})
        from apps.tenant_apps.loans.selectors.directory_metrics import (
            directory_ltvs,
            borrower_ranking,
        )

        ratios = directory_ltvs(
            PawnLoan.objects.filter(pk__in=ids),
            workspace_id=self.tenant.pk,
            today=self.today,
        )
        self.assertIsNone(ratios[ids[0]][1])
        self.assertIsNone(ratios[ids[1]][1])
        self.assertEqual(ratios[ids[2]][1], Decimal("0.16666667"))
        borrower = loans[0].borrower
        ranked = borrower_ranking(
            type(borrower).objects.filter(pk=borrower.pk),
            workspace_id=self.tenant.pk,
            key="ltv",
        )
        self.assertEqual(ranked[borrower.pk], (4, None))
        from apps.tenant_apps.loans.selectors.borrower_maturity import (
            borrower_maturities,
        )

        with self.assertNumQueries(1):
            summary = borrower_maturities(self.tenant.pk, [borrower.pk])[borrower.pk]
        self.assertEqual((summary.active, summary.unknown), (4, 1))
        with self.assertRaises(ValueError):
            directory_ltvs(
                PawnLoan.objects.all(),
                workspace_id=self.tenant.pk + 1,
                today=self.today,
            )
        self.assertEqual(impact.interest_review_count, 1)
        self.assertNotIn(ids[0], [row.loan_id for row in impact.rows])
        self.assertEqual(impact.known_due, Decimal("1500"))
        self.assertIsNone(readings[ids[1]].collateral.ltv.ltv_ratio)
        self.assertIn("VALUATION_UNKNOWN", readings[ids[1]].assessment.flags)

    def test_saved_monitoring_reuses_metal_value_with_new_balance_until_evidence_changes(
        self,
    ):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        from django.utils import timezone

        from apps.tenant_apps.loans.services import risk_snapshots
        from apps.tenant_apps.rates.models import Rate

        self.start_active_trial()
        loan = originate_current_state_loan(self.command(), actor=self.actor)
        previous = refresh_loan_risk_snapshot(loan.pk, as_of_date=self.today)
        self.assertEqual(previous.collateral_value, Decimal("3000"))
        self.assertIn("valuation_source", previous.source_provenance)

        from apps.tenant_apps.loans.selectors.live_risk import live_risk

        def compare(snapshot):
            from apps.tenant_apps.loans.selectors.directory_metrics import (
                directory_ltvs,
            )
            from decimal import ROUND_HALF_UP

            ratios = directory_ltvs(
                PawnLoan.objects.filter(pk=loan.pk),
                workspace_id=self.tenant.pk,
                today=timezone.localdate(),
            )
            ratio = snapshot.ltv_ratio
            self.assertEqual(
                ratios[loan.pk],
                (
                    loan.borrower_id,
                    (
                        ratio.quantize(Decimal("0.00000001"), rounding=ROUND_HALF_UP)
                        if ratio is not None
                        else None
                    ),
                ),
            )
            rows, errors = live_risk([loan.pk])
            self.assertFalse(errors)
            result = rows[loan.pk]
            self.assertEqual(result.exposure, snapshot.exposure)
            self.assertEqual(result.days_past_due, snapshot.days_past_due)
            self.assertEqual(
                result.collateral.eligible_collateral_value, snapshot.collateral_value
            )
            self.assertEqual(result.collateral.ltv.ltv_ratio, snapshot.ltv_ratio)
            self.assertEqual(
                result.assessment.fingerprint, snapshot.assessment_fingerprint
            )
            self.assertEqual(result.assessment.severity, snapshot.severity)
            self.assertEqual(
                result.assessment.performance_class, snapshot.performance_class
            )
            self.assertEqual(result.assessment.action_hint, snapshot.action_hint)

        compare(previous)
        now = (timezone.localtime() + timedelta(days=1)).replace(
            hour=9, minute=0, second=0, microsecond=0
        )
        with (
            patch("django.utils.timezone.now", return_value=now),
            patch.object(
                risk_snapshots,
                "get_pawn_loan_collateral_valuation",
                wraps=risk_snapshots.get_pawn_loan_collateral_valuation,
            ) as revalue,
        ):
            day = timezone.localdate()
            record_current_state_payment(
                loan.pk,
                actor=self.actor,
                payment_date=day,
                principal_paid=100,
                expected_revision=loan.current_balance.revision,
            )
            with CaptureQueriesContext(connection) as reuse_queries:
                refreshed = refresh_loan_risk_snapshot(loan.pk, as_of_date=day)
            compare(refreshed)
            revalue.assert_not_called()
            self.assertEqual(refreshed.as_of_date, day)
            self.assertEqual(refreshed.collateral_value, previous.collateral_value)
            self.assertNotEqual(refreshed.exposure, previous.exposure)
            self.assertEqual(
                refreshed.source_provenance["evidence"],
                previous.source_provenance["evidence"],
            )
            with (
                patch.object(
                    risk_snapshots, "reusable_metal_valuation", return_value=None
                ),
                CaptureQueriesContext(connection) as full_queries,
            ):
                recalculated = refresh_loan_risk_snapshot(loan.pk, as_of_date=day)
            self.assertLess(len(reuse_queries), len(full_queries))
            self.assertEqual(
                refreshed.assessment_fingerprint, recalculated.assessment_fingerprint
            )
            self.assertEqual(
                refreshed.source_provenance, recalculated.source_provenance
            )
            revalue.reset_mock()
            quote = Rate.objects.create(
                rate_source=self.source,
                buying_rate=2500,
                selling_rate=2600,
            )
            repriced = refresh_loan_risk_snapshot(loan.pk, as_of_date=day)
            compare(repriced)
            revalue.assert_called_once()
            self.assertEqual(repriced.collateral_value, Decimal("2500"))
            self.assertEqual(
                repriced.source_provenance["valuation_rate_ids"], [quote.pk]
            )

            next_at = now + timedelta(hours=1)
            with patch(
                "django.utils.timezone.now", return_value=now - timedelta(minutes=1)
            ):
                scheduled = Rate.objects.create(
                    rate_source=self.source,
                    buying_rate=2200,
                    selling_rate=2300,
                    effective_at=next_at,
                )
            before_change = refresh_loan_risk_snapshot(loan.pk, as_of_date=day)
            self.assertEqual(before_change.collateral_value, Decimal("2500"))
            self.assertEqual(before_change.refresh_due_at, next_at)

        with patch("django.utils.timezone.now", return_value=next_at):
            changed = refresh_loan_risk_snapshot(loan.pk, as_of_date=day)
            compare(changed)
            self.assertEqual(changed.collateral_value, Decimal("2200"))
            self.assertEqual(
                changed.source_provenance["valuation_rate_ids"], [scheduled.pk]
            )
            PawnCollateralItem.objects.filter(loan=loan).update(
                net_weight=Decimal("0.5")
            )
            corrected = refresh_loan_risk_snapshot(loan.pk, as_of_date=day)
            compare(corrected)
            self.assertEqual(corrected.collateral_value, Decimal("1100"))

        then = now + timedelta(days=self.policy.rate_freshness_days + 1)
        with patch("django.utils.timezone.now", return_value=then):
            expired = refresh_loan_risk_snapshot(
                loan.pk, as_of_date=timezone.localdate()
            )
            compare(expired)
        self.assertIsNone(expired.collateral_value)
        self.assertIn("STALE_RATE", expired.source_provenance["coverage"]["blockers"])

    def test_f15_period_yield_uses_daily_closes_and_actual_interest(self):
        from dataclasses import replace
        from apps.tenant_apps.loans.selectors.owner_reports import get_owner_report
        from .test_statutory_notices import on_day

        command = self.command()
        amount = Decimal(100000)
        item = replace(
            command.collateral[0],
            allocated_principal=amount,
            latest_appraised_value=amount * 2,
        )
        loan = originate_current_state_loan(
            replace(
                command,
                product_version_id=None,
                principal_amount=amount,
                collateral=(item,),
            ),
            actor=self.actor,
            initial_interest=1000,
        )

        def metrics(first, last):
            report = get_owner_report(
                section="cash_daybook",
                start_date=first,
                as_of_date=last,
                query=loan.loan_number,
            )
            figures = {label: value for label, value, _ in report["details"]}
            return (
                figures["Average daily closing principal (INR)"],
                figures["Period interest yield (%)"],
            )

        self.assertEqual(metrics(self.today, self.today), (100000, 0))
        second = self.today + timedelta(days=1)
        third = second + timedelta(days=1)
        with on_day(second):
            record_current_state_payment(
                loan.pk,
                actor=self.actor,
                payment_date=second,
                interest_paid=1000,
                expected_revision=1,
                recognize_interest=False,
            )
            self.assertEqual(metrics(self.today, second), (100000, 1))
        with on_day(third):
            record_current_state_payment(
                loan.pk,
                actor=self.actor,
                payment_date=third,
                principal_paid=100000,
                expected_revision=2,
                recognize_interest=False,
            )
            self.assertEqual(metrics(second, third), (50000, 2))
            self.assertEqual(metrics(third, third), (None, None))
            self.assertEqual(metrics(self.today, second), (100000, 1))

    def test_f04_daily_principal_cash_and_paid_packet_reconcile(self):
        from dataclasses import replace
        from apps.tenant_apps.loans.selectors.owner_reports import (
            get_current_counter_cash,
        )
        from .test_statutory_notices import on_day

        def issue(amount, day, interest=0):
            command = self.command()
            item = replace(
                command.collateral[0],
                allocated_principal=Decimal(amount),
                latest_appraised_value=Decimal(amount) * 2,
            )
            return originate_current_state_loan(
                replace(
                    command,
                    loan_date=day,
                    principal_amount=Decimal(amount),
                    product_version_id=None,
                    collateral=(item,),
                ),
                actor=self.actor,
                initial_interest=interest,
            )

        held = issue(20000, self.today, 1200)
        other = issue(60000, self.today)
        day = self.today + timedelta(days=1)
        with on_day(day):
            new = issue(30000, day)
            record_current_state_payment(
                held.pk,
                actor=self.actor,
                payment_date=day,
                principal_paid=20000,
                interest_paid=1200,
                expected_revision=1,
                recognize_interest=False,
            )
            loans = PawnLoan.objects.filter(pk__in=[held.pk, other.pk, new.pk])
            cash = get_current_counter_cash(loans=loans, start=day, end=day)
            self.assertEqual(cash["new_loan_cash"], 30000)
            receipts = cash["receipts"]
            self.assertEqual(
                (receipts["principal"], receipts["interest"]), (20000, 1200)
            )
            self.assertEqual(
                receipts["principal"] + receipts["interest"] - cash["new_loan_cash"],
                -8800,
            )
            self.assertEqual(
                sum(loan.current_balance.principal_outstanding for loan in loans), 90000
            )
            self.assertEqual(held.collateral_items.get().custody_state, "IN_VAULT")

    def test_f15_highest_ltv_can_be_last_of_5000_before_pagination(self):
        from dataclasses import replace
        from uuid import uuid4
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        from apps.tenant_apps.loans.selectors.rate_impact import get_live_rate_impact

        source = originate_current_state_loan(
            replace(self.command(), product_version_id=None), actor=self.actor
        )
        item = source.collateral_items.get()
        balance = source.current_balance

        def clone(row, **changes):
            return type(row)(
                **(
                    dict(
                        (field.attname, getattr(row, field.attname))
                        for field in row._meta.concrete_fields
                        if not field.primary_key
                    )
                    | changes
                )
            )

        loans = PawnLoan.objects.bulk_create(
            [clone(source, loan_number=f"F15-{number}") for number in range(1, 5000)],
            batch_size=250,
        )
        PawnCollateralItem.objects.bulk_create(
            [clone(item, loan_id=loan.pk, public_id=uuid4()) for loan in loans],
            batch_size=250,
        )
        PawnLoanCurrentBalance.objects.bulk_create(
            [clone(balance, loan_id=loan.pk) for loan in loans], batch_size=250
        )
        PawnCollateralItem.objects.filter(loan=loans[-1]).update(
            net_weight=Decimal("0.2")
        )
        with CaptureQueriesContext(connection) as queries:
            report = get_live_rate_impact(trial_rates={})
        self.assertEqual(len(report.rows), 5000)
        self.assertEqual(report.rows[0].loan_id, loans[-1].pk)
        self.assertLessEqual(len(queries), 5)
        from apps.tenant_apps.loans.filters import PawnLoanFilter
        from apps.tenant_apps.loans.selectors.directory import loan_directory_page

        loan_filter = PawnLoanFilter(
            {"state": "ACTIVE", "sort": "ltv_desc"},
            queryset=PawnLoan.objects.filter(workspace=self.tenant),
            workspace=self.tenant,
        )
        with CaptureQueriesContext(connection) as queries:
            page, _ = loan_directory_page(
                workspace_id=self.tenant.pk, loan_filter=loan_filter, page=1
            )
        self.assertEqual(len(page.object_list), 25)
        self.assertEqual(page.object_list[0]["loan"].pk, loans[-1].pk)
        self.assertEqual(page.object_list[0]["metric"], Decimal("0.83333333"))
        self.assertLess(len(queries), 25)

    def test_directory_ltv_reads_whole_loan_before_paging_and_export(self):
        from io import BytesIO
        from openpyxl import load_workbook
        from apps.tenant_apps.loans.selectors.directory_metrics import (
            borrower_ranking,
            directory_ltvs,
        )
        from apps.tenant_apps.loans.selectors import rate_impact
        from apps.tenant_apps.rates.models import Rate

        self.start_active_trial()
        command = self.command()
        first = originate_current_state_loan(command, actor=self.actor)
        second = originate_current_state_loan(
            command, actor=self.actor, initial_fees=40
        )
        borrower = first.borrower
        loans = PawnLoan.objects.filter(borrower=borrower)
        parties = type(borrower).objects.filter(pk=borrower.pk)

        def highest():
            return borrower_ranking(parties, workspace_id=self.tenant.pk, key="ltv")[
                borrower.pk
            ]

        client = self.make_workspace_client()
        client.force_login(self.actor)
        url = reverse("workspace_slug_loan_list", args=[self.tenant.slug])
        query = {"borrower": borrower.pk, "sort": "ltv_desc"}

        def order():
            rows = client.get(url, query).context["directory_rows"]
            return [
                (row["loan"].pk, row["metric"], row["directory_ltv"]) for row in rows
            ]

        self.assertEqual(highest(), (2, Decimal("0.18")))
        self.assertEqual(order()[0], (second.pk, Decimal("0.18"), Decimal("0.18")))
        self.assertFalse(LoanRiskSnapshot.objects.filter(loan__in=loans).exists())
        refresh_loan_risk_snapshot(second.pk, as_of_date=self.today)
        record_current_state_payment(
            second.pk,
            actor=self.actor,
            payment_date=self.today,
            principal_paid=100,
            expected_revision=1,
        )
        second.current_balance.refresh_from_db()
        self.assertEqual(second.current_balance.interest_outstanding, 10)
        self.assertEqual(second.current_balance.total_due, 450)
        Rate.objects.create(
            rate_source=self.source, buying_rate=2000, selling_rate=2100
        )
        self.assertEqual(
            order(),
            [
                (first.pk, Decimal("0.25"), Decimal("0.25")),
                (second.pk, Decimal("0.225"), Decimal("0.225")),
            ],
        )
        self.assertEqual(highest(), (2, Decimal("0.25")))
        response = client.get(url, dict(query, export="xlsx"))
        sheet = load_workbook(BytesIO(response.content))["Loans"]
        self.assertEqual(
            [(r[1], r[-1]) for r in list(sheet.values)[1:]],
            [(first.loan_number, 25), (second.loan_number, 22.5)],
        )

        # A new price committed between the statement and recheck forces a retry.
        original = rate_impact.get_current_workspace_quotes
        calls = []

        def change_once(*, as_of):
            calls.append(as_of)
            if len(calls) == 2:
                Rate.objects.create(
                    rate_source=self.source,
                    buying_rate=2500,
                    selling_rate=2600,
                    effective_at=as_of,
                )
            return original(as_of=as_of)

        with patch.object(
            rate_impact, "get_current_workspace_quotes", side_effect=change_once
        ):
            self.assertEqual(highest(), (2, Decimal("0.2")))
        self.assertEqual(len(calls), 4)
        with patch.object(
            rate_impact,
            "get_current_workspace_quotes",
            side_effect=[original(), {}, original(), {}],
        ):
            self.assertEqual(highest(), (2, None))
        # Partial evidence must not turn the remaining loan into a complete ranking.
        PawnCollateralItem.objects.filter(loan=first).update(metal="SILVER")
        self.assertEqual(highest(), (2, None))
        self.assertEqual(order()[-1], (first.pk, None, None))
        current = directory_ltvs(loans, workspace_id=self.tenant.pk, today=self.today)
        self.assertIsNone(current[first.pk][1])

    def test_missing_security_retains_both_debts_until_explicit_resolution(self):
        from apps.tenant_apps.loans.selectors.rate_impact import get_live_rate_impact
        from apps.tenant_apps.loans.services import physical_verification as vault

        loans = [
            originate_current_state_loan(
                self.command(), actor=self.actor, initial_interest=20
            )
            for _ in range(2)
        ]
        missing, held = loans
        item = missing.collateral_items.get()
        baseline = get_live_rate_impact(trial_rates={})
        self.assertEqual(
            {row.loan_id for row in baseline.rows}, {loan.pk for loan in loans}
        )
        self.assertEqual(sum(row.exposure for row in baseline.rows), 1040)
        session = vault.start_physical_verification(actor=self.actor)
        for expected in session.expectations.all():
            absent = expected.collateral_item_id == item.pk
            observation = vault.record_physical_verification_observation(
                session.pk,
                collateral_item_id=expected.collateral_item_id,
                classification="MISSING" if absent else "FOUND",
                actor=self.actor,
            )
            if absent:
                discrepancy = observation
        vault.complete_physical_verification(session.pk, actor=self.actor)
        vault.start_physical_verification(actor=self.actor)
        impact = get_live_rate_impact(trial_rates={"GOLD": Decimal("625")})
        self.assertEqual([row.loan_id for row in impact.rows], [held.pk])
        self.assertEqual(impact.known_due, baseline.known_due)
        self.assertEqual(impact.excluded_due, baseline.excluded_due + 520)
        self.assertEqual((impact.custody_count, impact.custody_due), (1, 520))
        from apps.tenant_apps.loans.selectors.directory_metrics import directory_ltvs

        def ratio():
            return directory_ltvs(
                PawnLoan.objects.filter(pk=missing.pk),
                workspace_id=self.tenant.pk,
                today=self.today,
            )[missing.pk][1]

        self.assertIsNone(ratio())
        vault.resolve_physical_verification_discrepancy(
            discrepancy.pk,
            outcome="CONFIRMED_FOUND",
            reason="Owner verified packet",
            actor=self.actor,
        )
        restored = get_live_rate_impact(trial_rates={})
        self.assertEqual(restored.rows, baseline.rows)
        self.assertEqual(restored.custody_count, 0)
        self.assertEqual(ratio(), Decimal("0.17333333"))
        discrepancy.refresh_from_db()
        self.assertEqual(discrepancy.classification, "MISSING")

    def test_f15_live_rate_impact_weights_known_values_and_keeps_missing_separate(self):
        from dataclasses import replace
        from apps.tenant_apps.loans.selectors.rate_impact import get_live_rate_impact
        from apps.tenant_apps.rates.models import Rate

        from django.utils import timezone

        for metal in ("SILVER", "BRONZE"):
            native.create_pawn_metal_interest_rate_policy(
                workspace=self.tenant,
                license=self.loan.license,
                metal=metal,
                monthly_interest_rate=Decimal("1"),
                effective_from=self.today,
                actor=self.actor,
            )
        Rate.objects.create(
            rate_source=self.source,
            metal="Silver",
            buying_rate=100,
            selling_rate=110,
            effective_at=timezone.now(),
        )
        command = self.command()
        other = Party.objects.create(display_name="Simple borrower")
        for principal, weight, metal in (
            (40000, 20, "GOLD"),
            (30000, 400, "SILVER"),
            (20000, 10, "BRONZE"),
        ):
            item = replace(
                command.collateral[0],
                metal=metal,
                allocated_principal=Decimal(principal),
                latest_appraised_value=Decimal("80000"),
                gross_weight=Decimal(weight),
                net_weight=Decimal(weight),
            )
            originate_current_state_loan(
                replace(
                    command,
                    product_version_id=None,
                    borrower_id=other.pk if metal == "SILVER" else command.borrower_id,
                    principal_amount=Decimal(principal),
                    collateral=(item,),
                ),
                actor=self.actor,
            )
        report = get_live_rate_impact(
            trial_rates={"GOLD": Decimal("2400"), "SILVER": Decimal("80")}
        )
        self.assertEqual([row.exposure for row in report.rows], [30000, 40000])
        self.assertEqual(report.current_ltv, Decimal("0.70"))
        self.assertEqual(report.trial_ltv, Decimal("0.875"))
        from apps.tenant_apps.loans.selectors.live_risk import live_risk

        readings, errors = live_risk(
            [row.loan_id for row in report.rows], trial_rates=report.trial_rates
        )
        self.assertFalse(errors)
        for row in report.rows:
            self.assertEqual(
                readings[row.loan_id].collateral.ltv.ltv_ratio, row.trial_ltv
            )
        prices = list(Rate.objects.order_by("pk").values_list("buying_rate", flat=True))
        shock = get_live_rate_impact(trial_rates={}, decline="25", metal="SILVER")
        self.assertEqual(shock.trial_rates, {"SILVER": Decimal("75")})
        self.assertEqual(shock.comparison(trial=True)["affected"], 0)
        custom = get_live_rate_impact(trial_rates={"SILVER": Decimal("60")})
        trial = custom.comparison(trial=True)
        self.assertEqual(trial["affected"], 1)
        self.assertEqual(trial["affected_principal"], 30000)
        self.assertEqual(trial["deficit"], 6000)
        self.assertEqual(trial["collateral"], 84000)
        self.assertEqual(
            list(Rate.objects.order_by("pk").values_list("buying_rate", flat=True)),
            prices,
        )
        self.assertEqual(report.unavailable_count, 1)
        self.assertEqual(report.excluded_principal, 20000)
        from apps.tenant_apps.loans.selectors.owner_reports import get_owner_report

        concentration = get_owner_report(
            section="borrower_concentration",
            query="Simple borrower",
            as_of_date=self.today,
        )
        self.assertEqual(
            [
                (r["party_id"], r["cells"][1], r["cells"][2])
                for r in concentration["rows"]
            ],
            [(command.borrower_id, 2, 60000), (other.pk, 1, 30000)],
        )
        self.assertEqual(
            round(concentration["rows"][0]["cells"][4], 2), Decimal("66.67")
        )

        from apps.tenant_apps.loans.selectors.collateral_metrics import (
            collateral_portfolio,
        )

        def portfolio(metal):
            return collateral_portfolio(
                workspace=self.tenant, licence=None, series=None, metal=metal
            )

        combined = portfolio("")
        self.assertEqual(combined["totals"]["ltv"], report.current_ltv)
        self.assertEqual(combined["totals"]["exposure"], 70000)
        self.assertEqual(combined["totals"]["assessed"], 2)
        self.assertEqual(portfolio("OTHER")["totals"]["active"], 1)
        self.assertEqual(portfolio("SILVER")["totals"]["ltv"], Decimal("0.75"))
        self.assertEqual(portfolio("GOLD")["totals"]["ltv"], Decimal(40000) / 60000)
        self.assertEqual(portfolio("MIXED")["totals"]["active"], 0)
        split = replace(command.collateral[0], allocated_principal=Decimal("250"))
        silver_item = replace(
            split,
            metal="SILVER",
            description="Silver bangle",
            net_weight=Decimal("10"),
            gross_weight=Decimal("10"),
        )
        mixed_loan = originate_current_state_loan(
            replace(command, product_version_id=None, collateral=(split, silver_item)),
            actor=self.actor,
        )
        mixed = portfolio("MIXED")
        self.assertEqual(list(mixed["coverage"]), [mixed_loan.pk])
        self.assertEqual(mixed["totals"]["ltv"], Decimal("0.125"))
        self.assertNotIn(mixed_loan.pk, portfolio("GOLD")["coverage"])
        PawnCollateralItem.objects.filter(loan=mixed_loan).update(
            custody_state="WITH_CUSTOMER"
        )
        no_held = portfolio("NO_HELD")
        self.assertEqual(list(no_held["coverage"]), [mixed_loan.pk])
        self.assertIsNone(no_held["totals"]["ltv"])

    def test_live_rate_impact_compares_before_snapshot_and_excludes_unusable_loans(
        self,
    ):
        from django.contrib.auth import get_user_model

        from apps.tenant_apps.loans.selectors.collateral_valuation import (
            get_pawn_loan_collateral_valuation,
        )
        from apps.tenant_apps.rates.models import Rate

        self.start_active_trial()
        loan = originate_current_state_loan(self.command(), actor=self.actor)
        missing = originate_current_state_loan(self.command(), actor=self.actor)
        PawnCollateralItem.objects.filter(loan=missing).update(metal="SILVER")
        client = self.make_workspace_client()
        client.force_login(self.actor)
        slug = self.tenant.slug
        url = reverse("workspace_loans:live_rate_impact", args=[slug])
        overdue = client.get(reverse("workspace_loans:overdue_payments", args=[slug]))
        self.assertContains(overdue, f'href="{url}"')
        rates_before = list(Rate.objects.values_list("pk", "buying_rate"))
        snapshots_before = list(LoanRiskSnapshot.objects.values())
        canonical = get_pawn_loan_collateral_valuation(
            loan.pk,
            as_of_date=self.today,
            _exposure=get_current_loan_position(
                loan.pk, as_of_date=self.today
            ).exposure,
        )

        page = client.get(url, {"gold": "625", "band": "higher"})
        self.assertContains(page, "Live rate impact")
        self.assertContains(page, "Higher band")
        self.assertContains(page, loan.loan_number)
        self.assertNotContains(page, missing.loan_number)
        self.assertEqual(page.context["active_count"], 3)
        self.assertEqual(page.context["impact"].appraisal_count, 1)
        self.assertEqual(page.context["impact"].unavailable_count, 1)
        self.assertEqual(page.context["higher_count"], 1)
        row = page.context["page"][0]
        self.assertEqual(row.current_value, canonical.eligible_collateral_value)
        self.assertEqual(row.current_ltv, canonical.ltv.ltv_ratio)
        self.assertEqual(row.trial_ltv, Decimal("0.8"))
        self.assertEqual(row.trial_band_label, "Warning")
        self.assertEqual(
            client.get(url, {"gold": "625", "above": "80"})
            .context["page"]
            .paginator.count,
            0,
        )
        self.assertEqual(
            client.get(url, {"gold": "625", "above": "79.99"})
            .context["page"]
            .paginator.count,
            1,
        )
        with patch(
            "apps.tenant_apps.loans.selectors.rate_impact.evidence_freshness",
            return_value=("STALE", 100),
        ):
            stale = client.get(url, {"gold": "625"})
            self.assertEqual(stale.context["impact"].stale_count, 1)
            self.assertEqual(stale.context["other_unavailable"], 1)
            self.assertFalse(stale.context["impact"].rows)
        self.assertEqual(
            list(Rate.objects.values_list("pk", "buying_rate")), rates_before
        )
        self.assertEqual(list(LoanRiskSnapshot.objects.values()), snapshots_before)
        self.assertContains(client.get(url, {"gold": "0"}), "greater than or equal to")
        self.assertEqual(client.post(url, {"gold": "625"}).status_code, 405)

        outsider = get_user_model().objects.create_user(username="rate-impact-outsider")
        client.force_login(outsider)
        self.assertRedirects(
            client.get(url),
            reverse("workspace_selector"),
            fetch_redirect_response=False,
        )

    def test_borrower_treemap_counts_active_loans_and_preserves_scope(self):
        self.start_active_trial()
        command = self.command()
        loan = originate_current_state_loan(command, actor=self.actor)
        originate_current_state_loan(command, actor=self.actor)
        client = self.make_workspace_client()
        client.force_login(self.actor)
        slug = self.tenant.slug
        url = reverse("workspace_loans:pawn_collateral_metrics", args=[slug])
        with patch(
            "apps.tenant_apps.loans.browse.collateral_portfolio",
            side_effect=AssertionError("Borrower view must skip collateral aggregates"),
        ):
            page = client.get(
                url,
                {
                    "view": "borrowers",
                    "license": loan.license_id,
                    "series": loan.series_id,
                },
            )
        self.assertContains(page, "Borrowers with active pawn loans")
        tile = page.context["tiles"][0]
        self.assertEqual(
            (tile["borrower_id"], tile["active_count"]), (loan.borrower_id, 2)
        )
        self.assertContains(page, 'data-loan-count="2"')
        self.assertIn("state=ACTIVE", tile["url"])
        self.assertIn(f"license={loan.license_id}", tile["url"])
        self.assertIn(f"series={loan.series_id}", tile["url"])
        self.assertIn(f"borrower={loan.borrower_id}", tile["url"])
        directory = client.get(tile["url"])
        self.assertEqual(len(directory.context["directory_rows"]), 2)

    def test_collateral_metrics_match_pure_weight_principal_and_current_ltv(self):
        from apps.tenant_apps.loans.selectors.risk_portfolio import SNAPSHOT_CONTRACT

        self.start_active_trial()
        loan = originate_current_state_loan(self.command(), actor=self.actor)
        PawnCollateralItem.objects.filter(loan=loan).update(
            gross_weight=Decimal("2.25"),
            net_weight=Decimal("2"),
            purity_percentage=Decimal("75"),
        )
        LoanRiskSnapshot.objects.update_or_create(
            workspace=self.tenant,
            loan=loan,
            defaults={
                "as_of_date": self.today,
                "status": "CURRENT",
                "assessment_fingerprint": "fixture",
                "exposure": Decimal("500"),
                "collateral_value": Decimal("625"),
                "ltv_ratio": Decimal("0.8"),
                "flags": ["LTV_WARNING"],
                "source_provenance": {
                    "calculation_contract": SNAPSHOT_CONTRACT,
                    "financial": {
                        "recorded_total_due": "500",
                        "projected_interest": "0",
                        "integrity_findings": [],
                    },
                    "coverage": {
                        "exposure": "500",
                        "shortfall": "0",
                        "blockers": [],
                        "status": "WITHIN_LIMIT",
                    },
                },
            },
        )
        client = self.make_workspace_client()
        client.force_login(self.actor)
        slug = self.tenant.slug
        url = reverse("workspace_loans:pawn_collateral_metrics", args=[slug])
        filters = {
            "license": loan.license_id,
            "series": loan.series_id,
            "metal": "GOLD",
        }
        page = client.get(url, {**filters, "band": "within"})
        self.assertContains(page, "Outstanding principal per pure gram")
        portfolio = page.context["portfolio"]
        self.assertEqual(portfolio["principal"]["GOLD"]["included"], 1)
        self.assertEqual(portfolio["principal"]["GOLD"]["grams"], Decimal("1.5"))
        self.assertEqual(portfolio["principal"]["GOLD"]["principal"], Decimal("500"))
        self.assertEqual(portfolio["totals"]["ltv"], Decimal("500") / 4500)
        self.assertIsNone(portfolio["totals"]["warning_exposure"])
        self.assertEqual([row.pk for row in page.context["matches"]], [loan.pk])
        self.assertContains(page, "11.11%")
        self.assertEqual(portfolio["totals"]["assessed"], 1)
        self.assertEqual(portfolio["totals"]["active"], 2)

        from apps.tenant_apps.rates.models import Rate

        Rate.objects.create(rate_source=self.source, buying_rate=400, selling_rate=500)
        LoanRiskSnapshot.objects.filter(loan=loan).update(status="STALE")
        warning = client.get(url, {**filters, "band": "warning"})
        self.assertEqual(
            warning.context["portfolio"]["totals"]["warning_exposure"], 500
        )
        self.assertEqual([row.pk for row in warning.context["matches"]], [loan.pk])
        self.assertContains(warning, "83.33%")

        Rate.objects.create(rate_source=self.source, buying_rate=300, selling_rate=400)
        historical = refresh_loan_risk_snapshot(self.loan.pk, as_of_date=self.today)
        self.assertIsNotNone(historical.ltv_ratio)
        mixed = client.get(url, {**filters, "band": "shortfall"})
        totals = mixed.context["portfolio"]["totals"]
        self.assertEqual(totals["assessed"], 2)
        self.assertEqual(totals["collateral"], 450 + historical.collateral_value)
        self.assertEqual(
            totals["ltv"],
            (500 + Decimal(historical.source_provenance["coverage"]["exposure"]))
            / totals["collateral"],
        )
        self.assertEqual([row.pk for row in mixed.context["matches"]], [loan.pk])
        self.assertEqual(totals["warning_count"], 1)
        self.assertIsNotNone(totals["oldest_assessment"])

        LoanRiskSnapshot.objects.filter(loan=self.loan).update(status="STALE")
        PawnLoanCurrentBalance.objects.filter(loan=loan).update(
            interest_review_required=True
        )
        stale = client.get(url, {**filters, "band": "unavailable"})
        self.assertIsNone(stale.context["portfolio"]["totals"]["ltv"])
        self.assertIsNone(stale.context["portfolio"]["totals"]["exposure"])
        self.assertEqual(
            [row.pk for row in stale.context["matches"]], [self.loan.pk, loan.pk]
        )

        items = client.get(
            reverse("workspace_loans:pawn_collateral_list", args=[slug]),
            {**filters, "held": "1", "q": loan.loan_number},
        )
        self.assertContains(items, "Held pure weight by metal")
        self.assertEqual(items.context["held_weights"][0]["pure_grams"], Decimal("1.5"))
        self.assertContains(items, "Gross 2.2500 g")
        self.assertContains(items, "Net 2 g")

    def test_non_performing_legacy_directory_requires_current_saved_evidence(self):
        from apps.tenant_apps.loans.selectors.risk_portfolio import SNAPSHOT_CONTRACT

        self.start_active_trial()
        loan = self.loan
        client = self.make_workspace_client()
        client.force_login(self.actor)
        url = reverse("workspace_slug_loan_list", args=[self.tenant.slug])
        borrower_url = reverse(
            "workspace_slug_party_detail", args=[self.tenant.slug, loan.borrower_id]
        )
        provenance = {
            "calculation_contract": SNAPSHOT_CONTRACT,
            "financial": {
                "recorded_total_due": "535",
                "fees_and_penalties": "20",
                "projected_interest": "0",
                "integrity_findings": [],
            },
            "coverage": {
                "exposure": "535",
                "shortfall": "1",
                "blockers": [],
                "status": "BREACH",
            },
        }
        snapshot, _ = LoanRiskSnapshot.objects.update_or_create(
            workspace=self.tenant,
            loan=loan,
            defaults={
                "as_of_date": self.today,
                "status": "CURRENT",
                "assessment_fingerprint": "fixture",
                "source_provenance": provenance,
                "exposure": Decimal("535"),
                "ltv_ratio": Decimal("1.02"),
            },
        )
        for classification, value, status, day, expected in (
            ("STANDARD", "520", "CURRENT", self.today, False),
            ("STANDARD", "515", "CURRENT", self.today, False),
            ("STANDARD", "514.99", "CURRENT", self.today, True),
            ("SUBSTANDARD", None, "CURRENT", self.today, True),
            ("STANDARD", None, "CURRENT", self.today, False),
            ("SUBSTANDARD", "400", "STALE", self.today, False),
            ("SUBSTANDARD", "400", "CURRENT", self.today - timedelta(days=1), False),
        ):
            with self.subTest(
                classification=classification, value=value, status=status, day=day
            ):
                LoanRiskSnapshot.objects.filter(pk=snapshot.pk).update(
                    collateral_value=value,
                    performance_class=classification,
                    status=status,
                    as_of_date=day,
                )
                response = client.get(
                    url,
                    {"q": loan.loan_number, "performance": "non_performing"},
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(
                    [row["loan"].pk for row in response.context["directory_rows"]],
                    [loan.pk] if expected else [],
                )
                borrower_profile = client.get(borrower_url)
                self.assertEqual(
                    borrower_profile.context["non_performing_loan_count"], int(expected)
                )
                if expected:
                    self.assertContains(
                        borrower_profile,
                        f"{url}?borrower={loan.borrower_id}&amp;performance=non_performing",
                    )

    def test_non_performing_directory_uses_fresh_assessments_and_excludes_fees(self):
        from django.utils import timezone
        from apps.tenant_apps.rates.models import Rate
        from apps.tenant_apps.loans.selectors.risk_portfolio import (
            filter_non_performing_loans,
        )
        from apps.tenant_apps.loans.selectors.live_risk import live_risk

        self.start_active_trial()
        loan = originate_current_state_loan(
            self.command(), actor=self.actor, initial_interest=15, initial_fees=20
        )
        client = self.make_workspace_client()
        client.force_login(self.actor)
        url = reverse("workspace_slug_loan_list", args=[self.tenant.slug])
        borrower_url = reverse(
            "workspace_slug_party_detail", args=[self.tenant.slug, loan.borrower_id]
        )
        # An obsolete saved classification must never override accepted debt.
        snapshot = refresh_loan_risk_snapshot(loan.pk, as_of_date=self.today)
        LoanRiskSnapshot.objects.filter(pk=snapshot.pk).update(
            performance_class="SUBSTANDARD"
        )
        for price, expected in (("520", False), ("515", False), ("514.99", True)):
            with self.subTest(price=price):
                Rate.objects.create(
                    rate_source=self.source,
                    buying_rate=Decimal(price),
                    selling_rate=600,
                )
                response = client.get(
                    url, {"q": loan.loan_number, "performance": "non_performing"}
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(
                    [row["loan"].pk for row in response.context["directory_rows"]],
                    [loan.pk] if expected else [],
                )
                self.assertEqual(
                    client.get(borrower_url).context["non_performing_loan_count"],
                    int(expected),
                )
                directory = client.get(url, {"q": loan.loan_number, "amounts": "0"})
                self.assertEqual(
                    directory.context["directory_rows"][0]["directory_ltv"],
                    (Decimal("535") / Decimal(price)).quantize(Decimal("0.00000001")),
                )
                self.assertNotContains(directory, "<dt>Register</dt>", html=True)
                preview = client.post(
                    reverse(
                        "workspace_loans:pawn_loan_selected_action",
                        args=[self.tenant.slug],
                    ),
                    {"action": "second_reminder", "loans": [loan.pk]},
                )
                self.assertEqual(preview.status_code, 200)
                self.assertEqual(preview.context["pages"][0]["balance"], 515)

        loans = PawnLoan.objects.filter(pk=loan.pk)
        PawnCollateralItem.objects.filter(loan=loan).update(
            custody_state="WITH_CUSTOMER"
        )
        self.assertFalse(
            filter_non_performing_loans(loans, as_of_date=self.today).exists()
        )
        from apps.tenant_apps.loans.domain.monthly_contract import add_calendar_months

        maturity = add_calendar_months(loan.loan_date, loan.tenure_months)
        for offset, expected in ((-1, False), (0, True)):
            day = maturity + timedelta(
                days=self.policy.dpd_substandard_threshold + offset
            )
            with patch(
                "django.utils.timezone.now",
                return_value=timezone.now() + (day - self.today),
            ):
                live, _ = live_risk([loan.pk])
                self.assertEqual(
                    live[loan.pk].assessment.performance_class == "SUBSTANDARD",
                    expected,
                )
                self.assertEqual(
                    filter_non_performing_loans(loans, as_of_date=day).exists(),
                    expected,
                )
        PawnLoanCurrentBalance.objects.filter(loan=loan).update(
            interest_review_required=True
        )
        self.assertFalse(
            filter_non_performing_loans(loans, as_of_date=self.today).exists()
        )

    def test_form_e_preserves_unprinted_pawner(self):
        from apps.tenant_apps.loans.selectors.pledge_book import pledge_book_report

        self.start_active_trial()
        loan = originate_current_state_loan(self.command(), actor=self.actor)
        borrower = loan.borrower
        original = borrower.display_name
        type(borrower).objects.filter(pk=borrower.pk).update(display_name="Later name")
        report = pledge_book_report(
            workspace=self.tenant,
            actor=self.actor,
            license_id=loan.license_id,
            start=self.today,
            end=self.today,
            cutoff=self.today,
        )
        row = next(row for row in report.entries if row["loan_id"] == loan.pk)
        self.assertEqual(row["borrower"], original)

    def test_form_e_includes_current_pledge_and_dated_activity(self):
        from types import SimpleNamespace

        from apps.tenant_apps.loans.selectors.pledge_activity import daily_activity
        from apps.tenant_apps.loans.selectors.pledge_book import pledge_book_report
        from apps.tenant_apps.loans.services.current_state_closure import (
            release_custody_revision,
        )
        from .test_statutory_notices import on_day

        self.start_active_trial()
        loan = originate_current_state_loan(self.command(), actor=self.actor)
        ticket_client = self.make_workspace_client()
        ticket_client.force_login(self.actor)
        ticket_url = reverse(
            "workspace_loans:pawn_loan_ticket_pdf", args=[self.tenant.slug, loan.pk]
        )
        self.assertEqual(ticket_client.get(ticket_url).status_code, 200)
        loan.collateral_items.update(latest_appraised_value=1100)
        paid = record_current_state_payment(
            loan.pk,
            actor=self.actor,
            payment_date=self.today,
            principal_paid=100,
            expected_revision=loan.current_balance.revision,
            recognize_interest=False,
        )
        later = self.today + timedelta(days=1)
        loan.current_balance.refresh_from_db()
        with on_day(later):
            closed = close_current_state_loan(
                loan.pk,
                actor=self.actor,
                effective_date=later,
                request_key="form-e-release",
                expected_revision=loan.current_balance.revision,
                settlement_amount=Decimal("400"),
                expected_custody_revision=release_custody_revision(
                    loan.collateral_items.all()
                ),
                confirmed_borrower_id=loan.borrower_id,
            )
            options = dict(
                workspace=self.tenant,
                actor=self.actor,
                license_id=loan.license_id,
                series_id=loan.series_id,
                start=self.today,
                end=self.today,
            )
            earlier = {
                row["loan_id"]: row
                for row in pledge_book_report(**options, cutoff=self.today).entries
            }
            row = earlier[loan.pk]
            self.assertEqual(row["date"], self.today)
            self.assertEqual(row["principal"], "Rs 500")
            self.assertEqual(row["valuations"], "1. Rs 1,000")
            self.assertIn("Gold chain", row["descriptions"])
            self.assertIn(f"receipt {paid.pk}", row["payments"])
            self.assertNotIn("Rs 400", row["payments"])
            self.assertFalse(row["closures"])
            self.assertFalse(row["blockers"])
            self.assertIn(loan.borrower.display_name, row["borrower"])
            self.assertEqual(row["address"], "Not recorded")

            current = {
                row["loan_id"]: row
                for row in pledge_book_report(**options, cutoff=later).entries
            }[loan.pk]
            self.assertIn("Payment: Rs 400", current["payments"])
            self.assertIn(
                f"Redemption; release {closed.release.release_number}",
                current["closures"],
            )
            self.assertIn(loan.borrower.display_name, current["recipients"])
            book = SimpleNamespace(series=loan.series, workspace=self.tenant)
            activity = daily_activity(
                book, actor=self.actor, start=later, end=later, basis="business"
            )
            self.assertEqual(
                sum(
                    f"release {closed.release.release_number}" in event["detail"]
                    for event in activity
                ),
                1,
            )
            self.assertEqual(
                sum("Payment: Rs 400" in event["detail"] for event in activity), 1
            )
            client = self.make_workspace_client()
            client.force_login(self.actor)
            url = reverse(
                "workspace_loans:pledge_book_preview", args=[self.tenant.slug]
            )
            response = client.get(
                url,
                {
                    "license": loan.license_id,
                    "series": loan.series_id,
                    "start": self.today,
                    "end": self.today,
                    "cutoff": later,
                    "layout": "facing_a4",
                    "format": "pdf",
                },
            )
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.content.startswith(b"%PDF"))

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["current-state-origination"],
    )
    def test_current_state_auction_records_actual_sale_recovery_and_surplus(self):
        self._current_state_auction_records_sale_and_remittance(pending=False)

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["current-state-origination"],
    )
    def test_current_state_auction_records_pending_and_later_remittance(self):
        self._current_state_auction_records_sale_and_remittance(pending=True)

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["current-state-origination"],
    )
    def test_current_state_auction_shortfall_remains_payable_after_disposal(self):
        self._current_state_auction_records_sale_and_remittance(
            pending=True, shortfall=True
        )

    def _current_state_auction_records_sale_and_remittance(
        self, *, pending, shortfall=False
    ):
        from django.db import DatabaseError, transaction

        from apps.tenancy.testing import set_workspace_trial_end
        from apps.tenant_apps.loans.services.auctioneer_handover import rows_for
        from apps.tenant_apps.loans.services.pawn_auctions import (
            PawnAuctionError,
            initiate_pawn_loan_auction,
            start_pawn_loan_auction,
        )
        from apps.tenant_apps.loans.services.statutory_notices import (
            prepare_catalogue,
            record_handling,
        )
        from .test_statutory_notices import on_day, upload

        self.start_active_trial()
        set_workspace_trial_end(
            self.tenant, ends_at=native.timezone.now() + timedelta(days=600)
        )
        loan = originate_current_state_loan(
            self.command(), actor=self.actor, initial_interest=20
        )
        notice_date = self.today + timedelta(days=400)
        sale_date = notice_date + timedelta(days=60)
        with self.assertRaisesMessage(PawnAuctionError, "redemption and grace period"):
            initiate_pawn_loan_auction(
                loan.pk,
                scheduled_date=sale_date,
                request_key="early-sale",
                actor=self.actor,
            )
        with on_day(notice_date):
            row = rows_for(self.tenant, loan.license_id, [loan.pk])[0]
            self.assertTrue(row["eligible"], row["holds"])
            self.assertEqual(Decimal(row["principal"]), Decimal("500.00"))
            with override_settings(CURRENT_STATE_LENDING_ENABLED=False):
                auction = initiate_pawn_loan_auction(
                    loan.pk,
                    scheduled_date=sale_date,
                    request_key="actual-sale",
                    channel="EMAIL",
                    actor=self.actor,
                )
            notice = prepare_catalogue(
                auction.pk,
                actor=self.actor,
                data={
                    "request_key": "sale-catalogue",
                    "business_name": "Fictional lender",
                    "business_address": "1 Business Road, Tamil Nadu",
                    "borrower_address": "2 Home Road, Tamil Nadu",
                    "auctioneer_name": "Fictional auctioneer",
                    "auctioneer_reference": "Auctioneer approval A-1",
                    "sale_time": "10:00",
                    "sale_place": "Fictional auction hall",
                    "reviewed": True,
                },
            )

        def event(kind, offset, **facts):
            occurred_on = notice_date + timedelta(days=offset)
            with on_day(occurred_on):
                record_handling(
                    auction.pk,
                    kind=kind,
                    actor=self.actor,
                    data={
                        "request_key": kind,
                        "occurred_on": occurred_on,
                        "notes": "Fictional evidence",
                        **facts,
                    },
                    attachment=None if kind == "PRINTED" else upload(),
                )

        event("PRINTED", 0)
        event(
            "POSTED",
            0,
            article_number="TEST123456IN",
            postal_service="SPEED_REGISTERED_POD",
            posted_by="Auctioneer",
        )
        event("ACKNOWLEDGED", 3, delivered_on=notice_date + timedelta(days=2))
        event(
            "REVIEWED",
            15,
            authority_reference="Sale permission",
            permission_expires_on=sale_date,
            first_publication_on=notice_date + timedelta(days=7),
            second_publication_on=notice_date + timedelta(days=10),
            police_sent_on=notice_date + timedelta(days=7),
            legal_review_reference="Rule review",
            permission_checked=True,
            publication_checked=True,
            authority_checked=True,
            valuation_checked=True,
            service_checked=True,
        )
        with on_day(sale_date):
            start_pawn_loan_auction(auction.pk, actor=self.actor)
        client = self.make_workspace_client()
        completion_url = reverse(
            "workspace_loans:pawn_loan_auction_complete",
            args=[self.tenant.slug, auction.pk],
        )
        data = {
            "effective_date": sale_date.isoformat(),
            "buyer_name": "Buyer on sale sheet",
            "buyer_reference": "Buyer-1",
            "gross_proceeds": "650.00",
            "sale_costs": "25.00",
            "sale_cost_reference": "Signed charges C-1",
            "sale_reference": "Signed catalogue S-1",
            "confirmed": "on",
            "expected_revision": loan.current_balance.revision,
        }
        receipt_date = sale_date + timedelta(days=2)
        remittance = {
            "paid_by": "Auctioneer remittance",
            "received_on": receipt_date.isoformat(),
            "received_amount": "625.00",
            "remittance_reference": "Remittance R-1",
        }
        with on_day(receipt_date):
            client.force_login(self.actor)
            detail_url = reverse(
                "workspace_loans:current_state_detail", args=[self.tenant.slug, loan.pk]
            )
            self.assertContains(client.get(detail_url), completion_url)
            self.assertContains(client.get(completion_url), "Actual sale date")
            self.assertContains(
                client.post(completion_url, data | {"gross_proceeds": "500.00"}),
                "Enter how the net proceeds were split",
            )
            self.assertFalse(loan.current_state_payments.exists())
            recovery = Decimal("475.00") if shortfall else Decimal("520.00")
            if shortfall:
                data.update(
                    gross_proceeds="500.00",
                    principal_applied="455.00",
                    interest_applied="20.00",
                )
                remittance["received_amount"] = "475.00"
                self.assertContains(
                    client.post(completion_url, data | {"principal_applied": "454.00"}),
                    "The split must match",
                )
                self.assertContains(
                    client.post(completion_url, data | {"pawnbroker_is_buyer": "on"}),
                    "highest bid must exceed",
                )
            if not pending:
                self.assertContains(
                    client.post(
                        completion_url,
                        data | remittance | {"received_on": notice_date.isoformat()},
                    ),
                    "receipt date between the sale date and today",
                )
                data.update(remittance)
            self.assertEqual(client.post(completion_url, data).status_code, 302)
            self.assertEqual(client.post(completion_url, data).status_code, 302)
            auction.refresh_from_db()
            self.assertEqual(auction.state, "COMPLETED")
            self.assertIsNone(auction.loan_event_id)
            sales = client.get(
                reverse("workspace_loans:sale_book", args=[self.tenant.slug]),
                {"license": auction.loan.license_id},
            )
            self.assertContains(sales, auction.auction_number)
            self.assertContains(sales, auction.buyer_name)
            self.assertEqual(auction.recovery_amount, recovery)
            self.assertEqual(
                auction.current_state_sale["surplus"], "0.00" if shortfall else "105.00"
            )
            self.assertEqual(auction.statutory_notice.pk, notice.pk)
            self.assertIsNone(auction.items.get().disposed_at)
            if pending:
                self.assertFalse(loan.current_state_payments.exists())
            loan.refresh_from_db()
            self.assertEqual(loan.state, "ACTIVE" if shortfall else "CLOSED")
            self.assertEqual(loan.current_balance.total_due, 45 if shortfall else 0)
            self.assertEqual(loan.current_balance.position_date, sale_date)
            self.assertEqual(
                loan.current_balance.revision, data["expected_revision"] + 1
            )
            self.assertEqual(loan.current_balance.updated_by, self.actor)
            self.assertEqual(
                loan.current_balance.source_fingerprint,
                loan.current_balance.accepted_fingerprint(loan.state),
            )
            self.assertEqual(
                loan.collateral_items.get().custody_state, "AUCTION_DISPOSED"
            )
            self.assertContains(client.get(detail_url), "Surplus")
            memo_url = reverse(
                "workspace_loans:pawn_loan_auction_recovery_pdf",
                args=[self.tenant.slug, auction.pk],
            )
            memo = client.get(memo_url)
            self.assertEqual(memo.status_code, 200)
            self.assertTrue(memo.content.startswith(b"%PDF"))
            import fitz

            with fitz.open(stream=memo.content, filetype="pdf") as pdf:
                text = " ".join(" ".join(page.get_text() for page in pdf).split())
            self.assertIn(
                "Shortfall at sale INR 45" if shortfall else "Surplus payable INR 105",
                text,
            )
            self.assertIn("Signed catalogue S-1", text)
            if pending:
                self.assertIn("Pending at sale recording", text)
                remittance_url = reverse(
                    "workspace_loans:pawn_loan_auction_remittance",
                    args=[self.tenant.slug, auction.pk],
                )
                self.assertContains(client.get(detail_url), remittance_url)
                self.assertContains(
                    client.get(remittance_url),
                    "₹475.00" if shortfall else "₹625.00",
                )
                self.assertContains(
                    client.post(
                        remittance_url,
                        remittance | {"received_amount": "600.00", "confirmed": "on"},
                    ),
                    "amount received must match net proceeds",
                )
                self.assertFalse(loan.current_state_payments.exists())
                self.assertEqual(
                    client.post(
                        remittance_url, remittance | {"confirmed": "on"}
                    ).status_code,
                    302,
                )
                self.assertEqual(
                    client.post(
                        remittance_url, remittance | {"confirmed": "on"}
                    ).status_code,
                    302,
                )
                self.assertContains(
                    client.post(
                        remittance_url,
                        remittance
                        | {
                            "remittance_reference": "Different receipt",
                            "confirmed": "on",
                        },
                    ),
                    "already have different recorded receipt evidence",
                )
                self.assertContains(client.get(detail_url), "Remittance R-1")
                self.assertNotContains(client.get(detail_url), remittance_url)
                for field in ("current_state_sale", "current_state_remittance"):
                    with (
                        self.assertRaisesMessage(DatabaseError, "cannot be rewritten"),
                        transaction.atomic(),
                    ):
                        type(auction).objects.filter(pk=auction.pk).update(
                            **{field: {}}
                        )
            else:
                self.assertIn("Remittance R-1", text)
            payment = loan.current_state_payments.get()
            self.assertEqual(payment.payment_date, receipt_date)
            self.assertEqual(payment.paid_by, "Auctioneer remittance")
            self.assertEqual(payment.total_paid, recovery)
            from apps.tenant_apps.loans.selectors.reports import (
                get_pawn_party_statement,
            )
            from apps.tenant_apps.loans.services.report_exports import (
                build_party_statement_dataset,
            )

            statement = get_pawn_party_statement(
                party_id=loan.borrower_id, as_of_date=receipt_date
            )
            postings = build_party_statement_dataset(statement).rows
            self.assertEqual(
                [
                    (r[0], r[7])
                    for r in postings
                    if r[0] in ("RECEIPT", "ALLOCATION") and r[8] == payment.pk
                ],
                [("ALLOCATION", recovery)],
            )
            from types import SimpleNamespace

            from apps.tenant_apps.loans.selectors.owner_reports import get_owner_report
            from apps.tenant_apps.loans.selectors.pledge_activity import daily_activity
            from apps.tenant_apps.loans.selectors.pledge_book import pledge_book_report

            form_e = pledge_book_report(
                workspace=self.tenant,
                actor=self.actor,
                license_id=loan.license_id,
                series_id=loan.series_id,
                start=self.today,
                end=self.today,
                cutoff=sale_date,
            )
            register_row = next(
                row for row in form_e.entries if row["loan_id"] == loan.pk
            )
            self.assertIn(
                f"Auction sale; {auction.auction_number}", register_row["closures"]
            )
            self.assertFalse(register_row["payments"])
            cash_daybook = get_owner_report(
                section="cash_daybook",
                as_of_date=receipt_date,
                start_date=receipt_date,
                query=loan.loan_number,
            )
            received = Decimal(remittance["received_amount"])
            (row,) = cash_daybook["rows"]
            self.assertEqual(row["cells"][1], receipt_date)
            self.assertIn("Auction remittance", row["cells"][3])
            self.assertIn("Remittance R-1", row["cells"][-1])
            self.assertEqual(
                cash_daybook["totals"][4:9], (received, 0, recovery - 20, 20, 0)
            )
            sale_day = get_owner_report(
                section="cash_daybook",
                as_of_date=sale_date,
                start_date=sale_date,
                query=loan.loan_number,
            )
            self.assertEqual(sale_day["totals"][4], 0)
            daily_sale = get_owner_report(
                section="daily",
                as_of_date=sale_date,
                query=loan.loan_number,
            )
            (disposal,) = daily_sale["rows"]
            self.assertIn("Auction sale", disposal["cells"][4])
            self.assertEqual(disposal["cells"][1:3], (sale_date, receipt_date))
            self.assertEqual(disposal["cells"][5], 0)
            daily_remittance = get_owner_report(
                section="daily",
                as_of_date=receipt_date,
                query=loan.loan_number,
            )
            (remittance_activity,) = daily_remittance["rows"]
            self.assertIn("Auction remittance", remittance_activity["cells"][4])
            self.assertEqual(
                remittance_activity["cells"][1:3], (receipt_date, receipt_date)
            )
            self.assertEqual(remittance_activity["cells"][5], received)
            month = get_owner_report(
                section="monthly_business",
                as_of_date=receipt_date,
                query=loan.loan_number,
            )
            amounts = {row["cells"][0]: row["cells"][1] for row in month["rows"]}
            self.assertEqual(amounts["Actual cash received"], received)
            from apps.tenant_apps.loans.selectors.business_overview import (
                get_daily_counter_activity,
            )

            counter = get_daily_counter_activity(workspace=self.tenant)
            self.assertEqual((counter["receipts_count"], counter["total"]), (0, 0))
            book = SimpleNamespace(workspace=self.tenant, series=loan.series)
            sale_activity = daily_activity(
                book, actor=self.actor, start=sale_date, end=sale_date, basis="business"
            )
            self.assertEqual(
                sum(
                    f"Auction sale {auction.auction_number}" in row["detail"]
                    for row in sale_activity
                ),
                1,
            )
            self.assertEqual(client.get(memo_url).content, memo.content)
            if shortfall:
                from apps.tenant_apps.loans.services.current_state_payments import (
                    CurrentStatePaymentError,
                    void_current_state_payment,
                )

                loan.refresh_from_db()
                self.assertEqual(loan.current_balance.total_due, Decimal("45.00"))
                self.assertContains(
                    client.get(detail_url), "Collateral sold at auction"
                )
                self.assertNotContains(
                    client.get(detail_url), "Renew with or without a top-up"
                )
                self.assertNotContains(client.get(detail_url), "Collect and release")
                reminders_url = reverse(
                    "workspace_loans:pawn_loan_selected_action", args=[self.tenant.slug]
                )
                self.assertContains(
                    client.post(
                        reminders_url, {"action": "reminders", "loans": [loan.pk]}
                    ),
                    "Remove these loans from the selection",
                    status_code=400,
                )
                with self.assertRaisesMessage(
                    CurrentStatePaymentError, "Review the auction evidence"
                ):
                    void_current_state_payment(
                        payment.pk,
                        actor=self.actor,
                        reason="Test",
                        expected_revision=loan.current_balance.revision,
                    )
                debtor_payment = {
                    "action": "payment",
                    "payment-payment_date": receipt_date.isoformat(),
                    "payment-principal_paid": "45.00",
                    "payment-interest_paid": "0.00",
                    "payment-fees_paid": "0.00",
                    "payment-paid_by": "Borrower",
                    "payment-expected_revision": loan.current_balance.revision,
                }
                self.assertEqual(
                    client.post(detail_url, debtor_payment).status_code, 302
                )
                loan.refresh_from_db()
                self.assertEqual(loan.state, "CLOSED")
                self.assertEqual(loan.current_balance.total_due, 0)
                self.assertEqual(
                    loan.collateral_items.get().custody_state, "AUCTION_DISPOSED"
                )
                self.assertFalse(loan.releases.exists())
                return
            surplus_url = reverse(
                "workspace_loans:pawn_loan_auction_surplus",
                args=[self.tenant.slug, auction.pk],
            )
            self.assertContains(client.get(detail_url), surplus_url)
            self.assertContains(client.get(surplus_url), "Money order due by")
            money_order = {
                "action": "MONEY_ORDER_SENT",
                "occurred_on": (sale_date + timedelta(days=1)).isoformat(),
                "amount": "105.00",
                "reference": "=M-1",
                "confirmed": "on",
            }
            self.assertRedirects(client.post(surplus_url, money_order), surplus_url)
            self.assertRedirects(client.post(surplus_url, money_order), surplus_url)
            self.assertRedirects(
                client.post(
                    surplus_url,
                    money_order
                    | {
                        "action": "MONEY_ORDER_PAID",
                        "reference": "Confirmed delivery D-1",
                    },
                ),
                surplus_url,
            )
            self.assertContains(client.get(surplus_url), "Money order paid to borrower")
            self.assertEqual(
                loan.change_log.filter(event_kind="AUCTION_SURPLUS_RECORDED").count(), 2
            )
            self.assertEqual(client.get(memo_url).content, memo.content)
            if pending:
                from io import BytesIO
                from openpyxl import load_workbook

                from apps.tenant_apps.data_portability.simple_business_data import (
                    SHEETS,
                    export_simple_business_data,
                )
                from apps.tenant_apps.data_portability.simple_business_import import (
                    SimpleBusinessImportConfig,
                    SimpleBusinessImportError,
                    apply_simple_business_data,
                    preview_simple_business_data,
                )
                from apps.orgs.models import Company, Membership
                from apps.tenancy.context import (
                    without_workspace_context,
                    workspace_context,
                )
                from apps.tenancy.testing import start_workspace_trial
                from apps.tenant_apps.loans.tests.legacy_schedules import (
                    historical_schedules,
                )

                content = export_simple_business_data(
                    workspace_id=self.tenant.pk,
                    include_auction_evidence=True,
                )
                self.assertIn(
                    auction.auction_number,
                    preview_simple_business_data(content).auctions,
                )
                workbook = load_workbook(BytesIO(content))
                self.addCleanup(workbook.close)

                def first_row(sheet):
                    rows = workbook[sheet].values
                    keys, values = next(rows), next(rows)
                    return dict(zip(keys, values, strict=True))

                auction_row = first_row("Auctions")
                self.assertEqual(auction_row["auction_number"], auction.auction_number)
                self.assertEqual(auction_row["sale_date"], sale_date.isoformat())
                self.assertEqual(
                    auction_row["remittance_date"], receipt_date.isoformat()
                )
                self.assertEqual(auction_row["remittance_inr"], 625)
                self.assertEqual(auction_row["recovery_applied_inr"], 520)
                self.assertEqual(auction_row["surplus_inr"], 105)
                self.assertEqual(
                    auction_row["payment_id"], first_row("Payments")["payment_id"]
                )
                self.assertEqual(
                    first_row("Auction items")["collateral_id"],
                    str(loan.collateral_items.get().public_id),
                )
                self.assertEqual(first_row("Auction surplus")["reference"], "=M-1")
                self.assertEqual(workbook["Auction surplus"]["F2"].data_type, "s")
                bad = BytesIO()
                headers = {cell.value: cell.column for cell in workbook["Auctions"][1]}
                workbook["Auctions"].cell(2, headers["remittance_inr"], 624)
                workbook.save(bad)
                workbook["Auctions"].cell(2, headers["remittance_inr"], 625)
                bad_surplus = BytesIO()
                workbook["Auction surplus"]["C3"] = "CLAIM_PAID"
                workbook["Auction surplus"]["G3"] = "Fictional claimant"
                workbook.save(bad_surplus)
                source_license = loan.license
                source_series = loan.series
                role = self.actor.memberships.get(company=self.tenant).role
                with without_workspace_context():
                    target = Company.objects.create(
                        name="Auction exchange target",
                        schema_name="auction-exchange-target",
                        owner=self.actor,
                        creator=self.actor,
                    )
                    Membership.objects.create(
                        user=self.actor, company=target, role=role
                    )
                    start_workspace_trial(target)
                    with workspace_context(target.pk):
                        license = type(source_license).objects.create(
                            workspace=target,
                            name=source_license.name,
                            license_number=source_license.license_number,
                            issued_on=source_license.issued_on,
                            expires_on=source_license.expires_on,
                        )
                        series = type(source_series).objects.create(
                            license=license,
                            name=source_series.name,
                            code=source_series.code,
                        )
                        sequence = LoanNumberSequence.objects.create(
                            series=series,
                            document_kind="PAWN_LOAN",
                            prefix="PL-",
                            width=5,
                            maximum_number=10000,
                        )
                        historical_schedules()
                        config = SimpleBusinessImportConfig(workspace_id=target.pk)
                        with self.assertRaisesMessage(
                            SimpleBusinessImportError, "remittance does not match"
                        ):
                            apply_simple_business_data(
                                bad.getvalue(), config=config, actor=self.actor
                            )
                        with self.assertRaisesMessage(
                            SimpleBusinessImportError, "preceding evidence"
                        ):
                            apply_simple_business_data(
                                bad_surplus.getvalue(), config=config, actor=self.actor
                            )
                        self.assertFalse(
                            PawnLoan.objects.filter(workspace=target).exists()
                        )
                        self.assertFalse(
                            Party.objects.filter(workspace=target).exists()
                        )
                        sequence.refresh_from_db()
                        self.assertEqual(sequence.next_number, 1)
                        apply_simple_business_data(
                            content, config=config, actor=self.actor
                        )
                        restored = type(auction).objects.get(
                            auction_number=auction.auction_number,
                            workspace=target,
                        )
                        self.assertEqual(restored.loan.state, "CLOSED")
                        self.assertEqual(
                            restored.items.get().collateral_item.custody_state,
                            "AUCTION_DISPOSED",
                        )
                        self.assertEqual(
                            restored.current_state_remittance["payment_id"],
                            restored.loan.current_state_payments.get().pk,
                        )
                        self.assertEqual(
                            restored.current_state_remittance["reference"],
                            "Remittance R-1",
                        )
                        restored_content = export_simple_business_data(
                            workspace_id=target.pk, include_auction_evidence=True
                        )
                        restored_preview = preview_simple_business_data(
                            restored_content
                        )
                        self.assertEqual(
                            restored_preview.auctions[auction.auction_number][
                                "receipt"
                            ]["amount"],
                            "625.00",
                        )
                        self.assertEqual(
                            restored_preview.rows["Auction surplus"][0]["reference"],
                            "=M-1",
                        )
                        restored_daybook = get_owner_report(
                            section="cash_daybook",
                            as_of_date=receipt_date,
                            start_date=receipt_date,
                            query=restored.loan.loan_number,
                        )
                        self.assertEqual(restored_daybook["totals"][4], 625)
                        target_client = type(client)(target)
                        target_client.force_login(self.actor)
                        for route in (
                            "pawn_loan_auction_notice_pdf",
                            "pawn_loan_auction_recovery_pdf",
                        ):
                            response = target_client.get(
                                reverse(
                                    f"workspace_loans:{route}",
                                    args=[target.slug, restored.pk],
                                )
                            )
                            self.assertContains(
                                response,
                                "matching database and private media",
                                status_code=409,
                            )
                for sheet in set(workbook.sheetnames) - set(SHEETS):
                    del workbook[sheet]
                stripped = BytesIO()
                workbook.save(stripped)
                with self.assertRaisesMessage(
                    SimpleBusinessImportError, "was sold at auction"
                ):
                    preview_simple_business_data(stripped.getvalue())

    def test_auction_surplus_returns_demands_and_unclaimed_deposit(self):
        from uuid import uuid4

        from django.db import DatabaseError, connection, transaction

        from apps.tenant_apps.loans.models import PawnLoanAuction
        from apps.tenant_apps.loans.selectors.owner_reports import get_owner_report
        from apps.tenant_apps.loans.services.auction_surplus import (
            auction_surplus_position,
            record_auction_surplus,
        )
        from apps.tenant_apps.loans.services.pawn_auctions import PawnAuctionError

        auctions = []
        for ref in ("claim", "deposit"):
            loan = originate_current_state_loan(self.command(), actor=self.actor)
            auction = PawnLoanAuction.objects.create(
                workspace=self.tenant,
                loan=loan,
                state="COMPLETED",
                auction_number=f"SALE-{ref}",
                attempt_number=1,
                request_key=f"sale-{ref}",
                buyer_name="Fictional buyer",
                notice_date=self.today - timedelta(days=45),
                scheduled_date=self.today,
                completed_at=native.timezone.now(),
                recovery_amount=500,
                principal_amount=500,
                interest_amount=0,
                fee_amount=0,
                current_state_sale={
                    "effective_date": self.today.isoformat(),
                    "surplus": "105.00",
                },
            )
            auctions.append(auction)

        def record(auction, action, day, **overrides):
            data = {
                "occurred_on": day,
                "reference": f"Evidence for {action}",
                **overrides,
            }
            with patch(
                "django.utils.timezone.localdate",
                return_value=self.today + timedelta(days=200),
            ):
                return record_auction_surplus(
                    auction.pk, action=action, actor=self.actor, **data
                )

        claimed, unclaimed = auctions
        for auction in auctions:
            record(
                auction, "MONEY_ORDER_SENT", self.today + timedelta(days=1), amount=105
            )
        limit = auction_surplus_position(unclaimed)["demand_through"]
        next_day = limit + timedelta(days=1)
        with self.assertRaisesMessage(PawnAuctionError, "preceding evidence"):
            record(
                unclaimed, "DEPOSITED", next_day, amount=105, no_demand_confirmed=True
            )
        for auction in auctions:
            record(
                auction,
                "MONEY_ORDER_RETURNED",
                self.today + timedelta(days=10),
                amount=105,
            )
        record(claimed, "DEMAND_RECEIVED", limit, recipient="Verified holder")
        with self.assertRaisesMessage(PawnAuctionError, "recorded demand blocks"):
            record(claimed, "DEPOSITED", next_day, amount=105, no_demand_confirmed=True)
        with self.assertRaisesMessage(PawnAuctionError, "recipient must match"):
            record(
                claimed,
                "CLAIM_PAID",
                next_day,
                amount=105,
                recipient="Different holder",
            )
        record(claimed, "CLAIM_PAID", next_day, amount=105, recipient="Verified holder")
        self.assertEqual(auction_surplus_position(claimed)["outstanding"], 0)
        with self.assertRaisesMessage(PawnAuctionError, "full six-month"):
            record(unclaimed, "DEPOSITED", limit, amount=105, no_demand_confirmed=True)
        with self.assertRaisesMessage(
            PawnAuctionError, "Confirm the surplus is unpaid"
        ):
            record(unclaimed, "DEPOSITED", next_day, amount=105)
        deposit = record(
            unclaimed, "DEPOSITED", next_day, amount=105, no_demand_confirmed=True
        )
        with patch("django.utils.timezone.localdate", return_value=next_day):
            for auction, note in (
                (claimed, "Surplus paid to pawn-ticket holder"),
                (unclaimed, "Unclaimed surplus deposited with State Government"),
            ):
                cash_daybook = get_owner_report(
                    section="cash_daybook",
                    as_of_date=next_day,
                    start_date=next_day,
                    query=auction.loan.loan_number,
                )
                (row,) = cash_daybook["rows"]
                self.assertEqual(row["cells"][-1], note)
                self.assertEqual(cash_daybook["totals"][4:6], (0, 105))
            for offset, expected, note in (
                (1, (0, None), "when funds left"),
                (10, (None, 0), "refund date"),
            ):
                on = self.today + timedelta(days=offset)
                cash_daybook = get_owner_report(
                    section="cash_daybook",
                    as_of_date=on,
                    start_date=on,
                    query=unclaimed.loan.loan_number,
                )
                (row,) = cash_daybook["rows"]
                self.assertIn(note, row["cells"][-1])
                self.assertEqual(cash_daybook["totals"][4:6], expected)
        self.assertEqual(auction_surplus_position(unclaimed)["outstanding"], 0)
        self.assertNotIn(
            "AUTHORITY_NOTIFIED", auction_surplus_position(unclaimed)["events"]
        )
        record(unclaimed, "AUTHORITY_NOTIFIED", next_day)
        role = "surplus_guard_" + uuid4().hex[:12]
        with transaction.atomic(), connection.cursor() as cursor:
            cursor.execute(f"CREATE ROLE {role} NOLOGIN NOSUPERUSER NOBYPASSRLS")
            cursor.execute(f"GRANT USAGE ON SCHEMA public TO {role}")
            cursor.execute(f"GRANT SELECT, UPDATE ON loans_loanchangelog TO {role}")
            cursor.execute(f"SET LOCAL ROLE {role}")
            self.assertTrue(LoanChangeLog.objects.filter(pk=deposit.pk).exists())
            with (
                self.assertRaisesMessage(DatabaseError, "append only"),
                transaction.atomic(),
            ):
                LoanChangeLog.objects.filter(pk=deposit.pk).update(reason="Overwrite")
            cursor.execute("RESET ROLE")
            cursor.execute(f"DROP OWNED BY {role}")
            cursor.execute(f"DROP ROLE {role}")

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["current-state-origination"],
    )
    def test_owner_redeems_an_unsold_pledge_during_an_open_auction(self):
        from apps.tenant_apps.loans.models import (
            PawnLoanAuction,
            StatutoryAuctionNotice,
        )
        from apps.tenant_apps.loans.services.current_state_closure import (
            set_current_state_release_hold,
        )
        from apps.tenant_apps.loans.services.pawn_auctions import (
            PawnAuctionError,
            complete_pawn_loan_auction,
        )
        from apps.tenant_apps.loans.services.release_batches import (
            preview_release_batch,
        )

        self.start_active_trial()
        loan = originate_current_state_loan(self.command(), actor=self.actor)
        auction = PawnLoanAuction.objects.create(
            workspace=self.tenant,
            loan=loan,
            auction_number="AUC-REDEEM-1",
            attempt_number=1,
            request_key="redeem-auction",
            notice_date=self.today - timedelta(days=60),
            scheduled_date=self.today,
            state="IN_PROGRESS",
            created_by=self.actor,
        )
        notice = StatutoryAuctionNotice.objects.create(
            workspace=self.tenant,
            auction=auction,
            snapshot={"scheduled_date": self.today.isoformat()},
            snapshot_sha256="a" * 64,
            artifact="test/archive.pdf",
            artifact_sha256="b" * 64,
            request_key="redeem-catalogue",
            created_by=self.actor,
        )
        balance = loan.current_balance
        set_current_state_release_hold(
            loan.pk,
            actor=self.actor,
            held=True,
            reference="Order A-13",
            reason="Restricts delivery",
            expected_revision=balance.revision,
        )
        with self.assertRaisesMessage(PawnAuctionError, "Auction is on hold"):
            complete_pawn_loan_auction(
                auction.pk,
                recovery_amount=600,
                buyer_name="Test buyer",
                actor=self.actor,
            )
        balance.refresh_from_db()
        set_current_state_release_hold(
            loan.pk,
            actor=self.actor,
            held=False,
            reference="Order A-14",
            reason="Clears restriction",
            expected_revision=balance.revision,
        )
        preview = preview_release_batch(
            workspace=self.tenant, actor=self.actor, loan_ids=[loan.pk]
        )
        self.assertFalse(preview["ready"])
        self.assertTrue(preview["rows"][0]["needs_auction_clearance"])
        client = self.make_workspace_client()
        client.force_login(self.actor)
        detail_url = reverse(
            "workspace_loans:current_state_detail", args=[self.tenant.slug, loan.pk]
        )
        page = client.get(detail_url, {"tab": "payments", "action": "close"})
        self.assertContains(page, "Auction AUC-REDEEM-1 is open")
        data = {
            f"close-{field}": value
            for field, value in page.context["closure_form"].initial.items()
        } | {"action": "close", "close-borrower_handover_confirmed": "on"}
        self.assertContains(client.post(detail_url, data), "This field is required.")
        data["close-auction_clearance_reference"] = (
            "Auctioneer confirmed withdrawn unsold, call A-15"
        )
        self.assertContains(
            client.post(
                detail_url, data | {"close-expected_auction_id": auction.pk + 1}
            ),
            "Confirm that the pledge is unsold",
        )
        self.assertFalse(loan.releases.exists())
        self.assertFalse(loan.current_state_payments.exists())
        auction.refresh_from_db()
        self.assertEqual(auction.state, "IN_PROGRESS")
        finished = client.post(detail_url, data)
        release = loan.releases.get()
        self.assertRedirects(
            finished,
            f"{detail_url}?tab=documents&release={release.pk}#release-complete",
        )
        auction.refresh_from_db()
        self.assertEqual(auction.state, "CANCELLED")
        self.assertEqual(auction.cancellation_reason, "Redeemed before sale")
        self.assertEqual(auction.statutory_notice.pk, notice.pk)
        self.assertIsNone(auction.recovery_amount)
        self.assertEqual(loan.collateral_items.get().custody_state, "WITH_CUSTOMER")
        audit = loan.change_log.get(event_kind="AUCTION_CANCELLED")
        self.assertEqual(audit.metadata["release_id"], release.pk)
        self.assertEqual(
            audit.metadata["clearance_reference"],
            data["close-auction_clearance_reference"],
        )
        with self.assertRaisesMessage(PawnAuctionError, "Only an auction in progress"):
            complete_pawn_loan_auction(
                auction.pk,
                recovery_amount=600,
                buyer_name="Test buyer",
                actor=self.actor,
            )

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["current-state-origination"],
    )
    def test_owner_ui_releases_ownership_claim_after_every_notice_window(self):
        self.start_active_trial()
        loan = originate_current_state_loan(self.command(), actor=self.actor)
        release_date = self.today + timedelta(days=22)
        url = reverse(
            "workspace_loans:current_state_detail", args=[self.tenant.slug, loan.pk]
        )
        client = self.make_workspace_client()
        client.force_login(self.actor)
        with patch("django.utils.timezone.localdate", return_value=release_date):
            page = client.get(url, {"tab": "payments", "action": "close"})
            self.assertContains(page, "Release to a person claiming ownership")
            data = {
                f"ownership-{field}": value
                for field, value in page.context[
                    "ownership_closure_form"
                ].initial.items()
            } | {
                "action": "close-ownership",
                "ownership-name": "Documented claimant",
                "ownership-declaration_reference": "Declaration O-21",
                "ownership-ownership_handover_confirmed": "on",
                "ownership-borrower-registered_post_reference": "Post O-22",
                "ownership-borrower-posted_on": (
                    self.today + timedelta(days=1)
                ).isoformat(),
                "ownership-borrower-expected_delivery_on": (
                    self.today + timedelta(days=3)
                ).isoformat(),
                "ownership-others-TOTAL_FORMS": "0",
                "ownership-others-INITIAL_FORMS": "0",
            }
            add = client.post(url, data | {"add_claimant_notice": "1"})
            self.assertContains(add, 'name="ownership-others-0-recipient"')
            self.assertFalse(loan.releases.exists())
            data.update(
                {
                    "ownership-others-TOTAL_FORMS": "1",
                    "ownership-others-0-recipient": "Other claimant",
                    "ownership-others-0-registered_post_reference": "Post O-23",
                    "ownership-others-0-posted_on": (
                        self.today + timedelta(days=5)
                    ).isoformat(),
                    "ownership-others-0-expected_delivery_on": (
                        self.today + timedelta(days=8)
                    ).isoformat(),
                }
            )
            self.assertContains(client.post(url, data), "Notice to Other claimant:")
            self.assertFalse(loan.releases.exists())
            data["ownership-others-0-expected_delivery_on"] = (
                self.today + timedelta(days=7)
            ).isoformat()
            finished = client.post(url, data)
            release = loan.releases.get()
            self.assertRedirects(
                finished, f"{url}?tab=documents&release={release.pk}#release-complete"
            )
            snapshot = release.valuation_snapshot["ownership_handover"]
            self.assertEqual(
                snapshot["borrower_notice"]["registered_post_reference"], "Post O-22"
            )
            self.assertEqual(
                snapshot["claimant_notices"],
                [
                    {
                        "recipient": "Other claimant",
                        "registered_post_reference": "Post O-23",
                        "posted_on": data["ownership-others-0-posted_on"],
                        "expected_delivery_on": data[
                            "ownership-others-0-expected_delivery_on"
                        ],
                    }
                ],
            )
            self.assertEqual(loan.collateral_items.get().custody_state, "WITH_CUSTOMER")
            memo_url = reverse(
                "workspace_loans:pawn_release_memo_pdf",
                args=[self.tenant.slug, release.pk],
            )
            memo = client.get(memo_url)
            self.assertEqual(memo.status_code, 200)
            import fitz

            with fitz.open(stream=memo.content, filetype="pdf") as pdf:
                text = " ".join(" ".join(page.get_text() for page in pdf).split())
            self.assertIn("Declaration O-21", text)
            self.assertIn("Registered-post notices: 2", text)
            self.assertEqual(client.get(memo_url).content, memo.content)

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["current-state-origination"],
    )
    def test_owner_ui_releases_to_assignee_after_borrower_confirmation(self):
        self._owner_ui_completes_loan_journey(
            assignment={"borrower_confirmation_reference": "Confirmation A-21"}
        )

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["current-state-origination"],
    )
    def test_owner_ui_releases_to_assignee_after_postal_window(self):
        self._owner_ui_completes_loan_journey(
            assignment={
                "registered_post_reference": "Postal receipt A-22",
                "posted_on": (self.today - timedelta(days=17)).isoformat(),
                "expected_delivery_on": (self.today - timedelta(days=15)).isoformat(),
            }
        )

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["current-state-origination"],
    )
    def test_owner_ui_releases_to_representative_with_court_order(self):
        self._owner_ui_completes_loan_journey(
            representative={"court_order_reference": "Order R-23"}
        )

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["current-state-origination"],
    )
    def test_owner_ui_releases_to_representative_with_declaration_and_bond(self):
        self._owner_ui_completes_loan_journey(
            representative={
                "declaration_reference": "Declaration R-24",
                "bond_reference": "Bond R-25",
            }
        )

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["current-state-origination"],
    )
    def test_owner_ui_issues_chronological_ticket_and_releases_loan(self):
        from django.db import IntegrityError, transaction

        from apps.tenant_apps.loans.domain.series_numbering import TicketNumberError
        from apps.tenant_apps.loans.services.chronological_issuance import (
            enable_chronological_tickets,
        )
        from apps.tenant_apps.loans.services.license_series import (
            LicenseSeriesError,
            configure_sequence,
        )

        with self.assertRaisesMessage(TicketNumberError, "Reconcile"):
            enable_chronological_tickets(self.loan.series, minimum=1, actor=self.actor)
        with transaction.atomic():
            PawnLoan.objects.filter(pk=self.loan.pk).update(sequence_number=2)
            with self.assertRaisesMessage(
                TicketNumberError, "existing printed tickets"
            ):
                enable_chronological_tickets(
                    self.loan.series, minimum=1, actor=self.actor
                )
            transaction.set_rollback(True)
        PawnLoan.objects.filter(pk=self.loan.pk).update(sequence_number=1)
        sequence = enable_chronological_tickets(
            self.loan.series, minimum=1, actor=self.actor
        )
        before = sequence.next_number
        self._owner_ui_completes_loan_journey(sequence_number=4, collect_as_agent=True)
        sequence.refresh_from_db()
        self.assertEqual(sequence.next_number, before)
        released = PawnLoan.objects.get(sequence_number=4, state="CLOSED")
        from apps.tenant_apps.loans.selectors.operations import _sequence_health

        ticket_row = next(
            row
            for row in _sequence_health([self.loan.license])
            if row.series.pk == self.loan.series_id and row.document_kind == "PAWN_LOAN"
        )
        self.assertEqual(ticket_row.status, "READY")
        self.assertEqual(
            ticket_row.next_value, f"{sequence.prefix}{6:0{sequence.width}d}"
        )
        self.assertEqual(ticket_row.remaining, sequence.maximum_number - 3)
        with (
            self.assertRaisesMessage(IntegrityError, "identity cannot be changed"),
            transaction.atomic(),
        ):
            PawnLoan.objects.filter(pk=released.pk).update(sequence_number=None)
        with patch(
            "django.utils.timezone.localdate",
            return_value=self.today + timedelta(days=1),
        ):
            earlier = originate_current_state_loan(self.command(), actor=self.actor)
        self.assertEqual(earlier.sequence_number, 2)
        with self.assertRaisesMessage(LicenseSeriesError, "prefix and padding"):
            configure_sequence(
                series=self.loan.series,
                document_kind="PAWN_LOAN",
                prefix="OTHER-",
                actor=self.actor,
            )

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["current-state-origination"],
    )
    def test_chronological_setup_configures_ticket_and_release_ranges_independently(
        self,
    ):
        from dataclasses import replace

        self.start_active_trial()
        client = self.make_workspace_client()
        client.force_login(self.actor)
        create_url = reverse(
            "workspace_loans:series_create",
            args=[self.tenant.slug, self.loan.license_id],
        )
        page = client.get(create_url)
        self.assertContains(page, "First ticket number")
        self.assertNotContains(page, 'name="live_start_date"')
        payload = {
            "name": "New chronological register",
            "code": "C",
            "is_active": "on",
            "pawn_loan_prefix": "C-",
            "number_width": 4,
            "minimum_number": 105,
            "maximum_number": 110,
            "release_prefix": "CR-",
            "release_number_width": 6,
            "release_maximum_number": 300,
        }
        invalid = client.post(create_url, payload | {"minimum_number": 111})
        self.assertContains(invalid, "First ticket number cannot exceed")
        self.assertFalse(LoanSeries.objects.filter(code="C").exists())
        self.assertEqual(client.post(create_url, payload).status_code, 302)
        series = LoanSeries.objects.get(code="C")
        sequence = series.number_sequences.get(document_kind="PAWN_LOAN")
        release = series.number_sequences.get(document_kind="PAWN_LOAN_RELEASE")
        self.assertTrue(sequence.chronological)
        self.assertEqual((sequence.minimum_number, sequence.maximum_number), (105, 110))
        self.assertIsNone(sequence.starting_number)
        self.assertEqual((release.width, release.maximum_number), (6, 300))
        loan = originate_current_state_loan(
            replace(self.command(), series_id=series.pk), actor=self.actor
        )
        self.assertEqual((loan.loan_number, loan.sequence_number), ("C-0105", 105))
        edit_url = reverse(
            "workspace_loans:series_update", args=[self.tenant.slug, series.pk]
        )
        page = client.get(edit_url)
        self.assertContains(page, "Tickets used: 1 of 6")
        self.assertTrue(page.context["form"].fields["pawn_loan_prefix"].disabled)
        self.assertTrue(page.context["form"].fields["number_width"].disabled)
        denied = client.post(edit_url, payload | {"minimum_number": 106})
        self.assertContains(denied, "minimum would exclude an issued ticket")
        denied = client.post(
            edit_url, payload | {"minimum_number": 1, "maximum_number": 104}
        )
        self.assertContains(denied, "maximum would exclude an issued ticket")

        # An old paper boundary remains evidence and does not own the new range.
        LoanNumberSequence.objects.filter(pk=sequence.pk).update(
            starting_number=500, live_start_date=self.today, next_number=550
        )
        self.assertEqual(
            client.post(
                edit_url, payload | {"maximum_number": 108, "is_active": ""}
            ).status_code,
            302,
        )
        sequence.refresh_from_db()
        release.refresh_from_db()
        loan.refresh_from_db()
        self.assertEqual((sequence.maximum_number, sequence.next_number), (108, 550))
        self.assertEqual(
            (release.width, release.maximum_number, release.next_number), (6, 300, 1)
        )
        self.assertEqual(loan.loan_number, "C-0105")
        self.assertContains(
            client.get(edit_url), "This register is closed to new loans."
        )

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["current-state-origination"],
    )
    def test_distinct_licences_can_issue_and_renew_the_same_printed_ticket(self):
        from dataclasses import replace

        import fitz

        from apps.tenant_apps.data_portability.tests.test_loan_archive import document
        from apps.tenant_apps.loans.domain.series_numbering import TicketNumberError
        from apps.tenant_apps.loans.services.archive import accept_evidence
        from apps.tenant_apps.loans.services.current_state_renewal import (
            preview_current_state_renewal,
            renew_current_state_loan,
        )
        from apps.tenant_apps.loans.services.history_contract import digest
        from apps.tenant_apps.loans.services.license_series import (
            create_configured_series,
        )

        self.start_active_trial()
        command = self.command()
        sources = []
        from copy import copy
        from apps.tenant_apps.loans import models as m

        other = copy(self.loan.license)
        other.pk = None
        other.license_number = "SECOND"
        other.save(force_insert=True)
        for model in (m.PawnLoanEconomicPolicy, m.PawnMetalInterestRatePolicy):
            for setting in model.objects.filter(license=self.loan.license):
                setting.pk = None
                setting.license = other
                setting.save(force_insert=True)
        for code, licence in (("EAST", self.loan.license), ("WEST", other)):
            series = create_configured_series(
                license=licence,
                name=f"{code.title()} register",
                code=code,
                is_active=True,
                pawn_loan_prefix="S-",
                release_prefix=f"{code}-R-",
                number_width=4,
                minimum_number=1,
                maximum_number=99,
                actor=self.actor,
            )
            sources.append(
                originate_current_state_loan(
                    replace(
                        command,
                        license_id=licence.pk,
                        series_id=series.pk,
                        product_version_id=None,
                    ),
                    actor=self.actor,
                )
            )
        east, west = sources
        self.assertEqual((east.loan_number, west.loan_number), ("S-0001", "S-0001"))
        with self.assertRaisesMessage(TicketNumberError, "already in use"):
            originate_current_state_loan(
                replace(command, series_id=east.series_id),
                sequence_number=1,
                actor=self.actor,
            )
        evidence = document()
        evidence["facts"]["loan_number"] = "S-0003"
        accept_evidence(
            workspace_id=self.tenant.pk,
            actor=self.actor,
            document=evidence,
            expected_sha256=digest(evidence),
            confirmed=True,
        )
        with self.assertRaisesMessage(
            TicketNumberError, "retained in historical evidence"
        ):
            originate_current_state_loan(
                replace(command, license_id=west.license_id, series_id=west.series_id),
                sequence_number=3,
                actor=self.actor,
            )

        client = self.make_workspace_client()
        client.force_login(self.actor)
        url = reverse("workspace_loans:pawn_loan_list", args=[self.tenant.slug])
        search = client.get(url, {"q": "S-0001"})
        self.assertContains(search, "East register (EAST)")
        self.assertContains(search, "West register (WEST)")
        match = client.get(url, {"q": "S-0001", "series": east.series_id})
        self.assertContains(match, f'data-loan-capabilities="{east.pk}"')
        self.assertNotContains(match, f'data-loan-capabilities="{west.pk}"')

        for source in sources:
            ticket_url = reverse(
                "workspace_loans:pawn_loan_ticket_pdf",
                args=[self.tenant.slug, source.pk],
            )
            ticket = client.get(ticket_url)
            self.assertEqual(ticket.status_code, 200, ticket.content[:200])
            with fitz.open(stream=ticket.content, filetype="pdf") as pdf:
                printed = " ".join(page.get_text() for page in pdf)
            self.assertIn(source.loan_number, printed)
            self.assertIn(source.series.pawn_display_name, printed)
            self.assertEqual(client.get(ticket_url).content, ticket.content)

            terms = {
                "top_up": Decimal("100"),
                "series_id": source.series_id,
                "tenure_months": 6,
            }
            review = preview_current_state_renewal(source, actor=self.actor, **terms)
            renewal = renew_current_state_loan(
                source.pk,
                actor=self.actor,
                expected_revision=review.revision,
                product_version_id=review.command.product_version_id,
                **terms,
            )
            self.assertEqual(renewal.successor_loan.loan_number, "S-0002")
        self.assertEqual(
            PawnLoanRenewal.objects.filter(source_loan__in=sources)
            .values("renewal_number")
            .distinct()
            .count(),
            2,
        )

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["current-state-origination"],
    )
    def test_delayed_entry_uses_ordinary_review_and_replay(self):
        from django.utils import timezone
        from apps.tenant_apps.loans.services.license_series import (
            create_configured_series,
        )

        self.start_active_trial()
        day = self.today - timedelta(days=20)
        license_ = self.loan.license
        type(license_).objects.filter(pk=license_.pk).update(issued_on=day)
        license_.refresh_from_db()
        type(self.loan.product_version).objects.filter(
            pk=self.loan.product_version_id
        ).update(
            available_from=self.today,
            maximum_tenor_months=12,
        )
        series = create_configured_series(
            license=license_,
            name="Earlier book",
            code="H",
            is_active=True,
            pawn_loan_prefix="H-",
            release_prefix="HR-",
            number_width=4,
            minimum_number=1,
            maximum_number=100,
            actor=self.actor,
        )
        from apps.tenant_apps.loans.services import (
            create_pawn_metal_interest_rate_policy,
        )

        create_pawn_metal_interest_rate_policy(
            workspace=self.tenant,
            license=license_,
            metal="SILVER",
            monthly_interest_rate=Decimal("3"),
            effective_from=self.today,
            actor=self.actor,
        )
        borrower = Party.objects.create(display_name="Earlier agreement borrower")
        client = self.make_workspace_client()
        client.force_login(self.actor)
        url = reverse("workspace_slug_loan_create", args=[self.tenant.slug])
        entry = client.get(url, {"series": series.pk})
        self.assertNotContains(entry, 'name="collateral-0-agreed_monthly_rate"')
        self.assertEqual(entry.context["form"]["sequence_number"].value(), 1)
        data = {
            "borrower": borrower.pk,
            "series": series.pk,
            "loan_date": day.isoformat(),
            "sequence_number": "7",
            "tenure_months": "15",
            "submission_token": entry.context["submission_token"],
            "collateral-TOTAL_FORMS": "2",
            "collateral-INITIAL_FORMS": "0",
        }
        for index, (metal, amount, rate) in enumerate(
            (
                ("GOLD", "400", "1.234567"),
                ("SILVER", "100", "0"),
            )
        ):
            data.update(
                {
                    f"collateral-{index}-{key}": value
                    for key, value in {
                        "description": f"{metal.title()} pledge",
                        "quantity": "1",
                        "metal": metal,
                        "gross_weight": "2",
                        "net_weight": "1.8",
                        "purity_percentage": "90",
                        "allocated_principal": amount,
                        "latest_appraised_value": "1000",
                        "interest_rate_override": rate,
                        "interest_override_reason": "Original agreed rate",
                    }.items()
                }
            )

        preview = client.post(
            url, data | {"action": "entry_change", "suggested_sequence_number": "1"}
        )
        self.assertNotContains(preview, "Accepted balance")
        self.assertNotContains(preview, "Original interest calculation rules")
        self.assertContains(preview, "Issue-date range for")
        self.assertContains(preview, 'name="collateral-1-interest_rate_override"')
        self.assertContains(preview, "data-valuation-preflight=")
        self.assertEqual(preview.context["form"]["tenure_months"].value(), "15")
        self.assertEqual(preview.context["form"]["sequence_number"].value(), "7")
        self.assertEqual(preview.context["suggested_sequence_number"], "")
        date_first = client.post(
            url,
            data
            | {
                "action": "entry_change",
                "sequence_number": "1",
                "suggested_sequence_number": "1",
            },
        )
        self.assertEqual(date_first.context["form"]["sequence_number"].value(), "1")
        self.assertEqual(date_first.context["suggested_sequence_number"], "1")
        self.assertNotContains(date_first, "Next loan number preview")
        legacy_register = client.post(
            url,
            data
            | {
                "action": "entry_change",
                "series": self.loan.series_id,
                "sequence_number": "1",
                "suggested_sequence_number": "1",
            },
        )
        self.assertNotContains(legacy_register, 'name="sequence_number"')
        self.assertContains(legacy_register, "Automatic ticket number")

        data.update(action="complete", confirmed="on")
        for field in (
            "accepted_balance_date",
            "accepted_principal",
            "initial_interest",
            "initial_fees",
        ):
            self.assertNotContains(preview, f'name="{field}"')
        rejected = client.post(
            url, data | {"collateral-0-interest_rate_override": "101"}
        )
        self.assertContains(rejected, "Enter a monthly percentage from 0 to 100")
        self.assertContains(
            client.post(url, data | {"accepted_principal": "375"}),
            "Use historical import",
        )
        self.assertFalse(PawnLoan.objects.filter(series=series).exists())
        data["payout_review"] = self._live_payout_review(client, data)
        for _ in range(2):
            saved = client.post(url, data)
            self.assertEqual(saved.status_code, 302)
        loan = PawnLoan.objects.get(series=series)
        self.assertEqual(
            (loan.state, loan.loan_date, loan.loan_number), ("ACTIVE", day, "H-0007")
        )
        self.assertEqual(timezone.localdate(loan.created_at), self.today)
        self.assertEqual(loan.current_balance.position_date, day)
        self.assertEqual(loan.current_balance.total_due, 500)
        self.assertEqual(loan.agreed_interest_terms["interest_method"], "SIMPLE")
        self.assertEqual(
            list(
                loan.collateral_items.order_by("pk").values_list(
                    "monthly_interest_rate", flat=True
                )
            ),
            [Decimal("1.234567"), Decimal("0")],
        )
        self.assertEqual(
            loan.collateral_items.filter(custody_state="IN_VAULT").count(), 2
        )
        payout = loan.change_log.get(metadata__payout__isnull=False).metadata["payout"]
        self.assertEqual(payout["date"], day.isoformat())
        self.assertEqual(
            Decimal(payout["net_cash"]),
            500 - loan.advance_interest_deducted - loan.fees_deducted_at_payout,
        )
        self.assertFalse(loan.current_state_payments.exists())
        from apps.tenant_apps.loans.services.current_state_payoff import (
            suggest_current_state_interest,
        )

        projected = suggest_current_state_interest(
            loan, loan.current_balance, payoff_date=self.today
        )
        record_current_state_payment(
            loan.pk,
            actor=self.actor,
            payment_date=self.today,
            principal_paid=100,
            expected_revision=1,
        )
        loan.refresh_from_db()
        self.assertEqual(loan.current_balance.principal_outstanding, 400)
        self.assertEqual(loan.current_balance.interest_outstanding, projected)

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["current-state-origination"],
    )
    def test_existing_recorded_agreements_keep_unknown_and_confirmed_payouts(self):
        import fitz
        from dataclasses import replace
        from apps.tenant_apps.loans.selectors.owner_reports import get_owner_report
        from apps.tenant_apps.loans.services.license_series import (
            create_configured_series,
        )

        self.start_active_trial()
        day = self.today - timedelta(days=20)
        license_ = self.loan.license
        type(license_).objects.filter(pk=license_.pk).update(issued_on=day)
        license_.refresh_from_db()
        series = create_configured_series(
            license=license_,
            name="Earlier book",
            code="H",
            is_active=True,
            pawn_loan_prefix="H-",
            release_prefix="HR-",
            number_width=4,
            minimum_number=1,
            maximum_number=100,
            actor=self.actor,
        )
        client = self.make_workspace_client()
        client.force_login(self.actor)
        original = self.command()
        terms = {
            "interest_method": "COMPOUND",
            "minimum_first_month": False,
            "partial_month_method": "SLAB",
            "partial_month_cutoff_days": 12,
            "partial_month_lower_fraction": "0.5",
            "capitalization_interval_periods": 6,
            "rounding_method": "PER_ACCRUAL_PERIOD",
            "currency_quantum": "0.01",
            "advance_interest_periods": 0,
        }
        command = replace(
            original,
            series_id=series.pk,
            product_version_id=None,
            loan_date=day,
            tenure_months=15,
            use_recorded_terms=True,
            agreed_interest_terms=terms,
            advance_interest_deducted=Decimal("0"),
            fees_deducted_at_payout=Decimal("17.25"),
            collateral=tuple(
                replace(
                    original.collateral[0],
                    metal=metal,
                    allocated_principal=Decimal(amount),
                    agreed_monthly_rate=Decimal(rate),
                )
                for metal, amount, rate in (
                    ("GOLD", "400", "1.234567"),
                    ("SILVER", "100", "0"),
                )
            ),
        )
        opening = dict(
            actor=self.actor,
            accepted_principal=375,
            accepted_balance_date=self.today,
            initial_interest=Decimal("12.35"),
            initial_fees=0,
        )
        loan = originate_current_state_loan(command, sequence_number=7, **opening)
        saved_url = reverse(
            "workspace_loans:current_state_detail", args=[self.tenant.slug, loan.pk]
        )
        self.assertEqual(
            (loan.loan_number, loan.loan_date, loan.tenure_months), ("H-0007", day, 15)
        )
        self.assertEqual(loan.principal_amount, 500)
        self.assertEqual(loan.monthly_interest_rate, Decimal("0.987654"))
        self.assertEqual(loan.advance_interest_deducted, 0)
        self.assertEqual(loan.fees_deducted_at_payout, Decimal("17.25"))
        report = get_owner_report(
            section="cash_daybook",
            as_of_date=day,
            start_date=day,
            query=loan.loan_number,
        )
        self.assertIsNone(report["totals"][5])
        self.assertIn(
            (
                "Known original principal backed by a confirmed payout (INR)",
                Decimal("0"),
                1,
            ),
            report["details"],
        )
        self.assertIn(
            "payout and deductions are unconfirmed", report["rows"][0]["cells"][-1]
        )
        register = client.get(
            reverse("workspace_loans:pledge_book_preview", args=[self.tenant.slug]),
            {
                "license": loan.license_id,
                "series": loan.series_id,
                "start": day,
                "end": day,
                "cutoff": self.today,
            },
        )
        self.assertContains(register, "H-0007")
        self.assertContains(
            register, "Original cash payout and deductions are unconfirmed"
        )
        self.assertNotContains(register, "Original net cash paid")
        self.assertContains(client.get(saved_url), "Original payout deductions")
        self.assertContains(client.get(saved_url), "Agreed interest calculation rules")
        self.assertEqual(
            loan.agreed_interest_terms,
            {
                "interest_method": "COMPOUND",
                "minimum_first_month": False,
                "partial_month_method": "SLAB",
                "partial_month_cutoff_days": 12,
                "partial_month_lower_fraction": "0.5",
                "capitalization_interval_periods": 6,
                "rounding_method": "PER_ACCRUAL_PERIOD",
                "currency_quantum": "0.01",
                "advance_interest_periods": 0,
            },
        )
        self.assertEqual(
            list(
                loan.collateral_items.order_by("pk").values_list(
                    "allocated_principal", "monthly_interest_rate"
                )
            ),
            [(Decimal("400"), Decimal("1.234567")), (Decimal("100"), Decimal("0"))],
        )
        self.assertEqual(loan.current_balance.total_due, Decimal("387.35"))
        self.assertEqual(loan.current_balance.position_date, self.today)
        compound_detail = reverse(
            "workspace_loans:current_state_detail",
            args=[self.tenant.slug, loan.pk],
        )
        self.assertContains(
            client.get(compound_detail, {"payoff_date": self.today.isoformat()}),
            "Confirm outstanding interest from the compound agreement",
        )
        self.assertFalse(PawnLoanEvent.objects.filter(loan=loan).exists())
        self.assertFalse(PawnLoanPayment.objects.filter(loan=loan).exists())
        self.assertTrue(
            LoanChangeLog.objects.filter(
                loan=loan, metadata__recorded_agreement=True
            ).exists()
        )
        self.assertEqual(PawnLoan.objects.filter(series=series).count(), 1)
        record_current_state_payment(
            loan.pk,
            actor=self.actor,
            payment_date=self.today,
            principal_paid=25,
            expected_revision=loan.current_balance.revision,
        )
        self.assertEqual(PawnLoanPayment.objects.get(loan=loan).principal_paid, 25)
        self.assertEqual(
            PawnLoanCurrentBalance.objects.get(loan=loan).total_due, Decimal("362.35")
        )

        older = originate_current_state_loan(
            replace(
                command,
                agreed_interest_terms=terms
                | dict(
                    interest_method="SIMPLE",
                    capitalization_interval_periods=None,
                    advance_interest_periods=1,
                ),
                advance_interest_deducted=Decimal("4.94"),
            ),
            historical_net_payout=Decimal("477.81"),
            sequence_number=8,
            **opening,
        )
        older_detail = reverse(
            "workspace_loans:current_state_detail", args=[self.tenant.slug, older.pk]
        )
        origin = older.change_log.get(event_kind="CURRENT_STATE_ORIGINATED")
        self.assertEqual(origin.metadata["payout"]["date"], day.isoformat())
        self.assertEqual(
            Decimal(origin.metadata["payout"]["net_cash"]), Decimal("477.81")
        )
        self.assertEqual(
            older.change_log.filter(metadata__payout__isnull=False).count(), 1
        )
        saved_loan = client.get(older_detail)
        self.assertContains(saved_loan, "Actual cash paid at issue")
        self.assertContains(saved_loan, "477.81")
        self.assertNotContains(saved_loan, "Cancel mistaken issuance")
        report = get_owner_report(
            section="cash_daybook",
            as_of_date=day,
            start_date=day,
            query=older.loan_number,
        )
        self.assertEqual(report["totals"][5], Decimal("477.81"))
        self.assertEqual(report["rows"][0]["cells"][1], day)
        today_report = get_owner_report(
            section="cash_daybook",
            as_of_date=self.today,
            start_date=self.today,
            query=older.loan_number,
        )
        self.assertFalse(today_report["rows"])
        register_pdf = client.get(
            reverse("workspace_loans:pledge_book_preview", args=[self.tenant.slug]),
            {
                "license": older.license_id,
                "series": older.series_id,
                "start": day,
                "end": day,
                "cutoff": self.today,
                "layout": "facing_a4",
                "format": "pdf",
            },
        )
        self.assertEqual(register_pdf.status_code, 200)
        with fitz.open(stream=register_pdf.content, filetype="pdf") as document:
            printed = " ".join(" ".join(sheet.get_text().split()) for sheet in document)
        self.assertIn("H-0008", printed)
        self.assertRegex(printed, r"Original net cash paid.{0,18}477\.81")
        page = client.get(older_detail, {"tab": "payments"})
        self.assertContains(
            page, "Use the accepted balance for future payoff estimates"
        )
        first, second = older.collateral_items.order_by("pk")
        position = {
            "action": "confirm-interest",
            "interest-position_date": self.today.isoformat(),
            "interest-interest_outstanding": "12.35",
            "interest-reason": "Confirmed against the paper balance",
            "interest-expected_revision": older.current_balance.revision,
            f"interest-principal_{first.pk}": "274",
            f"interest-period_principal_{first.pk}": "400",
            f"interest-advance_remaining_{first.pk}": "0",
            f"interest-principal_{second.pk}": "100",
            f"interest-period_principal_{second.pk}": "100",
            f"interest-advance_remaining_{second.pk}": "0",
        }
        self.assertContains(
            client.post(older_detail, position),
            "Item principal must add up to the accepted principal balance",
        )
        self.assertIsNone(older.current_balance.interest_position)
        position[f"interest-principal_{first.pk}"] = "275"
        self.assertEqual(client.post(older_detail, position).status_code, 302)
        balance = older.current_balance
        balance.refresh_from_db()
        self.assertEqual(balance.total_due, Decimal("387.35"))
        self.assertFalse(older.current_state_payments.exists())
        self.assertEqual(
            older.change_log.get(event_kind="CURRENT_STATE_CORRECTED").metadata[
                "interest_position_after"
            ],
            balance.interest_position,
        )
        from apps.tenant_apps.loans.domain.monthly_contract import anniversary

        quote = client.get(
            older_detail, {"payoff_date": anniversary(day, 2).isoformat()}
        )
        self.assertEqual(quote.context["estimated_payoff"], Decimal("390.75"))

    def test_copying_dated_scopes_preserves_effective_terms_and_missing_rates(self):
        from dataclasses import replace

        from django.core.exceptions import ValidationError
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        from apps.tenant_apps.loans.management.commands.check_pawn_lending_defaults import (
            lending_defaults_inventory,
        )
        from apps.tenant_apps.loans.models import PawnLoanFeePolicy
        from apps.tenant_apps.loans.services.current_lending_settings import (
            resolve_current_lending_defaults,
            save_current_lending_defaults,
        )
        from apps.tenant_apps.loans.services.economic_policies import (
            create_pawn_loan_economic_policy,
            create_pawn_metal_interest_rate_policy,
        )

        self.start_active_trial()
        create_pawn_loan_economic_policy(
            workspace=self.tenant,
            default_tenure_months=12,
            valuation_method="LATEST_APPRAISAL",
            maximum_ltv_ratio=Decimal("0.75"),
            effective_from=self.today,
            actor=self.actor,
        )
        create_pawn_metal_interest_rate_policy(
            workspace=self.tenant,
            metal="GOLD",
            monthly_interest_rate=Decimal("1.5"),
            effective_from=self.today,
            actor=self.actor,
        )
        create_pawn_loan_economic_policy(
            workspace=self.tenant,
            license=self.loan.license,
            series=self.loan.series,
            default_tenure_months=None,
            valuation_method="LATEST_APPRAISAL",
            maximum_ltv_ratio=Decimal("0.8"),
            effective_from=self.today,
            actor=self.actor,
        )
        for license, value in (
            (None, Decimal("10")),
            (self.loan.license, Decimal("15")),
        ):
            PawnLoanFeePolicy.objects.create(
                workspace=self.tenant,
                license=license,
                code="COPY-REVIEW",
                name="Processing fee",
                calculation_type="FIXED",
                value=value,
                effective_from=self.today,
            )

        def issue():
            return originate_current_state_loan(
                replace(self.command(), product_version_id=None), actor=self.actor
            )

        def agreement(loan):
            return (
                loan.product_version_id,
                loan.principal_amount,
                loan.monthly_interest_rate,
                loan.tenure_months,
                loan.agreed_interest_terms,
                loan.advance_interest_deducted,
                loan.fees_deducted_at_payout,
            )

        earlier = issue()
        snapshot = agreement(earlier)
        self.assertEqual(earlier.fees_deducted_at_payout, Decimal("15"))
        issued_reference = earlier.loan_number
        scopes = [
            dict(license_id=None, series_id=None),
            dict(license_id=self.loan.license_id, series_id=None),
            dict(license_id=self.loan.license_id, series_id=self.loan.series_id),
        ]
        before = [
            resolve_current_lending_defaults(workspace_id=self.tenant.pk, **scope)
            for scope in scopes
        ]
        inventory_before = lending_defaults_inventory(self.tenant.pk)
        self.assertTrue(
            all(
                set(row["dated_fallback_fields"]) == set(row["effective_values"])
                for row in inventory_before
            )
        )
        audited_scopes = [
            {"license_id": row["license_id"], "series_id": row["series_id"]}
            for row in inventory_before
        ]
        for scope in scopes:
            self.assertIn(scope, audited_scopes)
        for scope, previous in zip(scopes, before, strict=True):
            original = resolve_current_lending_defaults(
                workspace_id=self.tenant.pk, **scope
            )
            self.assertEqual(original.values, previous.values)
            migrated = save_current_lending_defaults(
                workspace=self.tenant,
                actor=self.actor,
                overrides=original.local_values,
                expected_revision=original.revision,
                **scope,
            )
            self.assertEqual(migrated.values, previous.values)
            self.assertEqual(migrated.sources, previous.sources)

        inventory_after = lending_defaults_inventory(self.tenant.pk)
        self.assertTrue(
            all(not row["dated_fallback_fields"] for row in inventory_after)
        )
        for original, migrated in zip(inventory_before, inventory_after, strict=True):
            scope = {
                "license_id": original["license_id"],
                "series_id": original["series_id"],
            }
            if scope["license_id"] == self.loan.license_id:
                self.assertEqual(
                    original["licence_expires_on"], self.loan.license.expires_on
                )
            if scope in scopes:
                self.assertFalse(original["has_current_record"])
                self.assertTrue(migrated["has_current_record"])
            for field in (
                "local_values",
                "effective_values",
                "sources",
                "licence_expires_on",
            ):
                self.assertEqual(original[field], migrated[field])

        with CaptureQueriesContext(connection) as queries:
            current = resolve_current_lending_defaults(
                workspace_id=self.tenant.pk, **scopes[-1]
            )
        self.assertEqual(current.values, before[-1].values)
        self.assertIsNone(current.values["default_tenure_months"])
        self.assertNotIn("bronze_monthly_interest_rate", current.values)
        for query in queries:
            self.assertNotIn("loans_pawnloaneconomicpolicy", query["sql"])
            self.assertNotIn("loans_pawnmetalinterestratepolicy", query["sql"])

        later = issue()
        self.assertEqual(agreement(later), snapshot)
        earlier.refresh_from_db()
        self.assertEqual(agreement(earlier), snapshot)
        self.assertEqual(earlier.loan_number, issued_reference)

        licence = resolve_current_lending_defaults(
            workspace_id=self.tenant.pk, **scopes[1]
        )
        save_current_lending_defaults(
            workspace=self.tenant,
            actor=self.actor,
            overrides={**licence.local_values, "gold_monthly_interest_rate": "3"},
            expected_revision=licence.revision,
            **scopes[1],
        )
        with self.assertRaisesMessage(ValidationError, "Lending defaults changed"):
            save_current_lending_defaults(
                workspace=self.tenant,
                actor=self.actor,
                overrides=current.local_values,
                expected_revision=current.revision,
                **scopes[-1],
            )
        refreshed = resolve_current_lending_defaults(
            workspace_id=self.tenant.pk, **scopes[-1]
        )
        self.assertEqual(refreshed.monthly_rate("GOLD"), Decimal("3"))
        self.assertEqual(refreshed.local_values, current.local_values)

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["current-state-origination"],
    )
    def test_current_lending_defaults_inherit_reset_and_preserve_saved_agreements(self):
        import fitz
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        from apps.tenant_apps.loans.models import LoanDocumentIssue, PawnLendingSettings
        from apps.tenant_apps.loans.services.current_lending_settings import (
            POLICY_FIELDS,
            resolve_current_lending_defaults,
        )
        from apps.tenant_apps.loans.services.economic_policies import (
            create_pawn_loan_economic_policy,
            resolve_pawn_loan_economic_policy,
        )

        self.start_active_trial()
        legacy_register_policy = create_pawn_loan_economic_policy(
            workspace=self.tenant,
            license=self.loan.license,
            series=self.loan.series,
            valuation_method="LATEST_APPRAISAL",
            maximum_ltv_ratio=Decimal("0.8"),
            partial_month_method="STARTED_WEEKS",
            effective_from=self.today,
            actor=self.actor,
        )
        existing = originate_current_state_loan(self.command(), actor=self.actor)
        existing_terms = existing.agreed_interest_terms.copy()
        self.assertEqual(existing_terms["partial_month_method"], "STARTED_WEEKS")
        self.assertEqual(
            resolve_current_lending_defaults(
                workspace_id=self.tenant.pk,
                license_id=self.loan.license_id,
                series_id=self.loan.series_id,
            ).legacy_policy.pk,
            legacy_register_policy.pk,
        )
        client = self.make_workspace_client()
        client.force_login(self.actor)
        url = reverse("workspace_loans:pawn_economics_setup", args=[self.tenant.slug])
        license_url = f"{url}?license={self.loan.license_id}"
        register_url = f"{url}?series={self.loan.series_id}"

        def save(scope_url, overrides, page=None):
            if page is None:
                page = client.get(scope_url)
            self.assertContains(page, "Defaults for new loans")
            revision = page.context["current_defaults_form"]["revision"].value()
            response = client.post(
                scope_url,
                {"action": "current_defaults", "revision": revision, **overrides},
            )
            self.assertEqual(
                response.status_code,
                302,
                getattr(
                    response.context and response.context.get("current_defaults_form"),
                    "errors",
                    None,
                ),
            )
            return revision

        legacy = resolve_pawn_loan_economic_policy(
            workspace_id=self.tenant.pk,
            license_id=self.loan.license_id,
            as_of_date=self.today,
        )
        workspace_values = {name: getattr(legacy, name) for name in POLICY_FIELDS}
        workspace_values.update(
            default_tenure_months=6,
            minimum_first_month="yes",
            advance_interest_periods=1,
            gold_monthly_interest_rate="2",
            silver_monthly_interest_rate="1.234567",
        )
        save(url, workspace_values)
        save(
            license_url,
            {
                "default_tenure_months": 9,
                "minimum_first_month": "no",
                "advance_interest_periods": 0,
                "partial_month_method": "FULL_MONTH",
            },
        )
        save(register_url, {"no_standard_tenure": "on"})
        without_tenure = resolve_current_lending_defaults(
            workspace_id=self.tenant.pk,
            license_id=self.loan.license_id,
            series_id=self.loan.series_id,
        )
        self.assertIsNone(without_tenure.values["default_tenure_months"])
        self.assertEqual(without_tenure.sources["default_tenure_months"], "Register")
        page = client.get(register_url)
        self.assertTrue(
            page.context["current_defaults_form"]["no_standard_tenure"].value()
        )
        revision = save(register_url, {"gold_monthly_interest_rate": "0"}, page)

        with CaptureQueriesContext(connection) as queries:
            defaults = resolve_current_lending_defaults(
                workspace_id=self.tenant.pk,
                license_id=self.loan.license_id,
                series_id=self.loan.series_id,
            )
        for query in queries:
            self.assertNotIn("loans_pawnloaneconomicpolicy", query["sql"])
            self.assertNotIn("loans_pawnmetalinterestratepolicy", query["sql"])
        self.assertEqual(defaults.monthly_rate("GOLD"), 0)

        page = client.get(register_url)
        rows = {
            row["field"].name: (row["value"], row["source"])
            for group in ("common_defaults", "additional_defaults")
            for row in page.context[group]
        }
        self.assertEqual(page.context["defaults_scope"], "Register")
        self.assertContains(page, 'data-parent-partial-month-method="FULL_MONTH"')
        self.assertContains(page, "Effective No · Licence")
        self.assertContains(page, "Effective 0 · Licence")
        self.assertEqual(rows["default_tenure_months"], (9, "Licence"))
        self.assertEqual(rows["minimum_first_month"], ("No", "Licence"))
        self.assertEqual(rows["advance_interest_periods"], (0, "Licence"))
        self.assertEqual(rows["gold_monthly_interest_rate"], (0, "Register"))
        self.assertEqual(rows["maximum_ltv_ratio"], (Decimal("0.800000"), "Workspace"))
        checklist = client.get(
            reverse("workspace_loans:license_list", args=[self.tenant.slug]),
        )
        self.assertContains(checklist, "9 months")
        self.assertContains(checklist, "Gold: 0% monthly interest")
        stale = client.post(
            register_url,
            {
                "action": "current_defaults",
                "revision": revision,
                "gold_monthly_interest_rate": "4",
            },
        )
        self.assertContains(stale, "Lending defaults changed")

        readiness_url = reverse(
            "workspace_loans:pawn_valuation_readiness", args=[self.tenant.slug]
        )
        with CaptureQueriesContext(connection) as readiness_queries:
            preview = client.get(
                readiness_url,
                {
                    "series": self.loan.series_id,
                    "as_of": self.today.isoformat(),
                    "metals": "GOLD,SILVER",
                    "request_key": 0,
                },
            )
        defaults_table = PawnLendingSettings._meta.db_table
        self.assertEqual(
            sum(defaults_table in query["sql"] for query in readiness_queries), 1
        )
        self.assertEqual(
            [
                rate["monthly_interest_rate"]
                for rate in preview.context["interest_rates"]
            ],
            [Decimal("0"), Decimal("1.234567")],
        )
        self.assertContains(
            preview,
            'data-policy-interest-metal="GOLD" data-policy-interest-rate="0.000000"',
        )
        self.assertContains(
            preview,
            'data-policy-interest-metal="SILVER" data-policy-interest-rate="1.234567"',
        )
        borrower = Party.objects.create(
            display_name="Customer under the saved defaults"
        )
        create_url = reverse("workspace_slug_loan_create", args=[self.tenant.slug])
        entry = client.get(create_url, {"series": self.loan.series_id})
        self.assertEqual(str(entry.context["form"]["tenure_months"].value()), "9")
        payload = {
            "action": "complete",
            "borrower": borrower.pk,
            "series": self.loan.series_id,
            "loan_date": self.today.isoformat(),
            "tenure_months": "9",
            "submission_token": entry.context["submission_token"],
            "collateral-TOTAL_FORMS": "2",
            "collateral-INITIAL_FORMS": "0",
            "collateral-0-description": "Gold chain",
            "collateral-0-metal": "GOLD",
            "collateral-0-gross_weight": "1",
            "collateral-0-net_weight": "1",
            "collateral-0-purity_percentage": "100",
            "collateral-0-latest_appraised_value": "1000",
            "collateral-0-allocated_principal": "400",
            "collateral-1-description": "Silver bracelet",
            "collateral-1-metal": "SILVER",
            "collateral-1-gross_weight": "1",
            "collateral-1-net_weight": "1",
            "collateral-1-purity_percentage": "100",
            "collateral-1-latest_appraised_value": "1000",
            "collateral-1-allocated_principal": "100",
        }
        review_page = client.post(create_url, payload | {"action": "preview"})
        self.assertContains(review_page, 'name="payout_review"')
        from apps.tenant_apps.loans.models import PawnLoanFeePolicy

        self.assertFalse(PawnLoan.objects.filter(borrower=borrower).exists())
        PawnLoanFeePolicy.objects.create(
            workspace=self.tenant,
            license=self.loan.license,
            code="REVIEWED",
            name="Illustrative fee",
            calculation_type="FIXED",
            value=Decimal("15"),
            effective_from=self.today,
        )
        stale = client.post(
            create_url,
            payload | {"payout_review": review_page.context["payout_review"]},
        )
        self.assertContains(
            stale, "Review the current loan amounts and confirm the payout."
        )
        self.assertNotContains(stale, 'name="confirmed"')
        self.assertNotEqual(
            stale.context["payout_review"], review_page.context["payout_review"]
        )
        self.assertEqual(
            stale.context["economics_preview"].economics.net_disbursed, 485
        )
        self.assertFalse(PawnLoan.objects.filter(borrower=borrower).exists())
        other_entry = client.get(create_url)
        other_review = self._live_payout_review(
            client,
            payload | {"submission_token": other_entry.context["submission_token"]},
        )
        cross_form = client.post(create_url, payload | {"payout_review": other_review})
        self.assertContains(
            cross_form, "Review the current loan amounts and confirm the payout."
        )
        self.assertFalse(PawnLoan.objects.filter(borrower=borrower).exists())
        saved = client.post(
            create_url, payload | {"payout_review": stale.context["payout_review"]}
        )
        self.assertEqual(
            saved.status_code,
            302,
            getattr(saved.context and saved.context.get("form"), "errors", None),
        )
        new_loan = PawnLoan.objects.get(borrower=borrower)
        self.assertEqual(new_loan.monthly_interest_rate, Decimal("0.246913"))
        self.assertEqual(new_loan.principal_amount, 500)
        self.assertEqual(new_loan.fees_deducted_at_payout, 15)
        self.assertIs(new_loan.agreed_interest_terms["minimum_first_month"], False)
        self.assertEqual(new_loan.agreed_interest_terms["advance_interest_periods"], 0)
        gold = new_loan.collateral_items.get(metal="GOLD")
        silver = new_loan.collateral_items.get(metal="SILVER")
        self.assertEqual(gold.monthly_interest_rate, 0)
        self.assertEqual(silver.monthly_interest_rate, Decimal("1.234567"))
        self.assertIsNone(gold.interest_rate_policy_id)
        from apps.tenant_apps.loans.domain.monthly_contract import anniversary

        detail_url = reverse(
            "workspace_loans:current_state_detail",
            args=[self.tenant.slug, new_loan.pk],
        )
        quote_date = anniversary(self.today, 2)
        results_url = reverse("workspace_loans:pawn_loan_list", args=[self.tenant.slug])
        origin = f"{results_url}?q={new_loan.loan_number}"
        quote = client.get(
            detail_url, {"payoff_date": quote_date.isoformat(), "return_to": origin}
        )
        self.assertEqual(quote.context["suggested_interest"], Decimal("2.46"))
        self.assertEqual(quote.context["estimated_payoff"], Decimal("502.46"))
        self.assertContains(quote, f'name="return_to" value="{origin}"', html=False)
        new_loan.current_balance.refresh_from_db()
        self.assertEqual(new_loan.current_balance.interest_outstanding, 0)
        self.assertEqual(new_loan.current_balance.revision, 1)
        paid = client.post(
            detail_url,
            {
                "action": "payment",
                "payment-payment_date": self.today.isoformat(),
                "payment-paid_by": "Counter payer",
                "payment-principal_paid": "50",
                "payment-interest_paid": "0.23",
                "payment-fees_paid": "0",
                "payment-expected_revision": 1,
            },
        )
        self.assertEqual(paid.url, f"{detail_url}?tab=payments#payments")
        mixed_payment = new_loan.current_state_payments.get()
        receipt_url = reverse(
            "workspace_loans:current_state_payment_receipt",
            args=[self.tenant.slug, new_loan.pk, mixed_payment.pk],
        )
        self.assertContains(client.get(paid.url), receipt_url)
        receipt = client.get(receipt_url)
        self.assertEqual(receipt["Content-Type"], "application/pdf")
        with fitz.open(stream=receipt.content, filetype="pdf") as pdf:
            text = "".join(page.get_text() for page in pdf)
        for label in (
            "Counter payer",
            "50.23",
            new_loan.loan_number,
            "Authorized pawnbroker signature",
        ):
            self.assertIn(label, text)
        self.assertEqual(client.get(receipt_url).content, receipt.content)
        self.assertEqual(
            client.get(
                reverse(
                    "workspace_loans:current_state_payment_receipt",
                    args=[self.tenant.slug, existing.pk, mixed_payment.pk],
                )
            ).status_code,
            404,
        )
        new_loan.current_balance.refresh_from_db()
        balance = new_loan.current_balance
        self.assertEqual(balance.principal_outstanding, 450)
        self.assertEqual(balance.interest_outstanding, Decimal("1.00"))
        self.assertEqual(
            Decimal(balance.interest_position["items"][str(silver.pk)]["principal"]),
            50,
        )
        self.assertEqual(
            new_loan.current_state_payments.get().total_paid, Decimal("50.23")
        )
        same_day = client.get(detail_url, {"payoff_date": self.today.isoformat()})
        self.assertEqual(same_day.context["suggested_interest"], 0)
        self.assertEqual(same_day.context["estimated_payoff"], Decimal("451.00"))
        quote = client.get(detail_url, {"payoff_date": quote_date.isoformat()})
        self.assertEqual(quote.context["suggested_interest"], Decimal("0.62"))
        self.assertEqual(quote.context["estimated_payoff"], Decimal("451.62"))
        extra_payment = record_current_state_payment(
            new_loan.pk,
            actor=self.actor,
            payment_date=self.today,
            principal_paid=5,
            expected_revision=balance.revision,
        )
        balance.refresh_from_db()
        void_response = client.post(
            reverse(
                "workspace_loans:current_state_payment_void",
                args=[self.tenant.slug, new_loan.pk, mixed_payment.pk],
            ),
            {"reason": "Wrong receipt", "expected_revision": balance.revision},
        )
        self.assertEqual(void_response.status_code, 302)
        mixed_payment.refresh_from_db()
        self.assertEqual(mixed_payment.status, "VOID")
        void_receipt = client.get(receipt_url)
        with fitz.open(stream=void_receipt.content, filetype="pdf") as pdf:
            self.assertIn("VOID", pdf[0].get_text())
        self.assertNotEqual(
            void_receipt["X-Rokkad-Document-Issue"], receipt["X-Rokkad-Document-Issue"]
        )
        self.assertEqual(client.get(receipt_url).content, void_receipt.content)
        self.assertTrue(
            LoanDocumentIssue.objects.filter(
                pk=receipt["X-Rokkad-Document-Issue"]
            ).exists()
        )
        balance.refresh_from_db()
        self.assertEqual(balance.principal_outstanding, 495)
        self.assertEqual(balance.interest_outstanding, Decimal("1.23"))
        self.assertEqual(
            Decimal(balance.interest_position["items"][str(silver.pk)]["principal"]),
            95,
        )
        self.assertFalse(balance.interest_review_required)
        void_current_state_payment(
            extra_payment.pk,
            actor=self.actor,
            reason="Corrected second receipt",
            expected_revision=balance.revision,
        )
        balance.refresh_from_db()
        after_void = client.get(detail_url, {"payoff_date": quote_date.isoformat()})
        self.assertEqual(after_void.context["estimated_payoff"], Decimal("502.46"))
        record_current_state_payment(
            new_loan.pk,
            actor=self.actor,
            payment_date=self.today,
            principal_paid=50,
            interest_paid=Decimal("0.23"),
            expected_revision=balance.revision,
        )
        balance.refresh_from_db()
        with patch(
            "django.utils.timezone.localdate",
            return_value=quote_date + timedelta(days=1),
        ):
            release_url = reverse(
                "workspace_loans:loan_closing_create", args=[self.tenant.slug]
            )
            selection = {
                "loans": [new_loan.pk],
                "settlement_date": quote_date.isoformat(),
            }
            blocked = client.get(release_url, selection)
            self.assertContains(blocked, "Review interest for this settlement date")
            self.assertNotContains(blocked, "Complete selected releases")
            self.assertFalse(blocked.context["preview"]["quote_token"])
            settlement = {
                "actor": self.actor,
                "effective_date": quote_date,
                "request_key": "reviewed-mixed-metal-release",
                "expected_custody_revision": release_custody_revision(
                    new_loan.collateral_items.all()
                ),
            }
            with self.assertRaisesMessage(
                CurrentStateClosureError, "Confirm the outstanding interest"
            ):
                close_current_state_loan(
                    new_loan.pk,
                    expected_revision=balance.revision,
                    settlement_amount=balance.total_due,
                    **settlement,
                )
            accepted = confirm_current_state_interest(
                new_loan.pk,
                actor=self.actor,
                reason="Reviewed payoff interest",
                expected_revision=balance.revision,
                interest_outstanding=Decimal("1.62"),
                position_date=quote_date,
            )
            reviewed = client.get(release_url, selection)
            self.assertContains(reviewed, "Complete selected releases")
            self.assertTrue(reviewed.context["preview"]["quote_token"])
            self.assertEqual(reviewed.context["preview"]["total"], Decimal("451.62"))
            closed = close_current_state_loan(
                new_loan.pk,
                expected_revision=accepted.revision,
                settlement_amount=Decimal("451.62"),
                **settlement,
            )
        self.assertEqual(closed.release.settlement_amount, Decimal("451.62"))
        self.assertEqual(closed.loan.loan_number, new_loan.loan_number)
        existing.refresh_from_db()
        self.assertEqual(existing.monthly_interest_rate, 2)
        self.assertEqual(existing.agreed_interest_terms, existing_terms)
        self.assertEqual(existing.current_balance.total_due, 500)

        save(register_url, {}, page=page)
        restored = client.get(
            readiness_url,
            {
                "series": self.loan.series_id,
                "as_of": self.today.isoformat(),
                "metals": "GOLD",
                "request_key": 1,
            },
        )
        self.assertEqual(
            restored.context["interest_rates"][0]["monthly_interest_rate"], 2
        )
        self.assertEqual(
            resolve_pawn_loan_economic_policy(
                workspace_id=self.tenant.pk,
                license_id=self.loan.license_id,
                as_of_date=self.today,
            ).pk,
            legacy.pk,
        )

    def _live_payout_review(self, client, payload):
        url = reverse("workspace_loans:pawn_draft_amounts", args=[self.tenant.slug])
        result = client.post(url, payload | {"request_key": 1})
        self.assertContains(result, 'name="payout_review"')
        self.assertContains(result, "data-net-payout")
        return result.context["payout_review"]

    def _owner_ui_completes_loan_journey(
        self,
        *,
        sequence_number=None,
        collect_as_agent=False,
        lost_ticket=False,
        representative=None,
        assignment=None,
    ):
        self.start_active_trial()
        LoanEntryPreference.objects.update_or_create(
            workspace=self.tenant,
            license=None,
            series=None,
            defaults={"purpose": "DIRECT"},
        )
        client = self.make_workspace_client()
        client.force_login(self.actor)
        borrower = Party.objects.create(display_name="UI borrower")
        create_url = reverse(
            "workspace_slug_loan_create",
            kwargs={"workspace_slug": self.tenant.slug},
        )
        entry = client.get(create_url)
        self.assertTemplateUsed(entry, "loans/pawn/routine_entry.html")
        self.assertContains(entry, "Save Loan")
        self.assertNotContains(entry, 'name="confirmed"')
        self.assertContains(entry, "records the net payout shown as paid")
        self.assertNotContains(entry, 'name="product_version"')
        self.assertContains(
            entry,
            (
                "Next available number assigned on save."
                if sequence_number is None
                else "Use the suggested number or enter the numeric part of the ticket."
            ),
        )
        self.assertNotContains(entry, "Official number assigned at approval.")
        self.assertNotContains(entry, 'name="effective_date"')
        payload = {
            "borrower": borrower.pk,
            "license": self.loan.license_id,
            "series": self.loan.series_id,
            "product_version": self.loan.product_version_id,
            "principal_amount": "500.00",
            "monthly_interest_rate": "2",
            "loan_date": self.today.isoformat(),
            "tenure_months": "6",
            "action": "complete",
            "submission_token": entry.context["submission_token"],
            "collateral-TOTAL_FORMS": "1",
            "collateral-INITIAL_FORMS": "0",
            "collateral-MIN_NUM_FORMS": "0",
            "collateral-MAX_NUM_FORMS": "20",
            "collateral-0-description": "Gold chain",
            "collateral-0-quantity": "1",
            "collateral-0-metal": "GOLD",
            "collateral-0-gross_weight": "10",
            "collateral-0-net_weight": "9",
            "collateral-0-purity_percentage": "91.6",
            "collateral-0-latest_appraised_value": "1000",
            "collateral-0-allocated_principal": "500",
        }
        photo_bytes = bytes([255, 216, 255, 224]) + b"fixture"
        missing_quote = client.post(create_url, payload)
        self.assertContains(
            missing_quote, "Review the current loan amounts and confirm the payout."
        )
        self.assertFalse(PawnLoan.objects.filter(borrower=borrower).exists())
        payload["payout_review"] = self._live_payout_review(client, payload)
        if sequence_number is not None:
            self.assertContains(entry, 'name="sequence_number"')
            self.assertContains(entry, "Check ticket and date")
            self.assertNotContains(entry, "Next loan number preview")
            self.assertEqual(entry.context["form"]["sequence_number"].value(), 2)
            preview = client.post(
                create_url,
                payload
                | {"action": "entry_change", "sequence_number": sequence_number},
            )
            self.assertContains(preview, f"PL-{sequence_number:05d}")
            self.assertContains(preview, "Suggested issue date:")
            self.assertEqual(
                preview.context["form"]["sequence_number"].value(), str(sequence_number)
            )
            self.assertEqual(
                preview.context["form"]["loan_date"].value(), self.today.isoformat()
            )
            duplicate = client.post(create_url, payload | {"sequence_number": 1})
            self.assertContains(duplicate, "This ticket number is already in use.")
            self.assertFalse(PawnLoan.objects.filter(borrower=borrower).exists())
            payload["sequence_number"] = sequence_number
        response = client.post(
            create_url,
            {
                **payload,
                "collateral-0-photograph": SimpleUploadedFile(
                    "chain.jpg", photo_bytes, content_type="image/jpeg"
                ),
            },
        )
        if response.status_code == 200:
            self.fail(
                f"Payout rejected: {response.context['form'].errors}; "
                f"{response.context['formset'].errors}; "
                f"{response.context['completion_form'].errors}"
            )
        self.assertEqual(response.status_code, 302)
        created = (
            PawnLoanCurrentBalance.objects.filter(
                loan__borrower=borrower, source="CURRENT_STATE"
            )
            .select_related("loan")
            .get()
        )
        loan = created.loan
        if sequence_number is not None:
            self.assertEqual(loan.sequence_number, sequence_number)
            self.assertEqual(loan.loan_number, f"PL-{sequence_number:05d}")
        detail_url = reverse(
            "workspace_loans:current_state_detail",
            kwargs={"workspace_slug": self.tenant.slug, "pk": loan.pk},
        )
        self.assertRedirects(response, detail_url, fetch_redirect_response=False)
        confirmation = client.get(detail_url)
        self.assertContains(confirmation, "Loan recorded")
        self.assertContains(confirmation, loan.loan_number)
        self.assertContains(confirmation, "Print loan ticket")
        self.assertContains(confirmation, "Print reminder")
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        selected_url = reverse(
            "workspace_loans:pawn_loan_selected_action", args=[self.tenant.slug]
        )
        with CaptureQueriesContext(connection) as single_queries:
            single = client.post(
                selected_url, {"action": "reminders", "loans": [loan.pk]}
            )
            self.assertContains(single, loan.loan_number)
            self.assertContains(single, "Gold chain")
        with CaptureQueriesContext(connection) as batch_queries:
            batch = client.post(
                selected_url, {"action": "reminders", "loans": [loan.pk, self.loan.pk]}
            )
            self.assertContains(batch, self.loan.loan_number)
            self.assertContains(batch, loan.loan_number)
        self.assertEqual(len(single_queries), len(batch_queries))
        self.assertNotContains(batch, "JCL preprinted overlay")
        self.assertContains(confirmation, "Loan agreement")
        self.assertContains(confirmation, "Recorded in Rokkad")
        self.assertNotContains(confirmation, "Loan journey guide")
        self.assertContains(confirmation, "Record another loan")
        self.assertContains(confirmation, "Loan monitoring")
        self.assertContains(confirmation, "Live calculation")
        self.assertContains(confirmation, "Check payoff")
        self.assertContains(confirmation, "Record payment")
        self.assertNotContains(confirmation, "Close and return collateral")
        collateral_page = client.get(detail_url, {"tab": "collateral"})
        self.assertEqual(collateral_page.context["active_tab"], "collateral")
        self.assertContains(collateral_page, "Print combined label")
        self.assertContains(collateral_page, "Print item label")
        self.assertContains(collateral_page, "Place in storage")
        self.assertContains(collateral_page, "Appraisal history")
        self.assertContains(collateral_page, "Add photograph")
        self.assertNotContains(client.get(detail_url), 'id="loan-saved-heading"')
        self.assertTrue(confirmation.context["risk_is_current"])
        self.assertIsNone(confirmation.context["risk_assessed_at"])
        response = client.post(detail_url, {"action": "refresh-monitoring"})
        self.assertRedirects(response, detail_url)
        snapshot = LoanRiskSnapshot.objects.get(loan=loan)
        self.assertEqual(snapshot.status, "CURRENT")
        self.assertEqual(snapshot.exposure, created.total_due)
        self.assertContains(client.get(detail_url), "Last assessed")
        legacy_url = reverse(
            "workspace_slug_loan_detail",
            kwargs={"workspace_slug": self.tenant.slug, "pk": loan.pk},
        )
        self.assertRedirects(client.get(legacy_url), detail_url)
        internal_url = reverse(
            "workspace_loans:pawn_loan_detail",
            kwargs={"workspace_slug": self.tenant.slug, "pk": loan.pk},
        )
        self.assertRedirects(client.get(internal_url), detail_url)
        with override_settings(CURRENT_STATE_LENDING_ENABLED=False):
            self.assertNotContains(client.get(create_url), "Save Loan")
            self.assertEqual(
                client.get(
                    reverse(
                        "workspace_loans:current_state_create",
                        kwargs={"workspace_slug": self.tenant.slug},
                    )
                ).status_code,
                404,
            )
            self.assertRedirects(client.get(internal_url), detail_url)
            self.assertContains(client.get(detail_url), "Record payment")
        legacy_internal_url = reverse(
            "workspace_loans:pawn_loan_detail",
            kwargs={"workspace_slug": self.tenant.slug, "pk": self.loan.pk},
        )
        self.assertEqual(client.get(legacy_internal_url).status_code, 200)

        paper_borrower = Party.objects.create(display_name="Paper borrower")
        sequence = LoanNumberSequence.objects.get(
            series=loan.series, document_kind="PAWN_LOAN"
        )
        counter_before = sequence.next_number
        next_number = counter_before if sequence_number is None else sequence_number + 1
        reference = f"{sequence.prefix}{next_number:0{sequence.width}d}"
        paper_response = client.post(
            create_url,
            {
                **payload,
                "borrower": paper_borrower.pk,
                "submission_token": client.get(create_url).context["submission_token"],
                "accepted_balance_date": self.today.isoformat(),
                "accepted_principal": "400",
                "initial_interest": "12",
                "initial_fees": "3",
                "earlier_loan_number": reference,
                "numbering_lane": "earlier",
            },
        )
        self.assertContains(paper_response, "Use historical import")
        self.assertFalse(
            PawnLoanCurrentBalance.objects.filter(
                loan__borrower=paper_borrower
            ).exists()
        )
        sequence.refresh_from_db()
        self.assertEqual(sequence.next_number, counter_before)
        payload.pop("sequence_number", None)
        paper_payload = payload | {
            "borrower": paper_borrower.pk,
            "submission_token": client.get(create_url).context["submission_token"],
        }
        paper_payload["payout_review"] = self._live_payout_review(client, paper_payload)
        paper_response = client.post(create_url, paper_payload)
        self.assertEqual(paper_response.status_code, 302)
        paper = PawnLoanCurrentBalance.objects.get(loan__borrower=paper_borrower)
        self.assertEqual(paper.loan.loan_number, reference)
        self.assertEqual(paper.total_due, 500)
        from_paper = client.get(paper_response.url + "?tab=collateral")
        self.assertEqual(from_paper.context["active_tab"], "collateral")
        self.assertEqual(from_paper.context["series_navigation"].previous, loan)
        self.assertContains(from_paper, 'rel="prev"')
        from_first = client.get(detail_url)
        self.assertEqual(from_first.context["series_navigation"].next, paper.loan)
        self.assertContains(from_first, 'rel="next"')
        self.assertFalse(PawnLoanEvent.objects.filter(loan=paper.loan).exists())
        sequence.refresh_from_db()
        expected_counter = (
            next_number + 1 if sequence_number is None else counter_before
        )
        self.assertEqual(sequence.next_number, expected_counter)
        preview = client.get(create_url, {"series": loan.series_id})
        context_name = (
            "selected_number_preview"
            if sequence_number is None
            else "chronological_preview"
        )
        self.assertEqual(
            preview.context[context_name]["value"],
            f"{sequence.prefix}{next_number + 1:0{sequence.width}d}",
        )
        sequence.refresh_from_db()
        self.assertEqual(sequence.next_number, expected_counter)

        response = client.post(
            detail_url,
            {
                "action": "position-correction",
                "position-loan_date": self.today.isoformat(),
                "position-principal_amount": "500",
                "position-monthly_interest_rate": "2",
                "position-tenure_months": "6",
                "position-principal_outstanding": "500",
                "position-interest_outstanding": "0",
                "position-fees_outstanding": "0",
                "position-position_date": self.today.isoformat(),
                "position-reason": "Checked current counter entry",
                "position-expected_revision": "1",
            },
        )
        self.assertRedirects(response, detail_url)
        item = loan.collateral_items.get()
        photo = item.photos.get()
        photo_url = reverse(
            "workspace_loans:pawn_collateral_photo_document",
            kwargs={
                "workspace_slug": self.tenant.slug,
                "pk": loan.pk,
                "item_pk": item.pk,
                "photo_pk": photo.pk,
            },
        )
        self.assertNotContains(confirmation, photo_url + "?inline=1")
        self.assertContains(collateral_page, photo_url + "?inline=1")
        self.assertEqual(client.get(photo_url + "?inline=1").content, photo_bytes)
        response = client.post(
            detail_url,
            {
                "action": "collateral-correction",
                "item_id": item.pk,
                f"item-{item.pk}-description": "Gold chain corrected",
                f"item-{item.pk}-quantity": "1",
                f"item-{item.pk}-metal": "GOLD",
                f"item-{item.pk}-gross_weight": "10",
                f"item-{item.pk}-net_weight": "9.1",
                f"item-{item.pk}-purity_percentage": "91.6",
                f"item-{item.pk}-appraised_value": "1100",
                f"item-{item.pk}-reason": "Corrected measured weight",
                f"item-{item.pk}-expected_revision": "2",
            },
        )
        self.assertRedirects(response, detail_url)
        response = client.post(
            detail_url,
            {
                "action": "payment",
                "payment-payment_date": self.today.isoformat(),
                "payment-principal_paid": "500",
                "payment-interest_paid": "0",
                "payment-fees_paid": "0",
                "payment-note": "Paid in full",
                "payment-expected_revision": "3",
            },
        )
        self.assertRedirects(response, detail_url + "?tab=payments#payments")
        payment = PawnLoanPayment.objects.get(loan=loan)
        void_url = reverse(
            "workspace_loans:current_state_payment_void",
            kwargs={
                "workspace_slug": self.tenant.slug,
                "pk": loan.pk,
                "payment_pk": payment.pk,
            },
        )
        review = client.get(void_url)
        self.assertContains(review, "Recorded due after void")
        self.assertEqual(review.context["projected_total"], Decimal("500"))
        stale = client.post(
            void_url, {"reason": "Wrong receipt", "expected_revision": "3"}
        )
        self.assertContains(stale, "The loan balance changed;")
        payment.refresh_from_db()
        self.assertEqual(payment.status, "RECORDED")
        self.assertRedirects(
            client.post(
                void_url, {"reason": "Wrong receipt", "expected_revision": "4"}
            ),
            detail_url
            + f"?tab=payments&action=correct-payment&voided_payment={payment.pk}#payment-{payment.pk}",
        )
        completed_review = client.get(void_url)
        self.assertContains(completed_review, "This payment is already voided.")
        self.assertNotContains(completed_review, "Confirm void payment")
        response = client.post(
            detail_url,
            {
                "action": "confirm-interest",
                "interest-position_date": self.today.isoformat(),
                "interest-interest_outstanding": "20.00",
                "interest-reason": "Reviewed the agreed interest",
                "interest-expected_revision": "5",
            },
        )
        self.assertRedirects(response, detail_url)
        response = client.post(
            detail_url,
            {
                "action": "payment",
                "payment-payment_date": self.today.isoformat(),
                "payment-principal_paid": "100",
                "payment-interest_paid": "5",
                "payment-fees_paid": "0",
                "payment-expected_revision": "6",
            },
        )
        self.assertRedirects(response, detail_url + "?tab=payments#payments")
        created.refresh_from_db()
        self.assertEqual(created.total_due, 415)
        item.refresh_from_db()
        self.assertEqual(item.custody_state, "IN_VAULT")
        ready_to_close = client.get(detail_url, {"tab": "payments", "action": "close"})
        self.assertRedirects(
            client.get(
                reverse(
                    "workspace_loans:pawn_loan_close", args=[self.tenant.slug, loan.pk]
                )
            ),
            detail_url + "?tab=payments&action=close#close-action",
        )
        self.assertContains(ready_to_close, "Collect and release")
        release_form = ready_to_close.context["closure_form"]
        release_data = {
            "action": "close",
            "close-effective_date": self.today.isoformat(),
            "close-expected_revision": release_form.initial["expected_revision"],
            "close-settlement_amount": release_form.initial["settlement_amount"],
            "close-expected_custody_revision": release_form.initial[
                "expected_custody_revision"
            ],
            "close-expected_borrower_id": release_form.initial["expected_borrower_id"],
            "close-borrower_handover_confirmed": "on",
        }
        missing_handover = release_data.copy()
        del missing_handover["close-borrower_handover_confirmed"]
        self.assertContains(
            client.post(detail_url, missing_handover), "This field is required."
        )
        self.assertFalse(PawnLoanRelease.objects.filter(loan=loan).exists())
        self.assertContains(
            client.post(
                detail_url,
                {**release_data, "close-expected_borrower_id": loan.borrower_id + 1},
            ),
            "The borrower changed.",
        )
        stale = client.post(
            detail_url, {**release_data, "close-settlement_amount": "414.99"}
        )
        self.assertContains(stale, "The settlement amount changed.")
        self.assertFalse(PawnLoanRelease.objects.filter(loan=loan).exists())
        stale_custody = client.post(
            detail_url, {**release_data, "close-expected_custody_revision": "outdated"}
        )
        self.assertContains(stale_custody, "Collateral changed.")
        self.assertFalse(PawnLoanRelease.objects.filter(loan=loan).exists())
        hold_data = {
            "action": "place-release-hold",
            "hold-reference": "Fictional authority order A-17",
            "hold-reason": "Delivery suspended while the order is in force",
            "hold-expected_revision": created.revision,
        }
        if lost_ticket:
            hold_data.update(
                {
                    "hold-reference": "Competing claim L-19",
                    "hold-reason": "Another claimant presented the original ticket",
                }
            )
        elif assignment:
            hold_data.update(
                {
                    "hold-reference": "Objection A-19",
                    "hold-reason": "The borrower contested the assignment",
                }
            )
        self.assertEqual(client.post(detail_url, hold_data).status_code, 302)
        held = client.get(detail_url, {"tab": "payments", "action": "close"})
        self.assertContains(held, "Collateral release and renewal are on hold.")
        self.assertContains(held, hold_data["hold-reference"])
        self.assertNotContains(held, "Confirm payment and release")
        created.refresh_from_db()
        release_data["close-expected_revision"] = created.revision
        self.assertContains(
            client.post(detail_url, release_data),
            "Release is on hold.",
        )
        if lost_ticket:
            lost_ticket_data = {
                key.replace("close-", "lost-ticket-", 1): value
                for key, value in release_data.items()
                if key.startswith("close-")
                and key != "close-borrower_handover_confirmed"
            }
            lost_ticket_data.update(
                {
                    "action": "close-lost-ticket",
                    "lost-ticket-lost_ticket_declaration_reference": "Declaration L-20",
                    "lost-ticket-lost_ticket_security_reference": "Security record L-21",
                    "lost-ticket-lost_ticket_handover_confirmed": "on",
                }
            )
            self.assertContains(
                client.post(detail_url, lost_ticket_data), "Release is on hold."
            )
            self.assertFalse(PawnLoanRelease.objects.filter(loan=loan).exists())
        elif assignment:
            assignment_data = {
                key.replace("close-", "assignment-", 1): value
                for key, value in release_data.items()
                if key.startswith("close-")
                and key != "close-borrower_handover_confirmed"
            } | {
                "action": "close-assignment",
                "assignment-name": "Documented assignee",
                "assignment-assignment_notice_reference": "Assignment A-20",
                "assignment-assignment_handover_confirmed": "on",
                **{f"assignment-{field}": value for field, value in assignment.items()},
            }
            self.assertContains(
                client.post(detail_url, assignment_data), "Release is on hold."
            )
            self.assertFalse(PawnLoanRelease.objects.filter(loan=loan).exists())
        from apps.tenant_apps.loans.services.release_batches import (
            preview_release_batch,
        )

        review = preview_release_batch(
            workspace=self.tenant, actor=self.actor, loan_ids=[loan.pk]
        )
        self.assertFalse(review["ready"])
        self.assertIn("Release is on hold", review["rows"][0]["error"])
        self.assertFalse(PawnLoanRelease.objects.filter(loan=loan).exists())
        from apps.tenant_apps.loans.services.current_state_renewal import (
            preview_current_state_renewal,
        )

        with self.assertRaisesMessage(ValueError, "Renewal is on hold"):
            preview_current_state_renewal(
                loan,
                actor=self.actor,
                top_up=10,
                series_id=loan.series_id,
                tenure_months=loan.tenure_months,
            )
        lift = {
            "action": "lift-release-hold",
            "hold-reference": "Fictional lifting order A-18",
            "hold-reason": "Checked the order authorizing release",
            "hold-expected_revision": created.revision,
        }
        self.assertEqual(client.post(detail_url, lift).status_code, 302)
        created.refresh_from_db()
        self.assertFalse(created.release_hold_reference)
        self.assertTrue(
            loan.change_log.filter(
                metadata__authority_reference=lift["hold-reference"]
            ).exists()
        )
        release_data["close-expected_revision"] = created.revision
        if assignment:
            self.assertContains(
                client.get(detail_url, {"tab": "payments"}), "Confirm assignee handover"
            )
            assignment_data["assignment-expected_revision"] = created.revision
            del assignment_data["assignment-assignment_handover_confirmed"]
            self.assertContains(
                client.post(detail_url, assignment_data), "This field is required."
            )
            assignment_data["assignment-assignment_handover_confirmed"] = "on"
            if "expected_delivery_on" in assignment:
                early = assignment_data | {
                    "assignment-expected_delivery_on": (
                        self.today - timedelta(days=14)
                    ).isoformat(),
                }
                self.assertContains(
                    client.post(detail_url, early),
                    "Release can take place after two full weeks from expected delivery.",
                )
                self.assertFalse(PawnLoanRelease.objects.filter(loan=loan).exists())
            response = client.post(detail_url, assignment_data)
        elif representative:
            self.assertContains(
                client.get(detail_url, {"tab": "payments"}),
                "Confirm representative handover",
            )
            representative_data = {
                key.replace("close-", "representative-", 1): value
                for key, value in release_data.items()
                if key.startswith("close-")
                and key != "close-borrower_handover_confirmed"
            }
            representative_data.update(
                {
                    "action": "close-representative",
                    "representative-representative_name": "Documented representative",
                    "representative-representative_handover_confirmed": "on",
                    "representative-declaration_reference": "Declaration alone",
                }
            )
            self.assertContains(
                client.post(detail_url, representative_data),
                "Record either the civil court order or both the declaration and the indemnity bond.",
            )
            self.assertFalse(PawnLoanRelease.objects.filter(loan=loan).exists())
            del representative_data["representative-declaration_reference"]
            representative_data.update(
                {
                    f"representative-{field}": value
                    for field, value in representative.items()
                }
            )
            response = client.post(detail_url, representative_data)
        elif collect_as_agent:
            agent_page = client.get(detail_url, {"tab": "payments", "action": "agent"})
            self.assertContains(
                agent_page, "Release to an agent with a signed declaration"
            )
            agent_data = {
                key.replace("close-", "agent-", 1): value
                for key, value in release_data.items()
                if key.startswith("close-")
                and key != "close-borrower_handover_confirmed"
            }
            agent_data.update(
                {
                    "action": "close-agent",
                    "agent-agent_name": "Authorized agent",
                    "agent-agent_handover_confirmed": "on",
                }
            )
            self.assertContains(
                client.post(detail_url, agent_data), "This field is required."
            )
            self.assertFalse(PawnLoanRelease.objects.filter(loan=loan).exists())
            agent_data["agent-agent_declaration_reference"] = "Signed declaration A-20"
            response = client.post(detail_url, agent_data)
        elif lost_ticket:
            self.assertContains(
                client.get(detail_url, {"tab": "payments"}),
                "Release to the borrower after a lost or destroyed ticket",
            )
            lost_ticket_data["lost-ticket-expected_revision"] = created.revision
            del lost_ticket_data["lost-ticket-lost_ticket_declaration_reference"]
            self.assertContains(
                client.post(detail_url, lost_ticket_data), "This field is required."
            )
            lost_ticket_data["lost-ticket-lost_ticket_declaration_reference"] = (
                "Declaration L-20"
            )
            del lost_ticket_data["lost-ticket-lost_ticket_handover_confirmed"]
            self.assertContains(
                client.post(detail_url, lost_ticket_data), "This field is required."
            )
            self.assertFalse(PawnLoanRelease.objects.filter(loan=loan).exists())
            lost_ticket_data["lost-ticket-lost_ticket_handover_confirmed"] = "on"
            response = client.post(detail_url, lost_ticket_data)
        else:
            response = client.post(detail_url, release_data)
        release = PawnLoanRelease.objects.get(loan=loan)
        self.assertRedirects(
            response,
            f"{detail_url}?tab=documents&release={release.pk}#release-complete",
        )
        loan.refresh_from_db()
        item.refresh_from_db()
        self.assertEqual(loan.state, "CLOSED")
        self.assertEqual(item.custody_state, "WITH_CUSTOMER")
        self.assertEqual(PawnLoanRelease.objects.filter(loan=loan).count(), 1)
        detail = client.get(detail_url)
        self.assertContains(detail, "Total recorded due")
        self.assertContains(detail, "Loan Health")
        ticket_url = reverse(
            "workspace_loans:pawn_loan_ticket_pdf",
            kwargs={"workspace_slug": self.tenant.slug, "pk": loan.pk},
        )
        self.assertContains(detail, ticket_url)
        ticket = client.get(ticket_url)
        self.assertEqual(ticket.status_code, 200)
        self.assertEqual(ticket["Content-Type"], "application/pdf")
        self.assertEqual(release.settlement_amount, 415)
        if assignment:
            self.assertEqual(
                release.valuation_snapshot["assignment_handover"],
                {
                    "name": "Documented assignee",
                    "assignment_notice_reference": "Assignment A-20",
                    **assignment,
                },
            )
        elif representative:
            self.assertEqual(
                release.valuation_snapshot["representative_handover"],
                {"name": "Documented representative", **representative},
            )
        elif collect_as_agent:
            self.assertEqual(
                release.valuation_snapshot["agent_handover"],
                {
                    "name": "Authorized agent",
                    "declaration_reference": "Signed declaration A-20",
                },
            )
        else:
            expected_handover = {
                "name": loan.borrower.display_name,
                "party_code": loan.borrower.party_code,
            }
            if lost_ticket:
                expected_handover.update(
                    lost_ticket_declaration_reference="Declaration L-20",
                    lost_ticket_security_reference="Security record L-21",
                )
            self.assertEqual(
                release.valuation_snapshot["borrower_handover"],
                expected_handover,
            )
        self.assertEqual(release.effective_date, self.today)
        final_payment = PawnLoanPayment.objects.get(
            pk=release.valuation_snapshot["payment_id"]
        )
        self.assertEqual(final_payment.principal_paid, 400)
        self.assertEqual(final_payment.interest_paid, 15)
        self.assertEqual(final_payment.payment_date, self.today)
        created.refresh_from_db()
        self.assertEqual(created.total_due, 0)
        release_detail = client.get(
            reverse(
                "workspace_loans:pawn_release_detail",
                args=[self.tenant.slug, release.pk],
            )
        )
        self.assertContains(release_detail, f"Release {release.release_number}")
        form_h_url = reverse(
            "workspace_loans:pawn_form_h_pdf", args=[self.tenant.slug, release.pk]
        )
        self.assertContains(detail, "Review release records")
        documents = client.get(detail_url, {"tab": "documents"})
        self.assertContains(documents, form_h_url)
        self.assertContains(release_detail, form_h_url)
        release_url = reverse(
            "workspace_loans:pawn_release_memo_pdf",
            kwargs={"workspace_slug": self.tenant.slug, "release_pk": release.pk},
        )
        self.assertNotContains(detail, release_url)
        self.assertNotContains(documents, release_url)
        self.assertNotContains(release_detail, release_url)
        memo = client.get(release_url)
        self.assertEqual(memo.status_code, 200)
        self.assertEqual(memo["Content-Type"], "application/pdf")
        import fitz

        with fitz.open(stream=memo.content, filetype="pdf") as pdf:
            memo_text = "".join(page.get_text() for page in pdf)
        self.assertIn("Collected by", memo_text)
        if assignment:
            memo_words = " ".join(memo_text.split())
            self.assertIn("Assignee of the borrower", memo_words)
            self.assertIn("Assignment A-20", memo_words)
            for value in assignment.values():
                self.assertIn(value, memo_words)
        elif representative:
            memo_words = " ".join(memo_text.split())
            self.assertIn("Legal representative of deceased borrower", memo_words)
            self.assertIn("Documented representative", memo_words)
            for value in representative.values():
                self.assertIn(value, memo_words)
        elif collect_as_agent:
            self.assertIn("Authorized agent", memo_text)
            self.assertIn("Signed declaration A-20", memo_text)
        elif lost_ticket:
            memo_words = " ".join(memo_text.split())
            self.assertIn("Signed lost-ticket declaration Declaration L-20", memo_words)
            self.assertIn("Security reference Security record L-21", memo_words)
        else:
            self.assertIn("Borrower identity and pawn ticket checked", memo_text)
        self.assertEqual(client.get(release_url).content, memo.content)
        from apps.tenant_apps.loans.selectors.reports import (
            get_pawn_loan_reports,
            get_pawn_party_statement,
        )

        reports = get_pawn_loan_reports(as_of_date=self.today)
        registered = next(row for row in reports.portfolio if row.loan.pk == loan.pk)
        self.assertEqual(registered.loan.loan_number, loan.loan_number)
        self.assertEqual(registered.balance.total_due, 0)
        self.assertIn(release, reports.daily_releases)
        statement = get_pawn_party_statement(
            party_id=borrower.pk, as_of_date=self.today
        )
        self.assertEqual([row.loan.pk for row in statement.loans], [loan.pk])
        self.assertEqual(statement.total_due, 0)
