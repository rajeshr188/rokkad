import time
import uuid
from datetime import date
from unittest.mock import patch

from django.core.exceptions import PermissionDenied
from django.db import connection, transaction, DatabaseError
from django.urls import reverse

from apps.tenancy.context import without_workspace_context
from apps.tenant_apps.loans.models import (
    PaperClosureTransition,
    PawnReleaseBatch,
    PawnLoanRelease,
    LoanNumberSequence,
)
from apps.tenant_apps.loans.services.paper_closures import (
    preview_paper_closures,
    complete_paper_closures,
    set_paper_transition,
)
from apps.tenant_apps.loans.services.pawn_reversal import reverse_pawn_loan_event
from apps.tenant_apps.loans.tests.test_release_batches import ReleaseBatchFixture
from apps.tenant_apps.loans.tests.test_opening_release import OpeningReleaseFixture


class PaperClosureTests(ReleaseBatchFixture):
    def test_fifty_real_loans_preview_and_complete(self):
        from apps.tenant_apps.loans.models import PawnLoan
        from apps.tenant_apps.loans.services import (
            approve_pawn_loan,
            disburse_pawn_loan,
        )

        license, series = self.loans[0].license, self.loans[0].series
        for index in range(48):
            response = self.client.post(
                reverse("loans:pawn_loan_create"), self._payload(license, series)
            )
            self.assertEqual(response.status_code, 302)
            loan = PawnLoan.objects.latest("pk")
            approve_pawn_loan(loan.pk, actor=self.owner)
            disburse_pawn_loan(
                loan.pk, effective_date=date(2026, 7, 18), actor=self.owner
            )
            self.loans.append(loan)
        started = time.monotonic()
        command = self.paper_command()
        preview_seconds = time.monotonic() - started
        started = time.monotonic()
        batch = complete_paper_closures(**command)
        complete_seconds = time.monotonic() - started
        self.assertEqual(batch.lines.count(), 50)
        self.assertEqual(PawnLoan.objects.filter(state="CLOSED").count(), 50)
        self.assertEqual(
            sum(line.release.settlement_amount for line in batch.lines.all()),
            batch.total_amount,
        )
        print(
            f"PAPER_50 preview={preview_seconds:.3f}s complete={complete_seconds:.3f}s"
        )

    def test_staff_permissions_csrf_and_date_change(self):
        from django.contrib.auth import get_user_model
        from django.contrib.auth.models import Permission
        from apps.orgs.models import Membership, Role, Company
        from apps.tenancy.testing import workspace_role_permissions

        member = get_user_model().objects.create_user(username="paper-clerk")
        role, _ = Role.objects.get_or_create(name="Member")
        Membership.objects.create(company=self.tenant, user=member, role=role)
        grants = workspace_role_permissions(role, self.tenant)
        grants.clear()
        grants.add(
            Permission.objects.get(
                content_type__app_label="orgs",
                content_type__model="company",
                codename="data_view",
            )
        )
        command = self.paper_command()
        with self.assertRaises(PermissionDenied):
            complete_paper_closures(**{**command, "actor": member})
        self.client.handler.enforce_csrf_checks = True
        url = reverse(
            "workspace_loans:paper_closure_create",
            kwargs={"workspace_slug": self.tenant.slug},
        )
        self.assertEqual(self.client.post(url, {}).status_code, 403)
        self.client.handler.enforce_csrf_checks = False
        other = Company.objects.create(
            name="Other paper workspace",
            schema_name=uuid.uuid4().hex,
            owner=self.owner,
            creator=self.owner,
        )
        with self.assertRaises(PermissionDenied):
            complete_paper_closures(**{**command, "workspace": other})
        self.client.force_login(member)
        self.assertEqual(self.client.get(url).status_code, 403)
        settings_url = reverse(
            "workspace_loans:paper_closure_settings",
            kwargs={"workspace_slug": self.tenant.slug},
        )
        self.assertEqual(
            self.client.post(settings_url, {"retired": "on"}).status_code, 403
        )

    def paper_command(self, loans=None, day=date(2026, 7, 18)):
        loans = loans or self.loans
        preview = preview_paper_closures(
            workspace=self.tenant,
            actor=self.owner,
            loan_ids=[loan.pk for loan in loans],
            closure_date=day,
        )
        return dict(
            workspace=self.tenant,
            actor=self.owner,
            request_key=uuid.uuid4(),
            quote_token=preview["token"],
            confirmed=True,
            paper_reference="Book 2 / page 7",
            rows=[
                dict(
                    loan_id=row["loan"].pk,
                    amount=str(row["amount"]),
                    paid_by=row["loan"].borrower.display_name,
                    collector_name=row["loan"].borrower.display_name,
                )
                for row in preview["rows"]
            ],
        )

    def test_backdated_paper_closure_retry_reversal_and_print_evidence(self):
        with patch("django.utils.timezone.localdate", return_value=date(2026, 7, 20)):
            command = self.paper_command()
            batch = complete_paper_closures(**command)
            self.assertEqual(batch.effective_date, date(2026, 7, 18))
            self.assertEqual(batch.mode, "PAPER")
            self.assertEqual(batch.lines.count(), 2)
            self.assertEqual(complete_paper_closures(**command).pk, batch.pk)
            release = batch.lines.first().release
            self.assertIsNone(release.items.get().returned_at)
            self.assertEqual(
                release.loan_event.payload["release"]["paper_closure"][
                    "date_precision"
                ],
                "DAY",
            )
            from apps.tenant_apps.loans.documents.payloads import (
                PawnLoanDocumentProjectionBuilder,
            )

            payload = PawnLoanDocumentProjectionBuilder.release_memo(release)
            self.assertIn(("Paper reference", "Book 2 / page 7"), payload.details)
            reverse_pawn_loan_event(
                release.loan_event_id, actor=self.owner, reason="Wrong paper line"
            )
            release.loan.refresh_from_db()
            self.assertEqual(release.loan.state, "ACTIVE")
            self.assertEqual(batch.lines.count(), 2)
            self.assertEqual(complete_paper_closures(**command).pk, batch.pk)

    def test_late_failure_rolls_back_numbers_and_first_closure(self):
        command = self.paper_command()
        command["rows"][1]["amount"] = "1"
        before = list(LoanNumberSequence.objects.order_by("pk").values())
        with self.assertRaisesMessage(ValueError, "must equal"):
            complete_paper_closures(**command)
        self.assertFalse(PawnReleaseBatch.objects.exists())
        self.assertFalse(PawnLoanRelease.objects.exists())
        self.assertEqual(
            before, list(LoanNumberSequence.objects.order_by("pk").values())
        )

    def test_quote_expiry_stale_dates_and_fifty_one_boundary(self):
        command = self.paper_command()
        with patch("django.core.signing.time.time", return_value=time.time() + 601):
            with self.assertRaisesMessage(ValueError, "expired"):
                complete_paper_closures(**command)
        for day in (date(2026, 7, 17), date(2026, 7, 19)):
            if day.day == 17:
                preview = preview_paper_closures(
                    workspace=self.tenant,
                    actor=self.owner,
                    loan_ids=[self.loans[0].pk],
                    closure_date=day,
                )
                self.assertIn(
                    "before the original loan date", preview["rows"][0]["error"]
                )
            else:
                with self.assertRaisesMessage(ValueError, "today or earlier"):
                    preview_paper_closures(
                        workspace=self.tenant,
                        actor=self.owner,
                        loan_ids=[self.loans[0].pk],
                        closure_date=day,
                    )
        with self.assertRaisesMessage(ValueError, "1–50"):
            preview_paper_closures(
                workspace=self.tenant,
                actor=self.owner,
                loan_ids=list(range(1, 52)),
                closure_date=date(2026, 7, 18),
            )
        self.loans[0].refresh_from_db()
        self.loans[0].save()
        with self.assertRaisesMessage(ValueError, "changed"):
            complete_paper_closures(**command)

    def test_retirement_rechecks_inflight_review_and_requires_exception(self):
        command = self.paper_command()
        set_paper_transition(
            workspace=self.tenant,
            actor=self.owner,
            system_first_date=date(2026, 7, 18),
            retired=True,
            reason="Book reconciled",
        )
        with self.assertRaisesMessage(ValueError, "exception reason"):
            complete_paper_closures(**command)
        preview = preview_paper_closures(
            workspace=self.tenant,
            actor=self.owner,
            loan_ids=[self.loans[0].pk],
            closure_date=date(2026, 7, 18),
            exception_reason="Late paper discovery",
        )
        command.update(quote_token=preview["token"], rows=command["rows"][:1])
        batch = complete_paper_closures(**command)
        self.assertEqual(batch.exception_reason, "Late paper discovery")

    def test_http_partial_selection_retains_other_rows_and_exports_csv(self):
        url = reverse(
            "workspace_loans:paper_closure_create",
            kwargs={"workspace_slug": self.tenant.slug},
        )
        self.assertContains(
            self.client.get(url, follow=True), "Record a settlement already completed"
        )
        data = {
            "action": "review",
            "loans": [str(loan.pk) for loan in self.loans],
            "closure_date": "2026-07-18",
            "paper_reference": "Page 8",
            "request_key": str(uuid.uuid4()),
        }
        response = self.client.post(url, data)
        self.assertContains(response, "Check against your paper book")
        self.assertEqual(
            response.context["rows"][0]["form"]["paid_by"].value(),
            self.loans[0].borrower.display_name,
        )
        data.update(
            action="complete",
            quote_token=response.context["header"]["quote_token"].value(),
            confirmed="on",
        )
        for index, row in enumerate(response.context["rows"]):
            for name in row["form"].fields:
                if name != "include":
                    data[f'row_{row["loan"].pk}-{name}'] = (
                        row["form"][name].value() or ""
                    )
            if index == 0:
                data[f'row_{row["loan"].pk}-include'] = "on"
        response = self.client.post(url, data)
        self.assertContains(response, "1 closures recorded")
        self.assertEqual(len(response.context["rows"]), 1)
        self.assertEqual(response.context["rows"][0]["loan"].pk, self.loans[1].pk)
        batch = PawnReleaseBatch.objects.get()
        csv_url = reverse(
            "workspace_loans:paper_closure_csv",
            kwargs={"workspace_slug": self.tenant.slug, "batch_pk": batch.pk},
        )
        self.assertContains(self.client.get(csv_url), "Page 8")
        guide = reverse(
            "workspace_loans:paper_closure_guide",
            kwargs={"workspace_slug": self.tenant.slug},
        )
        self.assertContains(self.client.get(guide), "Moving away from paper")

    def test_transition_rls_and_immutable_paper_evidence(self):
        batch = complete_paper_closures(**self.paper_command())
        role = connection.ops.quote_name("paper_rls_" + uuid.uuid4().hex)
        with connection.cursor() as cursor:
            cursor.execute(f"CREATE ROLE {role} NOLOGIN NOSUPERUSER NOBYPASSRLS")
            cursor.execute(f"GRANT USAGE ON SCHEMA public TO {role}")
            cursor.execute(
                f"GRANT SELECT, INSERT, UPDATE, DELETE ON loans_paperclosuretransition, loans_pawnreleasebatchline TO {role}"
            )
            cursor.execute(
                f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {role}"
            )
        try:
            with connection.cursor() as cursor:
                cursor.execute(f"SET LOCAL ROLE {role}")
            self.assertEqual(PaperClosureTransition.objects.count(), 1)
            with without_workspace_context():
                self.assertFalse(PaperClosureTransition.objects.exists())
                with self.assertRaises(DatabaseError), transaction.atomic():
                    PaperClosureTransition.objects.bulk_create(
                        [PaperClosureTransition(workspace_id=self.tenant.pk)]
                    )
            with self.assertRaises(DatabaseError), transaction.atomic():
                batch.lines.update(paid_by="Rewritten payer")
        finally:
            with connection.cursor() as cursor:
                cursor.execute("RESET ROLE")
                cursor.execute(f"DROP OWNED BY {role}")
                cursor.execute(f"DROP ROLE {role}")

    def mistaken_case(self, *, handover=False):
        from apps.tenant_apps.loans.services.paper_handover import (
            preview_paper_handover,
            confirm_paper_handover,
        )

        command = self.paper_command()
        for row in command["rows"]:
            row["basis"] = "PAPER_SETTLEMENT"
        batch = complete_paper_closures(**command)
        release = batch.lines.order_by("pk").first().release
        loan = release.loan
        if handover:
            data = dict(
                date="2026-07-18",
                recipient="Fictional recipient",
                reference="Fictional confirmation",
                request_key=uuid.uuid4().hex,
            )
            _, token = preview_paper_handover(loan.pk, actor=self.owner, data=data)
            confirm_paper_handover(
                loan.pk, actor=self.owner, data=data, review_token=token, confirmed=True
            )
        facts = dict(
            cash_received=False,
            collateral_never_left=True,
            item_ids=list(loan.collateral_items.values_list("pk", flat=True)),
            reason="Whole closure and handover entries mistaken; checked item in vault.",
            reference="Fictional checked source",
            request_key=uuid.uuid4().hex,
        )
        return batch, release, loan, facts

    def test_mistaken_closure_preflight_names_later_handover_without_writing(self):
        from apps.tenant_apps.loans.services.pawn_reversal import (
            assess_pawn_loan_event_reversal,
        )

        _, release, loan, _ = self.mistaken_case(handover=True)
        count = loan.loan_events.count()
        readiness = assess_pawn_loan_event_reversal(release.loan_event)
        self.assertFalse(readiness.can_reverse)
        self.assertIn("later customer handover", readiness.blocker)
        with self.assertRaisesMessage(ValueError, "later customer handover"):
            reverse_pawn_loan_event(
                release.loan_event_id, actor=self.owner, reason="Mistake"
            )
        self.assertEqual(count, loan.loan_events.count())

    def test_mistaken_closure_preview_commit_retry_and_independent_neighbour(self):
        from copy import deepcopy
        from apps.tenant_apps.loans.services.mistaken_closures import (
            preview_mistaken_closure,
            correct_mistaken_closure,
        )
        from apps.tenant_apps.loans.selectors.recorded_custody import (
            current_custody_history,
        )

        batch, release, loan, facts = self.mistaken_case(handover=True)
        original = deepcopy(release.loan_event.payload)
        count = loan.loan_events.count()
        header = batch.total_amount
        review, token = preview_mistaken_closure(loan.pk, actor=self.owner, data=facts)
        loan.refresh_from_db()
        self.assertEqual(loan.state, "CLOSED")
        self.assertEqual(loan.loan_events.count(), count)
        self.assertEqual(review["new_cash"], "0")
        self.assertEqual(review["before"]["state"], "CLOSED")
        self.assertEqual(review["before"]["settlement"], str(release.settlement_amount))
        self.assertEqual(review["state"], "ACTIVE")
        event, created = correct_mistaken_closure(
            loan.pk, actor=self.owner, data=facts, review_token=token, confirmed=True
        )
        self.assertTrue(created)
        self.assertEqual(
            correct_mistaken_closure(
                loan.pk,
                actor=self.owner,
                data=facts,
                review_token=token,
                confirmed=True,
            ),
            (event, False),
        )
        loan.refresh_from_db()
        self.assertEqual(loan.state, "ACTIVE")
        self.assertEqual(event.effective_date, release.effective_date)
        item = loan.collateral_items.get()
        self.assertEqual(item.custody_state, "IN_VAULT")
        self.assertEqual(
            [r.to_state for r in current_custody_history(item)], ["IN_VAULT"]
        )
        release.loan_event.refresh_from_db()
        self.assertEqual(release.loan_event.payload, original)
        batch.refresh_from_db()
        self.assertEqual(batch.total_amount, header)
        other = batch.lines.exclude(release=release).get().release
        other.loan.refresh_from_db()
        self.assertEqual(other.loan.state, "CLOSED")
        self.assertFalse(hasattr(other, "reversal"))

    def test_mixed_daily_cash_keeps_actual_receipt_after_mistaken_closure(self):
        from apps.tenant_apps.loans.models import PawnLoan, PawnLoanCurrentBalance
        from apps.tenant_apps.loans.services.current_state_payments import (
            record_current_state_payment,
        )
        from apps.tenant_apps.loans.services.mistaken_closures import (
            preview_mistaken_closure,
            correct_mistaken_closure,
        )

        _, release, loan, facts = self.mistaken_case()
        _, token = preview_mistaken_closure(loan.pk, actor=self.owner, data=facts)
        correction, _ = correct_mistaken_closure(
            loan.pk, actor=self.owner, data=facts, review_token=token, confirmed=True
        )
        day = release.effective_date
        current = PawnLoan.objects.create(
            workspace=self.tenant,
            borrower=loan.borrower,
            license=loan.license,
            series=loan.series,
            product_version=loan.product_version,
            loan_number="MIXED-001",
            loan_date=day,
            state="ACTIVE",
            principal_amount=1000,
            monthly_interest_rate=2,
            tenure_months=6,
        )
        balance = PawnLoanCurrentBalance.objects.create(
            workspace=self.tenant,
            loan=current,
            source=PawnLoanCurrentBalance.Source.CURRENT_STATE,
            position_date=day,
            principal_outstanding=1000,
            interest_outstanding=0,
            fees_outstanding=0,
            source_fingerprint="mixed-daybook-fixture",
        )
        receipt = record_current_state_payment(
            current.pk,
            actor=self.owner,
            payment_date=day,
            principal_paid=125,
            expected_revision=balance.revision,
            recognize_interest=False,
        )

        url = reverse("workspace_loans:pawn_loan_reports", args=[self.tenant.slug])
        for section in ("cash_daybook", "daily"):
            with self.subTest(section=section):
                response = self.client.get(
                    url,
                    dict(
                        section=section,
                        as_of=day.isoformat(),
                        from_date=day.isoformat(),
                        series=loan.series_id,
                    ),
                )
                self.assertEqual(response.status_code, 200)
                report = response.context["owner_report"]
                columns = report["columns"]
                cash_in = columns.index("Cash in (INR)")
                source = columns.index("Source event")
                rows = {row["cells"][source]: row["cells"] for row in report["rows"]}
                for event in (release.loan_event, correction):
                    row = rows[f"{event.get_event_kind_display()} #{event.pk}"]
                    self.assertEqual((row[1], row[cash_in]), (day, 0))
                self.assertEqual(rows[f"Payment receipt #{receipt.pk}"][cash_in], 125)
                self.assertEqual(report["totals"][cash_in], 125)

    def test_mistaken_closure_refuses_actual_cash_unknown_custody_and_unchecked_items(
        self,
    ):
        from apps.tenant_apps.loans.services.mistaken_closures import (
            preview_mistaken_closure,
        )

        _, _, loan, facts = self.mistaken_case()
        for changes in (
            {"cash_received": True},
            {"cash_received": 0},
            {"collateral_never_left": False},
            {"item_ids": []},
        ):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                preview_mistaken_closure(
                    loan.pk, actor=self.owner, data=dict(facts, **changes)
                )
        loan.refresh_from_db()
        self.assertEqual(loan.state, "CLOSED")

    def test_mistaken_closure_refuses_stale_review_and_late_failure_rolls_back(self):
        from apps.tenant_apps.loans.services.mistaken_closures import (
            preview_mistaken_closure,
            correct_mistaken_closure,
        )

        _, release, loan, facts = self.mistaken_case()
        _, token = preview_mistaken_closure(loan.pk, actor=self.owner, data=facts)
        with self.assertRaisesMessage(ValueError, "changed"):
            correct_mistaken_closure(
                loan.pk,
                actor=self.owner,
                data=dict(facts, reason="Different reason"),
                review_token=token,
                confirmed=True,
            )
        count = loan.loan_events.count()
        with patch(
            "apps.tenant_apps.loans.services.obligations.reconcile_loan_obligations",
            side_effect=ValueError("Late failure"),
        ):
            with self.assertRaisesMessage(ValueError, "Late failure"):
                correct_mistaken_closure(
                    loan.pk,
                    actor=self.owner,
                    data=facts,
                    review_token=token,
                    confirmed=True,
                )
        loan.refresh_from_db()
        self.assertEqual(loan.state, "CLOSED")
        self.assertEqual(loan.loan_events.count(), count)
        release.refresh_from_db()
        self.assertFalse(hasattr(release, "reversal"))

    def test_release_detail_separates_original_and_later_handover(self):
        _, release, _, _ = self.mistaken_case(handover=True)
        page = self.client.get(
            reverse(
                "workspace_loans:pawn_release_detail",
                args=[self.tenant.slug, release.pk],
            )
        )
        self.assertContains(page, "Handover unspecified in original release")
        self.assertContains(page, "Later handover confirmation")
        self.assertContains(page, "Current recorded custody")
        self.assertNotContains(page, "Customer handover unconfirmed")
        self.assertContains(
            page, "Review the original receipt or other payment evidence"
        )
        self.assertNotContains(page, "Open payment receipt PDF")

    def test_independent_batch_meaning_uses_embedded_source_not_display_payer(self):
        from apps.tenant_apps.loans.selectors.release_batches import (
            has_independent_settlements,
        )
        from apps.tenant_apps.loans.services.recorded_settlement_corrections import (
            terminal_for,
        )

        batch, release, loan, _ = self.mistaken_case()
        self.assertTrue(has_independent_settlements(batch))
        batch.paid_by = "Any display text"
        self.assertTrue(has_independent_settlements(batch))
        self.assertEqual(
            terminal_for(
                loan, list(loan.loan_events.exclude(event_kind="REVERSAL"))
            ).pk,
            release.loan_event_id,
        )
        batch.mode = "COUNTER"
        self.assertFalse(has_independent_settlements(batch))

    def test_mistaken_closure_http_preview_confirm_and_blank_attestations(self):
        _, _, loan, facts = self.mistaken_case(handover=True)
        url = reverse(
            "workspace_loans:pawn_loan_correct_mistaken_closure",
            args=[self.tenant.slug, loan.pk],
        )
        page = self.client.get(url)
        self.assertIsNone(page.context["form"]["cash_received"].value())
        self.assertIsNone(page.context["form"]["collateral_never_left"].value())
        self.client.handler.enforce_csrf_checks = True
        self.assertEqual(self.client.post(url, {}).status_code, 403)
        self.client.handler.enforce_csrf_checks = False
        data = dict(
            cash_received="no",
            collateral_never_left="never",
            item_ids=facts["item_ids"],
            reason=facts["reason"],
            reference=facts["reference"],
            request_key=facts["request_key"],
            action="preview",
        )
        page = self.client.post(url, data)
        self.assertIsNotNone(page.context["review"], page.context["form"].errors)
        data.update(
            action="confirm",
            review_token=page.context["form"]["review_token"].value(),
            confirmed="on",
        )
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.assertEqual(self.client.post(url, data).status_code, 302)
        loan.refresh_from_db()
        self.assertEqual(loan.state, "ACTIVE")

    def test_mistaken_closure_requires_authority_and_immutable_restricted_evidence(
        self,
    ):
        from django.contrib.auth import get_user_model
        from apps.tenant_apps.loans import models as m
        from apps.tenant_apps.loans.services.mistaken_closures import (
            preview_mistaken_closure,
            correct_mistaken_closure,
        )

        _, _, loan, facts = self.mistaken_case()
        stranger = get_user_model().objects.create_user(username="no-closure-authority")
        with self.assertRaises(PermissionDenied):
            preview_mistaken_closure(loan.pk, actor=stranger, data=facts)
        _, token = preview_mistaken_closure(loan.pk, actor=self.owner, data=facts)
        event, _ = correct_mistaken_closure(
            loan.pk, actor=self.owner, data=facts, review_token=token, confirmed=True
        )
        log = loan.change_log.get(metadata__reversal_event_id=event.pk)
        role = connection.ops.quote_name("closure_rls_" + uuid.uuid4().hex)
        with connection.cursor() as cursor:
            cursor.execute(f"CREATE ROLE {role} NOLOGIN NOSUPERUSER NOBYPASSRLS")
            cursor.execute(f"GRANT USAGE ON SCHEMA public TO {role}")
            cursor.execute(
                f"GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {role}"
            )
            cursor.execute(
                f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {role}"
            )
        try:
            with connection.cursor() as cursor:
                cursor.execute(f"SET LOCAL ROLE {role}")
            with (
                self.assertRaisesMessage(DatabaseError, "immutable"),
                transaction.atomic(),
            ):
                m.LoanChangeLog.objects.filter(pk=log.pk).update(
                    reason="Tampered source"
                )
            with without_workspace_context():
                self.assertFalse(m.LoanChangeLog.objects.filter(pk=log.pk).exists())
                self.assertFalse(m.PawnLoanEvent.objects.filter(pk=event.pk).exists())
                with self.assertRaises(DatabaseError), transaction.atomic():
                    m.LoanChangeLog.objects.bulk_create(
                        [
                            m.LoanChangeLog(
                                workspace_id=self.tenant.pk,
                                loan=loan,
                                event_kind="REVERSAL_RECORDED",
                                reason="Foreign context",
                                metadata=log.metadata,
                                actor=self.owner,
                            )
                        ]
                    )
        finally:
            with connection.cursor() as cursor:
                cursor.execute("RESET ROLE")
                cursor.execute(f"DROP OWNED BY {role}")
                cursor.execute(f"DROP ROLE {role}")


class PaperOpeningTests(OpeningReleaseFixture):
    def test_opening_false_completed_closure_and_later_handover_correct_together(self):
        from apps.tenant_apps.loans.services.paper_handover import (
            preview_paper_handover,
            confirm_paper_handover,
        )
        from apps.tenant_apps.loans.services.mistaken_closures import (
            preview_mistaken_closure,
            correct_mistaken_closure,
        )
        from apps.tenant_apps.loans.selectors.continuation import (
            resolve_loan_continuation,
        )
        from apps.tenant_apps.loans.selectors.recorded_custody import (
            current_custody_history,
        )

        self.day = date(2021, 2, 5)
        expected = resolve_loan_continuation(
            self.loan, as_of_date=self.day
        ).collection_balance
        preview = preview_paper_closures(
            workspace=self.tenant,
            actor=self.actor,
            loan_ids=[self.loan.pk],
            closure_date=date(2021, 2, 2),
        )
        batch = complete_paper_closures(
            workspace=self.tenant,
            actor=self.actor,
            request_key=uuid.uuid4(),
            quote_token=preview["token"],
            confirmed=True,
            paper_reference="Fictional source",
            rows=[
                dict(
                    loan_id=self.loan.pk,
                    amount=str(preview["rows"][0]["amount"]),
                    basis="PAPER_SETTLEMENT",
                )
            ],
        )
        handover = dict(
            date="2021-02-04",
            recipient="Fictional recipient",
            reference="False later assertion",
            request_key=uuid.uuid4().hex,
        )
        _, token = preview_paper_handover(self.loan.pk, actor=self.actor, data=handover)
        confirm_paper_handover(
            self.loan.pk,
            actor=self.actor,
            data=handover,
            review_token=token,
            confirmed=True,
        )
        facts = dict(
            cash_received=False,
            collateral_never_left=True,
            item_ids=[self.item.pk],
            reason="False closure and later handover",
            reference="Checked physical item and source",
            request_key=uuid.uuid4().hex,
        )
        review, token = preview_mistaken_closure(
            self.loan.pk, actor=self.actor, data=facts
        )
        self.assertEqual(review["total"], str(expected.total_due))
        correct_mistaken_closure(
            self.loan.pk,
            actor=self.actor,
            data=facts,
            review_token=token,
            confirmed=True,
        )
        self.loan.refresh_from_db()
        self.item.refresh_from_db()
        self.assertEqual(self.loan.state, "ACTIVE")
        self.assertEqual(
            resolve_loan_continuation(
                self.loan, as_of_date=self.day
            ).collection_balance.total_due,
            expected.total_due,
        )
        self.assertEqual(
            [row.to_state for row in current_custody_history(self.item)], ["IN_VAULT"]
        )
        self.assertEqual(
            batch.lines.get().release.loan_event.effective_date, date(2021, 2, 2)
        )

    def test_mistaken_opening_closure_restores_dated_checkpoint_and_interest(self):
        from apps.tenant_apps.loans.services.mistaken_closures import (
            preview_mistaken_closure,
            correct_mistaken_closure,
        )
        from apps.tenant_apps.loans.selectors.continuation import (
            resolve_loan_continuation,
        )
        from apps.tenant_apps.loans.selectors.balances import get_pawn_loan_balance

        later = date(2021, 3, 5)
        expected = resolve_loan_continuation(
            self.loan, as_of_date=later
        ).collection_balance
        result = self.release()
        source = result.loan_event.payload_fingerprint
        self.day = later
        facts = dict(
            cash_received=False,
            collateral_never_left=True,
            item_ids=[self.item.pk],
            reason="Fictional false closure; item never moved",
            reference="Checked source",
            request_key=uuid.uuid4().hex,
        )
        review, token = preview_mistaken_closure(
            self.loan.pk, actor=self.actor, data=facts
        )
        self.assertEqual(review["principal"], str(expected.principal_outstanding))
        self.assertEqual(review["interest"], str(expected.interest_outstanding))
        event, _ = correct_mistaken_closure(
            self.loan.pk,
            actor=self.actor,
            data=facts,
            review_token=token,
            confirmed=True,
        )
        self.assertEqual(event.effective_date, result.loan_event.effective_date)
        self.loan.refresh_from_db()
        current = resolve_loan_continuation(
            self.loan, as_of_date=later
        ).collection_balance
        self.assertEqual(current.total_due, expected.total_due)
        self.assertEqual(
            get_pawn_loan_balance(
                self.loan, as_of_date=result.loan_event.effective_date
            ).principal_outstanding,
            1000,
        )
        result.loan_event.refresh_from_db()
        self.assertEqual(result.loan_event.payload_fingerprint, source)

    def test_imported_paper_closure_concession_and_later_event_guard(self):
        self.day = date(2021, 2, 5)
        preview = preview_paper_closures(
            workspace=self.tenant,
            actor=self.actor,
            loan_ids=[self.loan.pk],
            closure_date=date(2021, 2, 2),
        )
        self.assertEqual(preview["rows"][0]["amount"], 1010)
        command = dict(
            workspace=self.tenant,
            actor=self.actor,
            request_key=uuid.uuid4(),
            quote_token=preview["token"],
            confirmed=True,
            rows=[
                dict(
                    loan_id=self.loan.pk,
                    amount="1005",
                    concession="5",
                    concession_reason="Paper agreement",
                    paid_by="Family payer",
                    collector_name=self.loan.borrower.display_name,
                )
            ],
        )
        batch = complete_paper_closures(**command)
        release = batch.lines.get().release
        self.assertEqual(release.interest_concession_amount, 5)
        reverse_pawn_loan_event(
            release.loan_event_id, actor=self.actor, reason="Wrong date in paper book"
        )
        preview = preview_paper_closures(
            workspace=self.tenant,
            actor=self.actor,
            loan_ids=[self.loan.pk],
            closure_date=date(2021, 2, 2),
        )
        self.assertIn("Later activity", preview["rows"][0]["error"])
