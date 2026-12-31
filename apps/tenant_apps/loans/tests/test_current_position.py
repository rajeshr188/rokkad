"""Current-position compatibility boundary and monitoring parity."""

from dataclasses import replace
from datetime import timedelta
from decimal import Decimal
from io import StringIO
import json
from unittest.mock import patch
from uuid import uuid4

from django.db import DatabaseError, connection, transaction
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import override_settings

from apps.orgs.models import Company
from apps.tenancy.context import without_workspace_context, workspace_context
from apps.tenancy.testing import WorkspaceTestCase
from apps.tenant_apps.loans.selectors.current_position import (
    get_current_loan_position,
    get_current_state_position_overrides,
)
from apps.tenant_apps.loans.selectors.delinquency import get_pawn_loan_delinquency
from apps.tenant_apps.loans.selectors.exposure import get_pawn_loan_exposure
from apps.tenant_apps.loans.selectors.financial_inputs import (
    get_pawn_loan_financial_inputs,
)
from apps.tenant_apps.loans.selectors.loan_summary import get_loan_summary
from apps.tenant_apps.loans.selectors.release_inventory import loan_cohort_inventory
from apps.tenant_apps.loans.selectors.risk import get_pawn_loan_risk_assessment
from apps.tenant_apps.loans.services.current_balance_shadow import (
    CurrentBalanceShadowError,
    sync_current_balance_shadow,
)
from apps.tenant_apps.loans.services.current_state_activation import (
    CurrentStateActivationError,
    activate_current_state_balance,
    require_compatible_schedule,
)
from apps.tenant_apps.loans.services.pawn_repayment import record_pawn_loan_repayment
from apps.tenant_apps.loans.models import (
    LoanChangeLog,
    PawnLoanCurrentBalance,
    PawnLoanPayment,
)

from . import test_collateral_reappraisal as native


@override_settings(
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    }
)
class SpecialistTransitionTests(WorkspaceTestCase):
    get_test_schema_name = classmethod(lambda cls: "specialist-transition")
    setup_tenant = classmethod(native.CollateralReappraisalTests.setup_tenant.__func__)

    def test_instalments_keep_their_schedule_and_legacy_servicing(self):
        native.CollateralReappraisalTests.make_loan(
            self, method="LATEST_APPRAISAL", product_index=3, age_days=0
        )
        self.start_active_trial()
        options = dict(
            workspace_id=self.tenant.pk, actor_id=self.actor.pk, as_of_date=self.today
        )
        for command, extra in (
            ("transition_current_state_workspace", {}),
            ("transition_current_state_loan", {"loan_id": self.loan.pk}),
        ):
            with (
                self.subTest(command=command),
                self.assertRaisesMessage(CommandError, "original repayment schedule"),
            ):
                call_command(command, **options, **extra)
        self.assertFalse(PawnLoanCurrentBalance.objects.filter(loan=self.loan).exists())
        shadow = sync_current_balance_shadow(
            self.loan.pk, actor=self.actor, as_of_date=self.today
        )
        with self.assertRaisesMessage(
            CurrentStateActivationError, "original repayment schedule"
        ):
            activate_current_state_balance(
                self.loan.pk,
                actor=self.actor,
                as_of_date=self.today,
                expected_revision=shadow.revision,
                expected_fingerprint=shadow.source_fingerprint,
            )
        shadow.refresh_from_db()
        self.assertEqual(shadow.source, "LEGACY_SHADOW")
        position = get_current_loan_position(self.loan.pk, as_of_date=self.today)
        self.assertGreater(
            len(position.financial_inputs.obligation_state.obligations), 1
        )


@override_settings(
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    }
)
class CurrentPositionTests(WorkspaceTestCase):
    get_test_schema_name = classmethod(lambda cls: "current-position")
    setup_tenant = classmethod(native.CollateralReappraisalTests.setup_tenant.__func__)

    def setUp(self):
        native.CollateralReappraisalTests.make_loan(self, method="LATEST_APPRAISAL")

    def test_position_matches_supported_financial_and_monitoring_reads(self):
        inputs = get_pawn_loan_financial_inputs(self.loan.pk, as_of_date=self.today)
        exposure = get_pawn_loan_exposure(
            self.loan.pk, as_of_date=self.today, financial_inputs=inputs
        )
        delinquency = get_pawn_loan_delinquency(
            self.loan.pk, as_of_date=self.today, financial_inputs=inputs
        )
        with self.assertNumQueries(0):
            position = get_current_loan_position(
                self.loan.pk,
                as_of_date=self.today,
                financial_inputs=inputs,
                exposure=exposure,
                delinquency=delinquency,
            )

        self.assertEqual(position.principal_outstanding, exposure.principal_outstanding)
        self.assertEqual(
            position.recorded_interest_outstanding, exposure.recorded_interest
        )
        self.assertEqual(position.projected_interest, exposure.projected_interest)
        self.assertEqual(
            position.collection_interest_outstanding,
            exposure.recorded_interest + exposure.projected_interest,
        )
        self.assertEqual(position.recorded_total_due, exposure.recorded_total_due)
        self.assertEqual(
            position.collection_total_due,
            exposure.recorded_total_due + exposure.projected_interest,
        )
        self.assertEqual(position.collection_basis, "COLLECTION_WITH_UNPOSTED_INTEREST")
        self.assertEqual(
            position.total_economic_exposure, exposure.total_economic_exposure
        )
        self.assertEqual(position.days_past_due, delinquency.assessment.days_past_due)
        self.assertEqual(position.collateral_state, "HELD")
        self.assertEqual(
            get_pawn_loan_risk_assessment(
                self.loan.pk,
                as_of_date=self.today,
                current_position=position,
            ),
            get_pawn_loan_risk_assessment(
                self.loan.pk,
                as_of_date=self.today,
                financial_inputs=inputs,
            ),
        )

    def test_position_rejects_other_date_and_workspace_without_queries(self):
        position = get_current_loan_position(self.loan.pk, as_of_date=self.today)
        with (
            self.assertNumQueries(0),
            self.assertRaisesMessage(ValueError, "Prepared current position"),
        ):
            position.require(self.loan.pk, self.today + timedelta(days=1))

        with without_workspace_context():
            other = Company.objects.create(
                name="Other current position",
                schema_name="other-current-position",
                owner=self.actor,
                creator=self.actor,
            )
        with without_workspace_context(), workspace_context(other.pk):
            with (
                self.assertNumQueries(0),
                self.assertRaisesMessage(ValueError, "Workspace"),
            ):
                position.require(self.loan.pk, self.today)

    def test_shadow_balance_matches_recorded_position_and_is_idempotent(self):
        position = get_current_loan_position(self.loan.pk, as_of_date=self.today)
        shadow = sync_current_balance_shadow(
            self.loan.pk, as_of_date=self.today, actor=self.actor
        )
        self.assertEqual(shadow.source, "LEGACY_SHADOW")
        self.assertEqual(shadow.principal_outstanding, position.principal_outstanding)
        self.assertEqual(
            shadow.interest_outstanding, position.recorded_interest_outstanding
        )
        self.assertEqual(shadow.fees_outstanding, position.fees_outstanding)
        self.assertEqual(shadow.total_due, position.recorded_total_due)
        self.assertEqual(shadow.revision, 1)
        repeated = sync_current_balance_shadow(
            self.loan.pk, as_of_date=self.today, actor=self.actor
        )
        self.assertEqual(repeated.pk, shadow.pk)
        self.assertEqual(repeated.revision, 1)

    def test_activation_rejects_unrecorded_projected_interest(self):
        shadow = sync_current_balance_shadow(
            self.loan.pk, as_of_date=self.today, actor=self.actor
        )
        with self.assertRaisesMessage(
            CurrentStateActivationError, "collection interest"
        ):
            activate_current_state_balance(
                self.loan.pk,
                actor=self.actor,
                as_of_date=self.today,
                expected_revision=shadow.revision,
                expected_fingerprint=shadow.source_fingerprint,
            )
        shadow.refresh_from_db()
        self.assertEqual(shadow.source, "LEGACY_SHADOW")
        self.assertFalse(
            LoanChangeLog.objects.filter(
                loan=self.loan, event_kind="CURRENT_STATE_ACTIVATED"
            ).exists()
        )

    def test_custody_change_blocks_single_review_and_previously_reviewed_activation(
        self,
    ):
        shadow = sync_current_balance_shadow(
            self.loan.pk, actor=self.actor, as_of_date=self.today
        )
        self.loan.collateral_items.update(custody_state="WITH_CUSTOMER")
        with self.assertRaisesMessage(CommandError, "custody review"):
            call_command(
                "transition_current_state_loan",
                workspace_id=self.tenant.pk,
                actor_id=self.actor.pk,
                loan_id=self.loan.pk,
                as_of_date=self.today,
            )
        with self.assertRaisesMessage(CurrentStateActivationError, "custody review"):
            activate_current_state_balance(
                self.loan.pk,
                actor=self.actor,
                as_of_date=self.today,
                expected_revision=shadow.revision,
                expected_fingerprint=shadow.source_fingerprint,
            )
        shadow.refresh_from_db()
        self.assertEqual(shadow.source, "LEGACY_SHADOW")

    def test_transition_command_requires_exact_review_before_activation(self):
        reviewed = StringIO()
        call_command(
            "transition_current_state_loan",
            workspace_id=self.tenant.pk,
            actor_id=self.actor.pk,
            loan_id=self.loan.pk,
            as_of_date=self.today,
            stdout=reviewed,
        )
        result = json.loads(reviewed.getvalue())
        self.assertEqual(result["action"], "reviewed")
        self.assertEqual(result["loan_id"], self.loan.pk)
        self.assertEqual(result["complete"], True)

        with self.assertRaisesMessage(CommandError, "revision and fingerprint"):
            call_command(
                "transition_current_state_loan",
                workspace_id=self.tenant.pk,
                actor_id=self.actor.pk,
                loan_id=self.loan.pk,
                as_of_date=self.today,
                apply=True,
            )

        with override_settings(
            CURRENT_STATE_LENDING_ENABLED=True,
            CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["different-workspace"],
        ):
            with self.assertRaisesMessage(CommandError, "before activation"):
                call_command(
                    "transition_current_state_loan",
                    workspace_id=self.tenant.pk,
                    actor_id=self.actor.pk,
                    loan_id=self.loan.pk,
                    as_of_date=self.today,
                    apply=True,
                    expected_revision=result["revision"],
                    expected_fingerprint=result["fingerprint"],
                )
        self.assertTrue(
            PawnLoanCurrentBalance.objects.filter(
                loan=self.loan, source="LEGACY_SHADOW", revision=result["revision"]
            ).exists()
        )
        self._activate_reviewed_transition(result)

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["current-position"],
    )
    def _activate_reviewed_transition(self, result):
        activated = StringIO()
        call_command(
            "transition_current_state_loan",
            workspace_id=self.tenant.pk,
            actor_id=self.actor.pk,
            loan_id=self.loan.pk,
            as_of_date=self.today,
            apply=True,
            expected_revision=result["revision"],
            expected_fingerprint=result["fingerprint"],
            accepted_interest=result["collection_interest_outstanding"],
            stdout=activated,
        )
        activation = json.loads(activated.getvalue())
        self.assertEqual(activation["action"], "activated")
        self.assertEqual(activation["revision"], result["revision"] + 1)

    def test_transition_command_requires_workspace_administration(self):
        outsider = get_user_model().objects.create_user(
            username="current-state-transition-outsider"
        )
        with self.assertRaisesMessage(CommandError, "Workspace action denied"):
            call_command(
                "transition_current_state_loan",
                workspace_id=self.tenant.pk,
                actor_id=outsider.pk,
                loan_id=self.loan.pk,
                as_of_date=self.today,
            )
        self.assertFalse(PawnLoanCurrentBalance.objects.filter(loan=self.loan).exists())

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["current-position"],
    )
    def test_workspace_transition_reviews_rehearses_and_applies_same_totals(self):
        options = {
            "workspace_id": self.tenant.pk,
            "actor_id": self.actor.pk,
            "as_of_date": self.today,
        }
        output = StringIO()
        call_command("transition_current_state_workspace", **options, stdout=output)
        review = json.loads(output.getvalue())
        self.assertEqual(review["legacy_active_count"], 1)
        self.assertFalse(PawnLoanCurrentBalance.objects.filter(loan=self.loan).exists())
        options.update(
            expected_count=1,
            expected_collection_interest=Decimal(review["collection_interest"]),
        )

        with self.assertRaisesMessage(CommandError, "--expected-review"):
            call_command("transition_current_state_workspace", **options, apply=True)
        options["expected_review"] = review["review_digest"]

        from apps.tenant_apps.loans.management.commands.transition_current_state_workspace import (
            Command,
        )

        # An item moved after review, but loan count and interest are identical.
        with patch.object(
            Command, "custody", return_value=((self.item.pk, "IN_VAULT", -1),)
        ):
            with self.assertRaisesMessage(CommandError, "stale"):
                call_command(
                    "transition_current_state_workspace", **options, rehearse=True
                )

        # Drift found after activation must roll the entire transaction back.
        original_digest = Command.evidence_digest(self.tenant.pk, [self.loan.pk])
        with patch.object(
            Command, "evidence_digest", side_effect=[original_digest, "changed"]
        ):
            with self.assertRaisesMessage(CommandError, "Source evidence changed"):
                call_command(
                    "transition_current_state_workspace", **options, apply=True
                )
        self.assertFalse(PawnLoanCurrentBalance.objects.filter(loan=self.loan).exists())

        with self.assertRaisesMessage(
            CommandError, "collection interest does not match"
        ):
            call_command(
                "transition_current_state_workspace",
                **(options | {"expected_collection_interest": Decimal("0.01")}),
                rehearse=True,
                stdout=StringIO(),
            )

        output = StringIO()
        with patch(
            "apps.tenant_apps.loans.services.current_balance_shadow.get_pawn_loan_balance"
        ) as redundant_shadow_read:
            call_command(
                "transition_current_state_workspace",
                **options,
                rehearse=True,
                stdout=output,
            )
        redundant_shadow_read.assert_not_called()
        self.assertEqual(
            json.loads(output.getvalue()), review | {"action": "rehearsed"}
        )
        self.assertFalse(PawnLoanCurrentBalance.objects.filter(loan=self.loan).exists())
        self.assertFalse(
            LoanChangeLog.objects.filter(
                loan=self.loan, event_kind="CURRENT_STATE_ACTIVATED"
            ).exists()
        )

        output = StringIO()
        call_command(
            "transition_current_state_workspace", **options, apply=True, stdout=output
        )
        self.assertEqual(json.loads(output.getvalue()), review | {"action": "applied"})
        balance = PawnLoanCurrentBalance.objects.get(
            loan=self.loan, source="CURRENT_STATE"
        )
        self.assertEqual(
            balance.interest_outstanding, options["expected_collection_interest"]
        )
        self.item.refresh_from_db()
        self.assertEqual(self.item.custody_state, "IN_VAULT")

    def test_shadow_sync_never_overwrites_current_state_authority(self):
        shadow = sync_current_balance_shadow(
            self.loan.pk, as_of_date=self.today, actor=self.actor
        )
        PawnLoanCurrentBalance.objects.filter(pk=shadow.pk).update(
            source="CURRENT_STATE"
        )
        with self.assertRaisesMessage(
            CurrentBalanceShadowError, "cannot be overwritten"
        ):
            sync_current_balance_shadow(
                self.loan.pk, as_of_date=self.today, actor=self.actor
            )

    def test_current_state_batch_override_is_bounded_and_uses_accepted_rows(self):
        shadow = sync_current_balance_shadow(
            self.loan.pk, as_of_date=self.today, actor=self.actor
        )
        PawnLoanCurrentBalance.objects.filter(pk=shadow.pk).update(
            source="CURRENT_STATE",
            principal_outstanding="321.00",
            interest_outstanding="12.00",
            fees_outstanding="3.00",
        )
        with self.assertNumQueries(2):
            batch = get_current_state_position_overrides(
                [self.loan.pk, self.loan.pk], as_of_date=self.today
            )
        position = batch.positions[self.loan.pk]
        self.assertEqual(position.recorded_total_due, Decimal("336.00"))
        self.assertEqual(position.collection_total_due, Decimal("336.00"))
        self.assertEqual(position.projected_interest, Decimal("0"))
        self.assertEqual(batch.errors, {})

        self.loan.refresh_from_db()
        self.assertEqual(
            get_loan_summary(self.loan, as_of_date=self.today).balance.total_due,
            position.recorded_total_due,
        )
        earlier = self.today - timedelta(days=1)
        batch = get_current_state_position_overrides([self.loan.pk], as_of_date=earlier)
        summary = get_loan_summary(self.loan, as_of_date=earlier)
        self.assertEqual(batch.positions, {})
        self.assertIn("before their position date", batch.errors[self.loan.pk])
        self.assertIsNone(summary.balance)
        self.assertEqual(summary.balance_basis, "Unavailable before balance date")

    def test_shadow_balance_is_forced_workspace_scoped_under_runtime_role(self):
        shadow = sync_current_balance_shadow(
            self.loan.pk, as_of_date=self.today, actor=self.actor
        )
        payment = PawnLoanPayment.objects.create(
            workspace=self.tenant,
            loan=self.loan,
            payment_date=self.today,
            principal_paid=1,
            recorded_by=self.actor,
        )
        role = connection.ops.quote_name("current_balance_" + uuid4().hex)
        tables = ", ".join(
            connection.ops.quote_name(model._meta.db_table)
            for model in (PawnLoanCurrentBalance, PawnLoanPayment)
        )
        with connection.cursor() as cursor:
            cursor.execute(f"CREATE ROLE {role} NOLOGIN NOSUPERUSER NOBYPASSRLS")
            cursor.execute(f"GRANT USAGE ON SCHEMA public TO {role}")
            cursor.execute(
                f"GRANT SELECT, INSERT, UPDATE, DELETE ON {tables} TO {role}"
            )
        try:
            with transaction.atomic():
                with connection.cursor() as cursor:
                    cursor.execute(f"SET LOCAL ROLE {role}")
                self.assertEqual(
                    list(PawnLoanCurrentBalance.objects.values_list("pk", flat=True)),
                    [shadow.pk],
                )
                self.assertEqual(
                    list(PawnLoanPayment.objects.values_list("pk", flat=True)),
                    [payment.pk],
                )
                with connection.cursor() as cursor:
                    cursor.execute("RESET ROLE")
            with without_workspace_context():
                other = Company.objects.create(
                    name="Other shadow Workspace",
                    schema_name="other-shadow-workspace",
                    owner=self.actor,
                    creator=self.actor,
                )
            with (
                without_workspace_context(),
                workspace_context(other.pk),
                transaction.atomic(),
            ):
                with connection.cursor() as cursor:
                    cursor.execute(f"SET LOCAL ROLE {role}")
                self.assertFalse(
                    PawnLoanCurrentBalance.objects.filter(pk=shadow.pk).exists()
                )
                self.assertFalse(PawnLoanPayment.objects.filter(pk=payment.pk).exists())
                self.assertEqual(
                    PawnLoanCurrentBalance.objects.filter(pk=shadow.pk).update(
                        revision=2
                    ),
                    0,
                )
                self.assertEqual(
                    PawnLoanPayment.objects.filter(pk=payment.pk).update(note="hidden"),
                    0,
                )
                with connection.cursor() as cursor:
                    cursor.execute("RESET ROLE")
            with workspace_context(self.tenant.pk):
                with self.assertRaises(DatabaseError), transaction.atomic():
                    with connection.cursor() as cursor:
                        cursor.execute(f"SET LOCAL ROLE {role}")
                    PawnLoanCurrentBalance.objects.filter(pk=shadow.pk).update(
                        workspace_id=other.pk
                    )
                with connection.cursor() as cursor:
                    cursor.execute("RESET ROLE")
        finally:
            with connection.cursor() as cursor:
                cursor.execute("RESET ROLE")
                cursor.execute(f"DROP OWNED BY {role}")
                cursor.execute(f"DROP ROLE {role}")


@override_settings(
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    }
)
class CurrentStateActivationTests(WorkspaceTestCase):
    def test_interest_confirmation_preserves_principal_and_rejects_stale_revision(self):
        from apps.tenant_apps.loans.services.current_state_corrections import (
            CurrentStateCorrectionError,
            confirm_current_state_interest,
        )

        shadow = sync_current_balance_shadow(
            self.loan.pk, as_of_date=self.today, actor=self.actor
        )
        position = get_current_loan_position(self.loan.pk, as_of_date=self.today)
        balance = activate_current_state_balance(
            self.loan.pk,
            actor=self.actor,
            as_of_date=self.today,
            expected_revision=shadow.revision,
            expected_fingerprint=shadow.source_fingerprint,
            accepted_interest_outstanding=position.collection_interest_outstanding,
        )
        args = dict(
            actor=self.actor,
            reason="Reviewed payoff",
            expected_revision=balance.revision,
            interest_outstanding=Decimal("12.34"),
            position_date=self.today,
        )
        updated = confirm_current_state_interest(self.loan.pk, **args)
        self.assertEqual(updated.interest_outstanding, Decimal("12.34"))
        self.assertEqual(updated.principal_outstanding, balance.principal_outstanding)
        self.assertEqual(updated.fees_outstanding, balance.fees_outstanding)
        self.assertFalse(self.loan.current_state_payments.exists())
        audit = self.loan.change_log.get(event_kind="CURRENT_STATE_CORRECTED")
        self.assertEqual(audit.reason, "Reviewed payoff")
        self.assertEqual(audit.actor, self.actor)
        with self.assertRaisesMessage(CurrentStateCorrectionError, "row changed"):
            confirm_current_state_interest(self.loan.pk, **args)

    get_test_schema_name = classmethod(lambda cls: "current-state-activation")
    setup_tenant = classmethod(native.CollateralReappraisalTests.setup_tenant.__func__)

    def setUp(self):
        native.CollateralReappraisalTests.make_loan(
            self, method="LATEST_APPRAISAL", age_days=0
        )

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True, CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"]
    )
    def test_mixed_conversion_preserves_payments_ticket_photo_and_grace_on_restore(
        self,
    ):
        from django.core.files.storage import default_storage
        from django.urls import reverse
        from apps.tenant_apps.loans.services.current_state_origination import (
            originate_current_state_loan,
        )
        from apps.tenant_apps.loans.services.current_state_payments import (
            record_current_state_payment,
        )
        from .test_current_state_origination import CurrentStateOriginationTests
        from .test_pawn_recovery import PawnRecoveryTests

        self.start_active_trial()
        current = originate_current_state_loan(
            CurrentStateOriginationTests.command(self), actor=self.actor
        )
        payment = record_current_state_payment(
            current.pk,
            actor=self.actor,
            payment_date=self.today,
            principal_paid=100,
            expected_revision=1,
        )
        client = self.make_workspace_client()
        client.force_login(self.actor)
        issued = {}
        for loan in (self.loan, current):
            ticket = reverse(
                "workspace_loans:pawn_loan_ticket_pdf", args=[self.tenant.slug, loan.pk]
            )
            response = client.get(ticket)
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.content.startswith(b"%PDF"))
            issue_id = response["X-Rokkad-Document-Issue"]
            issued[f"{ticket}?issued={issue_id}"] = response.content
        record_pawn_loan_repayment(
            self.loan.pk,
            actor=self.actor,
            amount="100.00",
            request_key="before-conversion",
        )
        position = get_current_loan_position(self.loan.pk, as_of_date=self.today)
        original = PawnRecoveryTests.export(self)
        self.assertGreaterEqual(len(original["files"]), 3)

        def transition(**options):
            output = StringIO()
            call_command(
                "transition_current_state_workspace",
                workspace_id=self.tenant.pk,
                actor_id=self.actor.pk,
                as_of_date=self.today,
                stdout=output,
                **options,
            )
            return json.loads(output.getvalue())

        review = transition()
        self.assertEqual(review["legacy_active_count"], 1)
        expected = dict(
            expected_count=1,
            expected_review=review["review_digest"],
            expected_collection_interest=Decimal(review["collection_interest"]),
        )
        self.assertEqual(transition(rehearse=True, **expected)["action"], "rehearsed")
        rehearsed = PawnRecoveryTests.export(self)
        for key in ("tables", "reconciliation", "files"):
            self.assertEqual(rehearsed[key], original[key])
        self.assertEqual(transition(apply=True, **expected)["action"], "applied")
        self.assertEqual(transition()["legacy_active_count"], 0)
        converted = PawnRecoveryTests.export(self)
        self.assertEqual(converted["files"], original["files"])
        for name, rows in original["tables"].items():
            after = converted["tables"][name]
            if name in {"loans.LoanChangeLog", "loans.PawnLoanCurrentBalance"}:
                self.assertEqual(after[:-1], rows, name)
                self.assertEqual(after[-1]["loan_id"], str(self.loan.pk))
                if name == "loans.LoanChangeLog":
                    self.assertEqual(after[-1]["event_kind"], "CURRENT_STATE_ACTIVATED")
                else:
                    self.assertEqual(after[-1]["source"], "CURRENT_STATE")
            elif name == "loans.PawnLoan":
                for old, new in zip(rows, after, strict=True):
                    if old["id"] == str(self.loan.pk):
                        self.assertTrue(new["agreed_interest_terms"])
                        self.assertEqual(Decimal(new["advance_interest_deducted"]), 0)
                        self.assertEqual(Decimal(new["fees_deducted_at_payout"]), 0)
                        retained = (
                            "agreed_interest_terms",
                            "advance_interest_deducted",
                            "fees_deducted_at_payout",
                        )
                        old = old | {key: new[key] for key in retained}
                    self.assertEqual(old, new)
            else:
                self.assertEqual(rows, after, name)

        PawnRecoveryTests.empty(self)
        for path in converted["files"]:
            default_storage.delete(path)
        self.assertFalse(PawnRecoveryTests.restore(self)["committed"])
        self.assertFalse(any(default_storage.exists(p) for p in converted["files"]))
        self.assertTrue(PawnRecoveryTests.restore(self, commit=True)["committed"])
        restored = PawnRecoveryTests.export(self)
        for key in ("tables", "reconciliation", "files"):
            self.assertEqual(restored[key], converted[key])
        for url, pdf in issued.items():
            self.assertEqual(client.get(url).content, pdf)
        payment.refresh_from_db()
        self.assertEqual(payment.principal_paid, 100)
        self.assertEqual(
            PawnLoanCurrentBalance.objects.get(loan=current).principal_outstanding, 400
        )
        accepted = get_current_loan_position(self.loan.pk, as_of_date=self.today)
        self.assertEqual(accepted.recorded_total_due, position.collection_total_due)
        self.assertEqual(accepted.maturity_date, position.maturity_date)
        grace = position.delinquency.assessment.operational_grace_days
        self.assertGreater(grace, 0)
        for days in (1, grace, grace + 1):
            assessment = get_pawn_loan_delinquency(
                self.loan.pk, as_of_date=position.maturity_date + timedelta(days=days)
            ).assessment
            self.assertEqual(assessment.days_past_due, days)
            self.assertEqual(assessment.operational_grace_days, grace)
            self.assertEqual(assessment.escalation_eligible, days > grace)

    def test_conversion_checks_due_dates_and_grace_even_for_a_bullet_loan(self):
        position = get_current_loan_position(self.loan.pk, as_of_date=self.today)
        inputs = position.financial_inputs
        state = inputs.obligation_state
        early = position.maturity_date - timedelta(days=1)
        interim = replace(state.obligations[0], due_date=early)
        changed_grace = replace(
            inputs, operational_grace_days=inputs.operational_grace_days + 1
        )
        changed_dues = replace(
            inputs, obligation_state=replace(state, obligations=(interim,))
        )
        for case, changed in {
            "maturity": replace(position, maturity_date=early),
            "days": replace(position, days_past_due=1),
            "grace": replace(position, financial_inputs=changed_grace),
            "interim": replace(position, financial_inputs=changed_dues),
        }.items():
            with (
                self.subTest(case=case),
                self.assertRaises(CurrentStateActivationError),
            ):
                require_compatible_schedule(changed)

    def test_census_separates_workspaces_and_counts_checkpoints_not_books(self):
        from apps.tenant_apps.loans.models import FundingLoan
        from apps.tenant_apps.loans.services import khata_accounts
        from apps.tenant_apps.loans.services.paper_backlog import (
            record_backlog_checkpoint,
        )
        from .test_khata_foundation import draft_args, fixture

        with without_workspace_context():
            workspace, actor, borrower = fixture("census")
            series = khata_accounts.create_series(
                workspace=workspace, actor=actor, code="KH", name="Census"
            )
            khata_accounts.create_draft(
                **draft_args(workspace, actor, borrower, series)
            )
        with without_workspace_context(), workspace_context(workspace.pk):
            FundingLoan.objects.create(
                workspace=workspace,
                lender=borrower,
                funding_number="FL-1",
                created_by=actor,
                updated_by=actor,
            )
            for state in ("IN_PROGRESS", "ENTERED"):
                record_backlog_checkpoint(
                    workspace=workspace,
                    actor=actor,
                    book_reference="Book A",
                    through_date=self.today,
                    last_page_reference="Page 1",
                    state=state,
                    request_key=state,
                    note="",
                )
            report = loan_cohort_inventory()
            self.assertEqual(report["balance_cohorts"], [])
            self.assertEqual(report["khata_accounts"], {"DRAFT": 1})
            self.assertEqual(report["funding_loans"], {"DRAFT": 1})
            self.assertEqual(
                report["paper_checkpoints"], {"IN_PROGRESS": 1, "ENTERED": 1}
            )
        report = loan_cohort_inventory()
        for key in ("khata_accounts", "funding_loans", "paper_checkpoints"):
            self.assertEqual(report[key], {})

    def test_census_distinguishes_missing_shadow_and_accepted_balances(self):
        def check(source):
            report = loan_cohort_inventory()
            self.assertEqual(report["loans"]["total"], 1)
            self.assertEqual(
                report["balance_cohorts"],
                [{"state": "ACTIVE", "current_balance__source": source, "count": 1}],
            )

        check(None)
        shadow = sync_current_balance_shadow(
            self.loan.pk, as_of_date=self.today, actor=self.actor
        )
        check("LEGACY_SHADOW")
        position = get_current_loan_position(self.loan.pk, as_of_date=self.today)
        activate_current_state_balance(
            self.loan.pk,
            actor=self.actor,
            as_of_date=self.today,
            expected_revision=shadow.revision,
            expected_fingerprint=shadow.source_fingerprint,
            accepted_interest_outstanding=position.collection_interest_outstanding,
        )
        check("CURRENT_STATE")

    def test_fresh_complete_shadow_can_accept_collection_interest_and_activate_once(
        self,
    ):
        shadow = sync_current_balance_shadow(
            self.loan.pk, as_of_date=self.today, actor=self.actor
        )
        position = get_current_loan_position(self.loan.pk, as_of_date=self.today)
        activated = activate_current_state_balance(
            self.loan.pk,
            actor=self.actor,
            as_of_date=self.today,
            expected_revision=shadow.revision,
            expected_fingerprint=shadow.source_fingerprint,
            accepted_interest_outstanding=position.collection_interest_outstanding,
        )
        self.assertEqual(activated.source, "CURRENT_STATE")
        self.loan.refresh_from_db()
        payout = self.loan.disbursal_snapshot
        self.assertEqual(
            self.loan.agreed_interest_terms["interest_method"],
            self.loan.policy_snapshot.interest_method,
        )
        self.assertEqual(self.loan.advance_interest_deducted, payout.advance_interest)
        self.assertEqual(self.loan.fees_deducted_at_payout, payout.deducted_fees)
        self.assertEqual(
            self.loan.change_log.get(event_kind="CURRENT_STATE_ACTIVATED").metadata[
                "retained_payout_snapshot_id"
            ],
            payout.pk,
        )
        from apps.tenant_apps.loans.services.pawn_release import (
            release_pawn_loan_in_full,
        )
        from apps.tenant_apps.loans.services.servicing_eligibility import (
            servicing_eligibility,
        )

        for operation in ("REPAYMENT", "FULL_RELEASE", "RENEWAL", "AUCTION"):
            with self.subTest(operation=operation):
                readiness = servicing_eligibility(
                    self.loan,
                    operation=operation,
                    purpose="CURRENT",
                    effective_date=self.today,
                )
                self.assertEqual(readiness.blockers[0].code, "CURRENT_STATE_BALANCE")
        with self.assertRaisesMessage(ValueError, "accepted current-state balance"):
            release_pawn_loan_in_full(
                self.loan.pk,
                settlement_amount=activated.total_due,
                request_key="legacy-release-after-activation",
                actor=self.actor,
            )
        self.loan.refresh_from_db()
        self.assertEqual(self.loan.state, "ACTIVE")
        from apps.tenant_apps.loans.services.current_state_payoff import (
            suggest_current_state_interest,
        )

        self.assertEqual(
            suggest_current_state_interest(
                self.loan, activated, payoff_date=activated.position_date
            ),
            0,
        )
        self.assertEqual(activated.revision, shadow.revision + 1)
        audit = LoanChangeLog.objects.get(
            loan=self.loan, event_kind="CURRENT_STATE_ACTIVATED"
        )
        self.assertEqual(audit.metadata["profile"], "current-state-activation/1")
        self.assertEqual(audit.metadata["fingerprint"], shadow.source_fingerprint)
        self.assertEqual(
            audit.metadata["accepted_interest"],
            format(
                position.collection_interest_outstanding.quantize(Decimal("0.01")),
                "f",
            ),
        )
        with patch(
            "apps.tenant_apps.loans.selectors.current_position.get_pawn_loan_financial_inputs"
        ) as legacy_read:
            position = get_current_loan_position(self.loan.pk, as_of_date=self.today)
        legacy_read.assert_not_called()
        self.assertEqual(position.collection_basis, "CURRENT_ACCEPTED_BALANCE")
        self.assertEqual(position.recorded_total_due, activated.total_due)
        self.assertEqual(position.projected_interest, 0)
        self.assertIsNone(position.financial_inputs)
        self.assertEqual(
            get_pawn_loan_risk_assessment(
                self.loan.pk,
                as_of_date=self.today,
                current_position=position,
            ).as_of_date,
            self.today,
        )
        with self.assertRaisesMessage(CurrentStateActivationError, "already"):
            activate_current_state_balance(
                self.loan.pk,
                actor=self.actor,
                as_of_date=self.today,
                expected_revision=activated.revision,
                expected_fingerprint=activated.source_fingerprint,
            )

    def test_activation_rejects_stale_review_identity(self):
        shadow = sync_current_balance_shadow(
            self.loan.pk, as_of_date=self.today, actor=self.actor
        )
        with self.assertRaisesMessage(CurrentStateActivationError, "changed"):
            activate_current_state_balance(
                self.loan.pk,
                actor=self.actor,
                as_of_date=self.today,
                expected_revision=shadow.revision + 1,
                expected_fingerprint=shadow.source_fingerprint,
            )
        shadow.refresh_from_db()
        self.assertEqual(shadow.source, "LEGACY_SHADOW")

    def test_activation_rejects_legacy_payment_recorded_after_shadow_review(self):
        shadow = sync_current_balance_shadow(
            self.loan.pk, as_of_date=self.today, actor=self.actor
        )
        record_pawn_loan_repayment(
            self.loan.pk, actor=self.actor, amount="100.00", request_key="after-review"
        )
        with self.assertRaisesMessage(
            CurrentStateActivationError, "Legacy recorded debt changed"
        ):
            activate_current_state_balance(
                self.loan.pk,
                actor=self.actor,
                as_of_date=self.today,
                expected_revision=shadow.revision,
                expected_fingerprint=shadow.source_fingerprint,
            )
        shadow.refresh_from_db()
        self.assertEqual(shadow.source, "LEGACY_SHADOW")
