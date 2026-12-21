"""Concurrent ticket issue and counter writes use real PostgreSQL transactions."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import date
from threading import Barrier
from unittest.mock import patch
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.db import IntegrityError, connections, transaction
from django.test import TransactionTestCase, override_settings
from django.utils import timezone

from apps.orgs.models import Company, Membership, Role
from apps.tenancy.context import workspace_context
from apps.tenant_apps.party.models import Party
from apps.tenant_apps.loans import models as m
from apps.tenant_apps.loans.services import pawn_drafts, pawn_lifecycle, loan_workflow
from apps.tenant_apps.loans.services.product_catalog import _seed_default_loan_products
from . import test_pawn_draft_ui as fixtures, test_draft_submissions as submissions


class NumberingConcurrencyTests(TransactionTestCase):
    def test_paper_original_claim_and_new_approval_share_reserved_register_safely(self):
        from apps.tenant_apps.loans.services.license_series import (
            reserve_sequence_through,
        )
        from apps.tenant_apps.loans.services.completed_payouts import (
            completed_payout_defaults,
            preview_completed_payout,
            record_completed_payout,
        )
        from apps.tenant_apps.loans.services.recorded_history import (
            new_recording_intent,
        )

        current, paper = self.loans
        with workspace_context(self.tenant.pk):
            reserve_sequence_through(
                series=self.series,
                document_kind="PAWN_LOAN",
                last_used_number=5000,
                evidence_reference="Fictional historical book through 5000",
                actor=self.owner,
            )
            prefix = m.LoanNumberSequence.objects.get(
                series=self.series, document_kind="PAWN_LOAN"
            ).prefix
            values = completed_payout_defaults(paper) | dict(
                number=prefix + "00001",
                source_reference="Historical book 1",
                reason="Original payout already completed",
                confirmed_rule=True,
            )
            intent = new_recording_intent(
                workspace=self.tenant, actor=self.owner, draft_id=paper.pk
            )
            _, review, _ = preview_completed_payout(
                workspace=self.tenant,
                actor=self.owner,
                loan_id=paper.pk,
                values=values,
                intent_token=intent,
            )

        def approve():
            return pawn_lifecycle.approve_pawn_loan(
                current.pk, actor=self.owner
            ).payload["loan_number"]

        def record():
            loan, _ = record_completed_payout(
                workspace=self.tenant,
                actor=self.owner,
                loan_id=paper.pk,
                values=values,
                intent_token=intent,
                review_token=review,
                confirmed=True,
            )
            return loan.loan_number

        results = self.race([approve, record])
        self.assertEqual(set(results), {prefix + "05001", prefix + "00001"})
        with workspace_context(self.tenant.pk):
            self.assertEqual(
                m.LoanNumberSequence.objects.get(
                    series=self.series, document_kind="PAWN_LOAN"
                ).next_number,
                5002,
            )

    def test_populated_numbering_migration_preserves_issued_rows_and_counter(self):
        from django.db.migrations.executor import MigrationExecutor
        from apps.tenancy.testing import historical_migration_database
        from apps.tenant_apps.loans.services.number_allocation import (
            allocate_pawn_loan_number,
        )

        with workspace_context(self.tenant.pk):
            for loan in self.loans:
                loan.loan_number = allocate_pawn_loan_number(
                    series=self.series, actor=self.owner
                ).value
                loan.save(update_fields=["loan_number"])
            sequences = list(m.LoanNumberSequence.objects.all())
        membership = Membership.objects.get(company=self.tenant, user=self.owner)
        old = [("loans", "0093_loan_entry_preference")]
        with historical_migration_database(
            self, old, [membership, *self.loans, *sequences]
        ) as (target, old_apps):
            original = list(
                old_apps.get_model("loans", "PawnLoan")
                .objects.using(target.alias)
                .order_by("pk")
                .values()
            )
            counters = list(
                old_apps.get_model("loans", "LoanNumberSequence")
                .objects.using(target.alias)
                .order_by("pk")
                .values()
            )
            new = [("loans", "0094_number_at_approval")]
            executor = MigrationExecutor(target)
            executor.migrate(new)
            apps = executor.loader.project_state(new).apps
            model = apps.get_model("loans", "PawnLoan")
            self.assertEqual(
                list(model.objects.using(target.alias).order_by("pk").values()),
                original,
            )
            self.assertEqual(
                list(
                    apps.get_model("loans", "LoanNumberSequence")
                    .objects.using(target.alias)
                    .order_by("pk")
                    .values()
                ),
                counters,
            )
            self.assertTrue(model._meta.get_field("loan_number").null)

            # Carry the same issued rows through both upgrades, checking each boundary.
            before = [("loans", "0113_current_state_dated_release")]
            after = [("loans", "0114_pawnloan_sequence_number")]
            executor = MigrationExecutor(target)
            executor.migrate(before)
            old_apps = executor.loader.project_state(before).apps
            alias = target.alias
            old_loans = old_apps.get_model("loans", "PawnLoan").objects.using(alias)
            original = list(old_loans.order_by("pk").values())
            counters = list(
                old_apps.get_model("loans", "LoanNumberSequence")
                .objects.using(alias)
                .order_by("pk")
                .values()
            )
            executor = MigrationExecutor(target)
            executor.migrate(after)
            apps = executor.loader.project_state(after).apps
            loans = apps.get_model("loans", "PawnLoan").objects.using(alias)
            self.assertEqual(
                list(loans.order_by("pk").values()),
                [dict(row, sequence_number=None) for row in original],
            )
            self.assertEqual(
                list(
                    apps.get_model("loans", "LoanNumberSequence")
                    .objects.using(alias)
                    .order_by("pk")
                    .values()
                ),
                counters,
            )

            # Rehearse an explicit mapping of these fictional issued references.
            first, second = [row["id"] for row in original]
            loans.filter(pk=first).update(sequence_number=1)
            for invalid in (0, 1):
                with self.assertRaises(IntegrityError), transaction.atomic(using=alias):
                    loans.filter(pk=second).update(sequence_number=invalid)
            loans.filter(pk=second).update(sequence_number=2)
            self.assertEqual(
                list(
                    loans.order_by("pk").values_list("loan_number", "sequence_number")
                ),
                [(row["loan_number"], i) for i, row in enumerate(original, 1)],
            )
            mapped = list(loans.order_by("pk").values())
            scoped = [("loans", "0117_scope_pawn_ticket_references")]
            executor = MigrationExecutor(target)
            executor.migrate(scoped)
            new_apps = executor.loader.project_state(scoped).apps
            new_loans = new_apps.get_model("loans", "PawnLoan").objects.using(alias)
            self.assertEqual(list(new_loans.order_by("pk").values()), mapped)

    def test_saved_terms_upgrade_keeps_versioned_agreements_and_ticket_facts(self):
        from django.db.migrations.executor import MigrationExecutor
        from apps.tenancy.testing import historical_migration_database

        with workspace_context(self.tenant.pk):
            pawn_lifecycle.approve_pawn_loan(self.loans[0].pk, actor=self.owner)
            sources = [
                *self.loans,
                *m.LoanNumberSequence.objects.all(),
                *m.PawnCollateralItem.objects.all(),
            ]
        before = [("loans", "0134_forward_ticket_cutoff")]
        after = [("loans", "0135_current_pawn_saved_terms")]
        with historical_migration_database(self, before, sources) as (target, old_apps):

            def snapshot(apps):
                return {
                    name: list(
                        apps.get_model("loans", name)
                        .objects.using(target.alias)
                        .order_by("pk")
                        .values()
                    )
                    for name in (
                        "PawnLoan",
                        "PawnCollateralItem",
                        "LoanProductVersion",
                        "LoanNumberSequence",
                    )
                }

            original = snapshot(old_apps)
            self.assertTrue(original["PawnLoan"][0]["loan_number"])
            self.assertTrue(original["PawnLoan"][0]["product_version_id"])
            self.assertTrue(original["PawnCollateralItem"])
            executor = MigrationExecutor(target)
            executor.migrate(after)
            self.assertEqual(
                snapshot(executor.loader.project_state(after).apps), original
            )
            nullable = [("loans", "0136_preserve_historical_measurements")]
            executor = MigrationExecutor(target)
            executor.migrate(nullable)
            upgraded = executor.loader.project_state(nullable).apps
            self.assertEqual(snapshot(upgraded), original)
            latest = [("loans", "0137_earlier_unknown_rules")]
            executor.migrate(latest)
            current = snapshot(executor.loader.project_state(latest).apps)
            for row in current["PawnLoan"]:
                self.assertIsNone(row.pop("unknown_rules_recorded_on"))
            self.assertEqual(current, original)
            item = upgraded.get_model("loans", "PawnCollateralItem")
            with target.cursor() as cursor:
                cursor.execute(
                    "SELECT attname FROM pg_attribute WHERE attrelid = %s::regclass AND attname IN ('net_weight','purity_percentage') AND NOT attnotnull",
                    [item._meta.db_table],
                )
                self.assertEqual(
                    {row[0] for row in cursor.fetchall()},
                    {"net_weight", "purity_percentage"},
                )

    _configured_setup = fixtures.PawnDraftUiTests._configured_setup

    def setUp(self):
        self.owner = get_user_model().objects.create_user(
            username="numbering-race-" + uuid4().hex
        )
        self.tenant = Company.objects.create(
            name="Approval numbering",
            schema_name=uuid4().hex,
            owner=self.owner,
            creator=self.owner,
        )
        Membership.objects.create(
            user=self.owner,
            company=self.tenant,
            role=Role.objects.get_or_create(name="Owner")[0],
        )
        self.clock = patch(
            "django.utils.timezone.localdate", return_value=date(2026, 7, 18)
        )
        self.clock.start()
        self.addCleanup(self.clock.stop)
        with workspace_context(self.tenant.pk):
            self.party = Party.objects.create(display_name="Approval customer")
            self.product_version = _seed_default_loan_products()[0]
            m.LoanProductVersion.objects.filter(pk=self.product_version.pk).update(
                status="ACTIVE"
            )
            self.license, self.series = self._configured_setup()
            self.loans = [
                pawn_drafts.create_pawn_draft(
                    submissions.command(self), actor=self.owner
                )
                for _ in range(2)
            ]

    def race(self, calls):
        barrier = Barrier(2)

        def execute(call):
            try:
                with workspace_context(self.tenant.pk):
                    barrier.wait(timeout=15)
                    return call()
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as executor:
            return list(executor.map(execute, calls))

    def test_simultaneous_approvals_receive_distinct_permanent_numbers(self):
        def approve(loan):
            return lambda: pawn_lifecycle.approve_pawn_loan(
                loan.pk, actor=self.owner
            ).payload["loan_number"]

        results = self.race([approve(loan) for loan in self.loans])
        self.assertEqual(len(set(results)), 2)
        with workspace_context(self.tenant.pk):
            self.assertEqual(
                m.LoanNumberSequence.objects.get(
                    series=self.series, document_kind="PAWN_LOAN"
                ).next_number,
                3,
            )
            self.assertEqual(m.PawnLoanApprovalSnapshot.objects.count(), 2)

    def test_simultaneous_current_state_issues_receive_distinct_numbers(self):
        numbers = [
            loan.loan_number for loan, _ in self.race(self.current_issue_calls())
        ]
        self.assertEqual(len(set(numbers)), 2)
        with workspace_context(self.tenant.pk):
            self.assertEqual(
                m.PawnLoanCurrentBalance.objects.filter(
                    loan__loan_number__in=numbers, loan__state="ACTIVE"
                ).count(),
                2,
            )
            self.assertEqual(
                m.LoanNumberSequence.objects.get(
                    series=self.series, document_kind="PAWN_LOAN"
                ).next_number,
                3,
            )

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"],
    )
    def test_simultaneous_chronological_issues_use_stored_numbers_not_counter(self):
        from apps.tenant_apps.loans.services.chronological_issuance import (
            enable_chronological_tickets,
        )

        with workspace_context(self.tenant.pk):
            sequence = enable_chronological_tickets(
                self.series, minimum=101, actor=self.owner
            )
        original_counter = sequence.next_number
        outcomes = self.race(self.current_issue_calls())
        self.assertEqual({loan.sequence_number for loan, _ in outcomes}, {101, 102})
        with workspace_context(self.tenant.pk):
            sequence.refresh_from_db()
            self.assertEqual(sequence.next_number, original_counter)

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"],
    )
    def test_sibling_registers_cannot_race_for_same_licence_ticket(self):
        from apps.tenant_apps.loans.domain.series_numbering import TicketNumberError
        from apps.tenant_apps.loans.services.chronological_issuance import (
            chronological_ticket_proposal,
        )
        from apps.tenant_apps.loans.services.current_state_origination import (
            originate_current_state_loan,
        )
        from apps.tenant_apps.loans.services.license_series import (
            create_configured_series,
        )

        with workspace_context(self.tenant.pk):
            registers = [
                create_configured_series(
                    license=self.license,
                    name=code,
                    code=code,
                    is_active=True,
                    pawn_loan_prefix="A",
                    release_prefix=code + "-",
                    number_width=4,
                    minimum_number=20,
                    maximum_number=100,
                    actor=self.owner,
                )
                for code in ("EAST", "WEST")
            ]
            command = replace(submissions.command(self), product_version_id=None)

        def claim(series):
            try:
                return originate_current_state_loan(
                    replace(command, series_id=series.pk), actor=self.owner
                ).loan_number
            except TicketNumberError as exc:
                self.assertIn("under this licence", str(exc))
                return None

        results = self.race([lambda s=s: claim(s) for s in registers])
        self.assertCountEqual(results, ["A0020", None])
        with workspace_context(self.tenant.pk):
            self.assertEqual(m.PawnLoan.objects.filter(series__in=registers).count(), 1)
            with self.assertRaisesMessage(TicketNumberError, "under this licence"):
                chronological_ticket_proposal(registers[results.index(None)], number=20)

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True, CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"]
    )
    def test_legacy_approval_cannot_reissue_a_chronological_sibling_ticket(self):
        from apps.tenant_apps.loans.services.current_state_origination import (
            originate_current_state_loan,
        )
        from apps.tenant_apps.loans.services.number_allocation import (
            NumberAllocationError,
        )

        with workspace_context(self.tenant.pk):
            sibling = self.chronological_sibling()
            issued = originate_current_state_loan(
                replace(
                    submissions.command(self),
                    series_id=sibling.pk,
                    product_version_id=None,
                ),
                actor=self.owner,
            )
            self.assertEqual(issued.loan_number, "PL-A-00001")
            from apps.tenant_apps.loans.services.history_setup import (
                HistorySetupError,
                check_admission_tickets,
            )

            for source, local in (("pl-a-00001", "LOCAL"), ("OLD", "PL-A-00001")):
                with transaction.atomic(), self.assertRaises(HistorySetupError):
                    check_admission_tickets(self.series, source, local, for_update=True)
            with self.assertRaises(NumberAllocationError):
                pawn_lifecycle.approve_pawn_loan(self.loans[0].pk, actor=self.owner)
            self.loans[0].refresh_from_db()
            self.assertIsNone(self.loans[0].loan_number)
            self.assertEqual(
                m.LoanNumberSequence.objects.get(
                    series=self.series, document_kind="PAWN_LOAN"
                ).next_number,
                1,
            )

    def chronological_sibling(self):
        from apps.tenant_apps.loans.services.license_series import (
            create_configured_series,
        )

        return create_configured_series(
            license=self.license,
            name="East",
            code="EAST",
            is_active=True,
            pawn_loan_prefix="PL-A-",
            release_prefix="E-",
            number_width=5,
            minimum_number=1,
            maximum_number=10000,
            actor=self.owner,
        )

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True, CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"]
    )
    def test_legacy_approval_racing_chronological_issue_has_one_winner(self):
        from apps.tenant_apps.loans.domain.series_numbering import TicketNumberError
        from apps.tenant_apps.loans.services.current_state_origination import (
            originate_current_state_loan,
        )
        from apps.tenant_apps.loans.services.number_allocation import (
            NumberAllocationError,
        )

        with workspace_context(self.tenant.pk):
            sibling = self.chronological_sibling()
            command = replace(
                submissions.command(self), series_id=sibling.pk, product_version_id=None
            )

        def legacy():
            try:
                return pawn_lifecycle.approve_pawn_loan(
                    self.loans[0].pk, actor=self.owner
                ).payload["loan_number"]
            except NumberAllocationError:
                return None

        def current():
            try:
                return originate_current_state_loan(
                    command, actor=self.owner
                ).loan_number
            except TicketNumberError:
                return None

        self.assertCountEqual(self.race([legacy, current]), ["PL-A-00001", None])
        with workspace_context(self.tenant.pk):
            self.assertEqual(
                m.PawnLoan.objects.filter(loan_number="PL-A-00001").count(), 1
            )

    def current_issue_calls(self, *, same_token=False):
        from apps.tenant_apps.loans.services.current_state_payout_review import (
            payout_review_token,
        )
        from apps.tenant_apps.loans.services.draft_submissions import (
            draft_submission_id,
            new_draft_submission,
            submit_and_complete_new_loan,
        )
        from apps.tenant_apps.loans.services.pawn_economics import (
            resolve_pawn_draft_economics,
        )

        with workspace_context(self.tenant.pk):
            tokens = [
                new_draft_submission(workspace=self.tenant, actor=self.owner)
                for _ in range(1 if same_token else 2)
            ]
        if same_token:
            tokens *= 2
        command = replace(submissions.command(self), product_version_id=None)
        with workspace_context(self.tenant.pk):
            quote = resolve_pawn_draft_economics(
                workspace_id=command.workspace_id,
                license_id=command.license_id,
                series_id=command.series_id,
                as_of_date=command.loan_date,
                collateral=command.collateral,
                current_settings=True,
            )
            reviews = {
                token: payout_review_token(
                    quote,
                    workspace_id=command.workspace_id,
                    series_id=command.series_id,
                    loan_date=command.loan_date,
                    actor_id=self.owner.pk,
                    submission_id=draft_submission_id(
                        token, workspace=self.tenant, actor=self.owner
                    ),
                )
                for token in set(tokens)
            }

        def issue(token):
            return submit_and_complete_new_loan(
                command,
                actor=self.owner,
                token=token,
                effective_date=command.loan_date,
                current_state=True,
                payout_review=reviews[token],
            )

        return [lambda token=token: issue(token) for token in tokens]

    def test_simultaneous_current_state_retry_issues_once(self):
        outcomes = self.race(self.current_issue_calls(same_token=True))
        self.assertEqual(outcomes[0][0].pk, outcomes[1][0].pk)
        self.assertCountEqual([created for _, created in outcomes], [True, False])
        with workspace_context(self.tenant.pk):
            self.assertEqual(m.PawnLoanCurrentBalance.objects.count(), 1)
            self.assertEqual(
                m.LoanNumberSequence.objects.get(
                    series=self.series, document_kind="PAWN_LOAN"
                ).next_number,
                2,
            )

    def test_competing_current_state_payments_accept_one_balance_revision(self):
        from apps.tenant_apps.loans.services.current_state_payments import (
            CurrentStatePaymentError,
            record_current_state_payment,
        )

        issue, _ = self.current_issue_calls()
        with workspace_context(self.tenant.pk):
            loan, _ = issue()
            principal = loan.current_balance.principal_outstanding
            revision = loan.current_balance.revision

        def pay():
            try:
                return record_current_state_payment(
                    loan.pk,
                    actor=self.owner,
                    payment_date=loan.loan_date,
                    principal_paid=100,
                    expected_revision=revision,
                    recognize_interest=False,
                ).pk
            except CurrentStatePaymentError as exc:
                self.assertIn("loan balance changed", str(exc))
                return None

        outcomes = self.race([pay, pay])
        with workspace_context(self.tenant.pk):
            payment = m.PawnLoanPayment.objects.get(loan=loan)
            self.assertCountEqual(outcomes, [payment.pk, None])
            balance = m.PawnLoanCurrentBalance.objects.get(loan=loan)
            self.assertEqual(balance.revision, revision + 1)
            self.assertEqual(balance.principal_outstanding, principal - 100)
            self.assertEqual(payment.principal_paid, 100)
            change = m.LoanChangeLog.objects.get(
                loan=loan, event_kind="REPAYMENT_RECORDED"
            )
            self.assertEqual(change.metadata["payment_id"], payment.pk)

    def test_numbering_preflight_previews_reconciled_register_without_writes(self):
        import json
        from io import StringIO

        from django.core.management import call_command

        issue, _ = self.current_issue_calls()
        with workspace_context(self.tenant.pk):
            loan, _ = issue()
            m.PawnLoan.objects.filter(pk=loan.pk).update(sequence_number=1)
            sequence = m.LoanNumberSequence.objects.get(
                series=self.series, document_kind="PAWN_LOAN"
            )
        output = StringIO()
        call_command(
            "check_pawn_series_chronology",
            "--workspace-id",
            str(self.tenant.pk),
            "--series-id",
            str(self.series.pk),
            "--issue-date",
            loan.loan_date.isoformat(),
            stdout=output,
        )
        report = json.loads(output.getvalue())
        self.assertEqual(report["number"], 2)
        self.assertEqual(report["earliest_issue_date"], loan.loan_date.isoformat())
        output = StringIO()
        call_command(
            "check_pawn_series_chronology",
            "--workspace-id",
            str(self.tenant.pk),
            "--by-series",
            stdout=output,
        )
        summary = json.loads(output.getvalue())
        register = str(self.series.pk)
        self.assertEqual(summary["series_counts"][register]["numbered_loans"], 1)
        self.assertNotIn("issues", summary)
        self.assertEqual(report["suggested_issue_date"], loan.loan_date.isoformat())
        with workspace_context(self.tenant.pk):
            sequence.refresh_from_db()
            self.assertEqual(sequence.next_number, 2)
            self.assertEqual(
                m.PawnLoan.objects.filter(sequence_number__isnull=False).count(), 1
            )

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"],
    )
    def test_reviewed_ticket_backfill_rejects_stale_book_and_preserves_issued_facts(
        self,
    ):
        import json
        from io import StringIO

        from django.core.management import call_command
        from django.core.management.base import CommandError
        from apps.orgs.audit import AuditLog

        arguments = (
            "--workspace-id",
            str(self.tenant.pk),
            "--series-id",
            str(self.series.pk),
            "--minimum",
            "1",
        )

        def review():
            output = StringIO()
            call_command("reconcile_pawn_ticket_register", *arguments, stdout=output)
            return json.loads(output.getvalue())

        def apply(digest, actor):
            output = StringIO()
            call_command(
                "reconcile_pawn_ticket_register",
                *arguments,
                "--apply",
                "--expected-digest",
                digest,
                "--actor-id",
                str(actor.pk),
                stdout=output,
            )
            return json.loads(output.getvalue())

        issue, issue_more = self.current_issue_calls()
        with workspace_context(self.tenant.pk):
            first, _ = issue()
        original = review()
        self.assertEqual(original["tickets"][0]["reference"], first.loan_number)
        self.assertIsNone(original["tickets"][0]["assigned"])
        with workspace_context(self.tenant.pk):
            second, _ = issue_more()
            before = list(
                m.PawnLoan.objects.filter(loan_number__isnull=False)
                .order_by("pk")
                .values()
            )

        with self.assertRaisesMessage(CommandError, "review does not match"):
            apply(original["digest"], self.owner)
        approved = review()
        outsider = get_user_model().objects.create_user(username="review-outsider")
        with self.assertRaises(CommandError):
            apply(approved["digest"], outsider)
        with workspace_context(self.tenant.pk):
            self.assertFalse(
                m.PawnLoan.objects.filter(sequence_number__isnull=False).exists()
            )
        result = apply(approved["digest"], self.owner)
        self.assertEqual(result["mapped_count"], 2)
        with workspace_context(self.tenant.pk):
            numbers = {first.pk: 1, second.pk: 2}
            self.assertEqual(
                list(
                    m.PawnLoan.objects.filter(loan_number__isnull=False)
                    .order_by("pk")
                    .values()
                ),
                [dict(row, sequence_number=numbers[row["id"]]) for row in before],
            )
            sequence = m.LoanNumberSequence.objects.get(
                series=self.series, document_kind="PAWN_LOAN"
            )
            self.assertTrue(sequence.chronological)
            self.assertEqual(sequence.next_number, 3)
            audit = AuditLog.objects.get(
                company=self.tenant, data__review_digest=approved["digest"]
            )
            self.assertEqual(audit.user_id, self.owner.pk)
            self.assertEqual(audit.data["mapped_count"], 2)
            next_issue, _ = self.current_issue_calls()
            third, _ = next_issue()
            self.assertEqual(third.sequence_number, 3)
            sequence.refresh_from_db()
            self.assertEqual(sequence.next_number, 3)

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"],
    )
    def test_forward_cutoff_preserves_retained_tickets_and_issues_next_number(self):
        import json
        from io import StringIO

        from django.core.management import call_command
        from django.core.management.base import CommandError

        issue, _ = self.current_issue_calls()
        with workspace_context(self.tenant.pk):
            loan, _ = issue()
            sequence = m.LoanNumberSequence.objects.get(
                series=self.series, document_kind="PAWN_LOAN"
            )
        scope = (
            "--workspace-id",
            str(self.tenant.pk),
            "--series-id",
            str(self.series.pk),
            "--forward-cutoff",
            timezone.localdate().isoformat(),
        )
        output = StringIO()
        call_command(
            "reconcile_pawn_ticket_register",
            *scope,
            "--minimum",
            str(sequence.next_number),
            stdout=output,
        )
        review = json.loads(output.getvalue())
        self.assertTrue(review["ready"])
        self.assertEqual(review["highest_reserved"], sequence.next_number - 1)
        self.assertEqual(review["issued_tickets"], 1)
        apply_args = (
            *scope,
            "--minimum",
            str(sequence.next_number),
            "--apply",
            "--actor-id",
            str(self.owner.pk),
            "--expected-digest",
        )
        with self.assertRaisesMessage(CommandError, "review does not match"):
            call_command("reconcile_pawn_ticket_register", *apply_args, "0" * 64)
        with workspace_context(self.tenant.pk):
            sequence.refresh_from_db()
            self.assertFalse(sequence.chronological)
        call_command(
            "reconcile_pawn_ticket_register",
            *apply_args,
            review["digest"],
            stdout=StringIO(),
        )
        with workspace_context(self.tenant.pk):
            sequence.refresh_from_db()
            self.assertTrue(sequence.chronological)
            self.assertEqual(sequence.chronological_cutoff, timezone.localdate())
            original_reference, original_date = loan.loan_number, loan.loan_date
            loan.refresh_from_db()
            self.assertEqual(
                (loan.loan_number, loan.loan_date), (original_reference, original_date)
            )
            self.assertIsNone(loan.sequence_number)
            next_issue, _ = self.current_issue_calls()
            next_loan, _ = next_issue()
            self.assertEqual(next_loan.sequence_number, sequence.minimum_number)

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"],
    )
    def test_forward_cutoff_blocks_two_retained_loans_claiming_one_slot(self):
        from apps.tenant_apps.loans.domain.series_numbering import TicketNumberError
        from apps.tenant_apps.loans.services.chronological_issuance import (
            apply_forward_ticket_cutoff,
            review_forward_ticket_cutoff,
        )

        issue_first, _ = self.current_issue_calls()
        with workspace_context(self.tenant.pk):
            first, _ = issue_first()
            second = self.loans[1]
            # Seed an original irregular paper reference without renumbering an issued loan.
            irregular = "Paper ticket two"
            m.PawnLoan.objects.filter(pk=second.pk).update(
                state="ACTIVE", loan_number=irregular
            )
            sequence = m.LoanNumberSequence.objects.get(
                series=self.series, document_kind="PAWN_LOAN"
            )
            minimum = sequence.next_number + 1
            options = {"minimum": minimum, "cutoff": timezone.localdate()}
            collision = {irregular: minimum - 2}
            review = review_forward_ticket_cutoff(
                self.series, retained_numbers=collision, **options
            )
            self.assertFalse(review["ready"])
            self.assertEqual(review["unresolved_loan_ids"], [])
            self.assertEqual(
                review["conflicting_slots"],
                {str(minimum - 2): sorted((first.pk, second.pk))},
            )
            with self.assertRaisesMessage(TicketNumberError, "blocked cutoff review"):
                apply_forward_ticket_cutoff(
                    self.series,
                    retained_numbers=collision,
                    expected_digest=review["digest"],
                    actor=self.owner,
                    **options,
                )
            sequence.refresh_from_db()
            self.assertFalse(sequence.chronological)
            corrected = review_forward_ticket_cutoff(
                self.series,
                retained_numbers={irregular: minimum - 1},
                **options,
            )
            self.assertTrue(corrected["ready"])
            self.assertEqual(corrected["conflicting_slots"], {})

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"],
    )
    def test_forward_cutoff_review_binds_skipped_paper_numbers(self):
        from apps.tenant_apps.loans.domain.series_numbering import TicketNumberError
        from apps.tenant_apps.loans.services.chronological_issuance import (
            apply_forward_ticket_cutoff,
            review_forward_ticket_cutoff,
        )

        with workspace_context(self.tenant.pk):
            sequence = m.LoanNumberSequence.objects.get(
                series=self.series, document_kind="PAWN_LOAN"
            )
            sequence.next_number = 8
            sequence.skipped_earlier_numbers = [5]
            sequence.save(update_fields=("next_number", "skipped_earlier_numbers"))
            options = {"minimum": 8, "cutoff": timezone.localdate()}
            review = review_forward_ticket_cutoff(self.series, **options)
            self.assertTrue(review["ready"])
            self.assertEqual(review["highest_reserved"], 5)

            sequence.skipped_earlier_numbers = [6]
            sequence.save(update_fields=("skipped_earlier_numbers",))
            with self.assertRaisesMessage(TicketNumberError, "review does not match"):
                apply_forward_ticket_cutoff(
                    self.series,
                    expected_digest=review["digest"],
                    actor=self.owner,
                    **options,
                )
            current_review = review_forward_ticket_cutoff(self.series, **options)
            self.assertTrue(current_review["ready"])
            self.assertEqual(current_review["legacy_skipped_numbers"], [6])

            sequence.skipped_earlier_numbers = [8]
            sequence.save(update_fields=("skipped_earlier_numbers",))
            blocked = review_forward_ticket_cutoff(self.series, **options)
            self.assertFalse(blocked["ready"])
            self.assertEqual(blocked["highest_reserved"], 8)

    def test_exhausted_current_state_issue_leaves_no_partial_loan(self):
        from apps.tenant_apps.loans.services.number_allocation import (
            SequenceExhaustedError,
        )

        issue, retry = self.current_issue_calls()
        with workspace_context(self.tenant.pk):
            sequence = m.LoanNumberSequence.objects.get(
                series=self.series, document_kind="PAWN_LOAN"
            )
            m.LoanNumberSequence.objects.filter(pk=sequence.pk).update(
                next_number=sequence.maximum_number
            )
            loan, created = issue()
            self.assertTrue(created)
            self.assertEqual(
                loan.loan_number,
                f"{sequence.prefix}{sequence.maximum_number:0{sequence.width}d}",
            )
            count = m.PawnLoan.objects.count()
            with self.assertRaises(SequenceExhaustedError):
                retry()
            self.assertEqual(m.PawnLoan.objects.count(), count)
            self.assertEqual(m.PawnLoanCurrentBalance.objects.count(), 1)
            sequence.refresh_from_db()
            self.assertEqual(sequence.next_number, sequence.maximum_number + 1)

    def test_simultaneous_same_combined_confirmation_returns_one_number_and_payout(
        self,
    ):
        loan = self.loans[0]
        with workspace_context(self.tenant.pk):
            loan_workflow.set_loan_workflow(actor=self.owner, mode="SIMPLE")
            _, token = loan_workflow.make_review(loan, actor=self.owner)

        def confirm():
            result = loan_workflow.review_and_disburse(
                loan.pk, actor=self.owner, effective_date=loan.loan_date, token=token
            )
            return result.loan_event.pk

        outcomes = self.race([confirm, confirm])
        self.assertEqual(outcomes[0], outcomes[1])
        with workspace_context(self.tenant.pk):
            self.assertEqual(
                m.PawnLoanEvent.objects.filter(event_kind="DISBURSAL").count(), 1
            )
            self.assertEqual(m.PawnLoanApprovalSnapshot.objects.count(), 1)
            self.assertEqual(
                m.LoanNumberSequence.objects.get(
                    series=self.series, document_kind="PAWN_LOAN"
                ).next_number,
                2,
            )
            self.assertIsNone(m.PawnLoan.objects.get(pk=self.loans[1].pk).loan_number)
