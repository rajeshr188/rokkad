"""One-loan authority, frozen economics, servicing and portable exception evidence."""

from dataclasses import replace
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db import connection, DatabaseError, transaction
from django.urls import reverse

from apps.orgs.models import Membership, Role
from apps.tenant_apps.loans import models as m
from apps.tenant_apps.loans.services.ltv_exceptions import (
    effective_ltv,
    validate_evidence,
)
from apps.tenant_apps.loans.services.pawn_drafts import update_pawn_draft
from apps.tenant_apps.loans.services.pawn_lifecycle import approve_pawn_loan
from apps.tenant_apps.loans.web.pawn_draft_actions import _update_command
from . import test_origination_review as fixtures


class LoanLtvExceptionTests(fixtures.OriginationReviewTests):
    def test_owner_exception_report_reads_genuine_frozen_approval(self):
        from django.utils import timezone
        from apps.tenant_apps.loans.selectors.owner_reports import get_owner_report

        loan, path, _, review = self.exceptional()
        self.assertEqual(self.confirm(path, review).status_code, 302)
        approval = loan.approval_snapshots.get()
        # The parent fixture backdates the business date to July. Exceptions
        # deliberately use the actual recording date, not that business date.
        recorded_day = timezone.localtime(approval.approved_at).date()
        from unittest.mock import patch

        with patch("django.utils.timezone.localdate", return_value=recorded_day):
            report = get_owner_report(
                section="owner_exceptions", as_of_date=recorded_day
            )
        rows = [
            row
            for row in report["rows"]
            if row["loan_id"] == loan.pk and row["cells"][3] == "Approved LTV exception"
        ]
        self.assertEqual(len(rows), 1)
        self.assertIn(f"Approval #{approval.pk}", rows[0]["cells"][-1])
        self.assertIn("0.9", rows[0]["cells"][-1])
        self.assertEqual(
            rows[0]["cells"][5], "Owner accepts the documented extra exposure"
        )

    @classmethod
    def get_test_schema_name(cls):
        return "loan-ltv-exception"

    def exceptional(self, **changes):
        return self.start_review(
            **{
                "collateral-0-latest_appraised_value": "10000",
                "collateral-0-allocated_principal": "9000",
                "ltv_override_ratio": "0.90",
                "ltv_override_reason": "Owner accepts the documented extra exposure",
                **changes,
            }
        )

    def admin(self):
        user = get_user_model().objects.create_user(username="ltv-ordinary-approver")
        role, _ = Role.objects.get_or_create(name="Admin")
        Membership.objects.create(user=user, company=self.tenant, role=role)
        return user

    def test_exception_is_one_loan_and_freezes_effective_limit_without_policy_changes(
        self,
    ):
        policies = list(m.PawnLoanEconomicPolicy.objects.values())
        loan, path, _, review = self.exceptional()
        self.assertContains(review, "LTV exception: 90%")
        self.assertIsNone(loan.loan_number)
        self.assertEqual(self.confirm(path, review).status_code, 302)
        loan.refresh_from_db()
        self.assertEqual(loan.state, "ACTIVE")
        self.assertEqual(loan.policy_snapshot.maximum_ltv_ratio, Decimal(".9"))
        self.assertEqual(loan.principal_amount, Decimal("9000"))
        approval = loan.approval_snapshots.get()
        frozen = approval.payload["collateral_economics"]
        validate_evidence(frozen)
        self.assertEqual(
            Decimal(frozen["ltv_exception"]["normal_ltv_ratio"]), Decimal(".8")
        )
        self.assertEqual(approval.approved_by_id, self.owner.pk)
        self.assertEqual(frozen, loan.disbursal_snapshot.evidence)
        self.assertEqual(list(m.PawnLoanEconomicPolicy.objects.values()), policies)
        self.assertEqual(loan.disbursal_snapshot.net_disbursed, Decimal("8820"))
        self.assertContains(
            self.client.get(reverse("loans:pawn_loan_detail", args=[loan.pk])),
            "Saved loan LTV exception: 90%",
        )

    def test_ordinary_approver_cannot_set_clear_or_approve_exception(self):
        loan, _, _, _ = self.exceptional()
        actor = self.admin()
        with self.assertRaises(PermissionDenied):
            approve_pawn_loan(loan.pk, actor=actor)
        from apps.tenant_apps.loans.forms import (
            PawnDraftForm,
            PawnCollateralDraftFormSet,
        )

        data = self._payload(self.license, self.series)
        data.pop("collateral-0-photograph")
        data.update(
            **{
                "collateral-0-collateral_item_id": str(loan.collateral_items.get().pk),
                "ltv_override_ratio": ".95",
                "ltv_override_reason": "forged",
            }
        )
        form = PawnDraftForm(
            data, workspace=self.tenant, instance=loan, can_override_ltv=True
        )
        rows = PawnCollateralDraftFormSet(data, prefix="collateral")
        self.assertTrue(form.is_valid())
        self.assertTrue(rows.is_valid())
        command = _update_command(form, rows)
        for changed in (
            command,
            replace(command, ltv_override_ratio=None, ltv_override_reason=""),
        ):
            with self.assertRaises(PermissionDenied):
                update_pawn_draft(loan.pk, changed, actor=actor)
        self.client.force_login(actor)
        detail = self.client.get(reverse("loans:pawn_loan_detail", args=[loan.pk]))
        self.assertFalse(detail.context["can_approve"])
        self.assertTrue(detail.context["ltv_exception_authority_missing"])
        data.update(
            action="save",
            **{
                "collateral-0-latest_appraised_value": "10000",
                "collateral-0-allocated_principal": "9000",
            },
        )
        update_url = reverse("loans:pawn_loan_update", args=[loan.pk])
        data["draft_revision"] = self.client.get(update_url).context["draft_revision"]
        result = self.client.post(update_url, data)
        self.assertEqual(result.status_code, 302)
        loan.refresh_from_db()
        self.assertEqual(loan.ltv_override_ratio, Decimal(".90"))
        self.assertNotEqual(loan.ltv_override_reason, "forged")
        self.assertFalse(loan.approval_snapshots.exists())
        self.assertFalse(loan.loan_events.exists())

    def test_changed_exception_invalidates_review_before_number_or_payout(self):
        loan, path, data, review = self.exceptional()
        data.pop("collateral-0-photograph")
        data.update(
            action="save",
            ltv_override_ratio=".95",
            ltv_override_reason="Revised exposure decision",
            **{"collateral-0-collateral_item_id": str(loan.collateral_items.get().pk)},
        )
        update_url = reverse("loans:pawn_loan_update", args=[loan.pk])
        data["draft_revision"] = self.client.get(update_url).context["draft_revision"]
        self.assertEqual(self.client.post(update_url, data).status_code, 302)
        response = self.confirm(path, review)
        self.assertEqual(response.status_code, 200)
        loan.refresh_from_db()
        self.assertIsNone(loan.loan_number)
        self.assertFalse(loan.approval_snapshots.exists())
        self.assertFalse(loan.loan_events.exists())

    def test_invalid_exception_or_missing_price_cannot_bypass_valuation(self):
        for ratio, reason in (
            (".8", "reason"),
            ("1.1", "reason"),
            (".9", ""),
            (None, "reason"),
            ("NaN", "reason"),
        ):
            with self.subTest(ratio=ratio), self.assertRaises(ValueError):
                effective_ltv(".8", ratio, reason)
        m.PawnLoanEconomicPolicy.objects.update(
            valuation_method="LOWER_OF_CALCULATED_AND_APPRAISAL"
        )
        data = self._payload(self.license, self.series)
        data.pop("collateral-0-photograph")
        data.update(
            action="preview",
            ltv_override_ratio=".95",
            ltv_override_reason="Price remains required",
        )
        page = self.client.post(reverse("loans:pawn_loan_create"), data)
        self.assertIsNone(page.context["economics_preview"])
        self.assertFalse(m.PawnLoan.objects.exists())

    def test_historical_recording_needs_genuine_prior_exception_not_new_proposal(self):
        from django.utils import timezone
        from apps.tenant_apps.loans.services.completed_payouts import (
            require_unpaid_draft,
        )
        from apps.tenant_apps.loans.services.pawn_economics import (
            resolve_pawn_draft_economics,
        )

        loan, _, _, _ = self.exceptional()
        with self.assertRaisesMessage(ValueError, "historical"):
            require_unpaid_draft(loan)
        kwargs = dict(
            workspace_id=loan.workspace_id,
            license_id=loan.license_id,
            series_id=loan.series_id,
            as_of_date=loan.loan_date,
            collateral=tuple(loan.collateral_items.all()),
            ltv_override_ratio=loan.ltv_override_ratio,
            ltv_override_reason=loan.ltv_override_reason,
        )
        context = dict(
            workspace_id=loan.workspace_id,
            loan_date=loan.loan_date,
            cutoff=timezone.now(),
            approval=None,
        )
        with self.assertRaisesMessage(ValueError, "genuine prior"):
            resolve_pawn_draft_economics(**kwargs, historical_context=context)
        approval = approve_pawn_loan(loan.pk, actor=self.owner)
        context["approval"] = approval
        resolved = resolve_pawn_draft_economics(**kwargs, historical_context=context)
        self.assertEqual(resolved.effective_ltv_ratio, Decimal(".9"))
        self.assertEqual(resolved.economics.gross_principal, Decimal("9000"))

    def test_frozen_limit_drives_partial_release_and_not_monitoring_thresholds(self):
        loan, path, _, review = self.exceptional()
        self.confirm(path, review)
        loan.refresh_from_db()
        from apps.tenant_apps.loans.selectors.monitoring_inputs import (
            resolve_monitoring_valuation_inputs,
        )
        from apps.tenant_apps.loans.selectors.release_readiness import (
            get_pawn_loan_release_readiness,
        )

        # Independent monitoring default is not revised by a loan exception.
        before = list(m.LoanMonitoringPolicy.objects.values())
        inputs = resolve_monitoring_valuation_inputs(loan, as_of_date=loan.loan_date)
        self.assertEqual(inputs.reference_ltv_ratio, Decimal(".9"))
        self.assertEqual(list(m.LoanMonitoringPolicy.objects.values()), before)
        readiness = get_pawn_loan_release_readiness(
            loan.pk, selected_item_ids=(), as_of_date=loan.loan_date
        )
        self.assertEqual(readiness.maximum_ltv_ratio, Decimal(".9"))

    def test_database_rejects_editing_an_active_exception(self):
        loan, path, _, review = self.exceptional()
        self.confirm(path, review)
        from uuid import uuid4

        role = connection.ops.quote_name("ltv_guard_" + uuid4().hex)
        with connection.cursor() as cursor:
            cursor.execute(f"CREATE ROLE {role} NOLOGIN NOSUPERUSER NOBYPASSRLS")
            cursor.execute(f"GRANT USAGE ON SCHEMA public TO {role}")
            cursor.execute(
                f"GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO {role}"
            )
            cursor.execute(
                f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {role}"
            )
        try:
            with connection.cursor() as cursor:
                cursor.execute(f"SET LOCAL ROLE {role}")
            with self.assertRaises(DatabaseError), transaction.atomic():
                m.PawnLoan.objects.filter(pk=loan.pk).update(
                    ltv_override_ratio=Decimal(".95")
                )
            from copy import deepcopy
            from apps.tenant_apps.loans.services.recorded_history import _digest

            original = loan.approval_snapshots.get()
            forged = deepcopy(original.payload)
            forged.pop("ltv_exception_authorization")
            with (
                self.assertRaisesMessage(DatabaseError, "Approval must freeze"),
                transaction.atomic(),
            ):
                m.PawnLoanApprovalSnapshot.objects.create(
                    loan=loan,
                    version=2,
                    payload=forged,
                    fingerprint=_digest(forged),
                    approved_by=self.owner,
                )
            from importlib import import_module

            downgrade_check = import_module(
                "apps.tenant_apps.loans.migrations.0095_loan_ltv_exception"
            ).REVERSE.split("DROP TRIGGER")[0]
            with (
                self.assertRaises(DatabaseError),
                transaction.atomic(),
                connection.cursor() as cursor,
            ):
                cursor.execute(downgrade_check)
        finally:
            with connection.cursor() as cursor:
                cursor.execute("RESET ROLE")
                cursor.execute(f"DROP OWNED BY {role}")
                cursor.execute(f"DROP ROLE {role}")

    def test_exception_authority_can_be_delegated_and_is_rechecked_on_approval(self):
        from apps.orgs.access import resolve_workspace_access
        from apps.tenancy.testing import workspace_role_permissions
        from django.contrib.auth.models import Permission
        from django.contrib.contenttypes.models import ContentType

        actor = self.admin()
        role = Membership.objects.get(user=actor, company=self.tenant).role
        self.assertFalse(
            resolve_workspace_access(actor=actor, workspace=self.tenant).can(
                "loan.ltv.override"
            )
        )
        grant = Permission.objects.get(
            content_type=ContentType.objects.get_for_model(type(self.tenant)),
            codename="loan_ltv_override",
        )
        workspace_role_permissions(role, self.tenant).add(grant)
        self.assertTrue(
            resolve_workspace_access(actor=actor, workspace=self.tenant).can(
                "loan.ltv.override"
            )
        )
        loan, _, _, _ = self.exceptional()
        workspace_role_permissions(role, self.tenant).remove(grant)
        with self.assertRaises(PermissionDenied):
            approve_pawn_loan(loan.pk, actor=actor)
        workspace_role_permissions(role, self.tenant).add(grant)
        approval = approve_pawn_loan(loan.pk, actor=actor)
        self.assertEqual(approval.approved_by_id, actor.pk)
        self.assertEqual(
            approval.payload["ltv_exception_authorization"]["actor_id"], actor.pk
        )

    def test_disburser_can_pay_an_already_authorized_exception_without_reauthorizing_it(
        self,
    ):
        from apps.tenant_apps.loans.services.pawn_disbursal import disburse_pawn_loan

        loan, _, _, _ = self.exceptional()
        approval = approve_pawn_loan(loan.pk, actor=self.owner)
        actor = self.admin()
        disburse_pawn_loan(loan.pk, actor=actor, effective_date=loan.loan_date)
        loan.refresh_from_db()
        self.assertEqual(loan.state, "ACTIVE")
        self.assertEqual(loan.policy_snapshot.maximum_ltv_ratio, Decimal(".9"))
        self.assertEqual(loan.disbursal_snapshot.approval_snapshot_id, approval.pk)
        self.assertEqual(
            approval.payload["ltv_exception_authorization"]["actor_id"], self.owner.pk
        )

    def test_each_item_still_obeys_exception_and_retained_value_uses_saved_limit(self):
        data = self._payload(self.license, self.series)
        data.pop("collateral-0-photograph")
        for key, value in list(data.items()):
            if key.startswith("collateral-0-"):
                data[key.replace("collateral-0-", "collateral-1-")] = value
        data.update(
            action="review",
            ltv_override_ratio=".9",
            ltv_override_reason="Two items reviewed together",
            **{
                "collateral-TOTAL_FORMS": "2",
                "collateral-0-latest_appraised_value": "5000",
                "collateral-1-latest_appraised_value": "5000",
                "collateral-0-allocated_principal": "4500",
                "collateral-1-allocated_principal": "4500",
            },
        )
        data["action"] = "preview"
        data["collateral-0-allocated_principal"] = "4600"
        data["collateral-1-allocated_principal"] = "4400"
        rejected = self.client.post(reverse("loans:pawn_loan_create"), data)
        self.assertIsNone(rejected.context["economics_preview"])
        self.assertFalse(m.PawnLoan.objects.exists())
        data.update(
            action="review",
            **{
                "collateral-0-allocated_principal": "4500",
                "collateral-1-allocated_principal": "4500",
            },
        )
        response = self.client.post(reverse("loans:pawn_loan_create"), data)
        self.assertEqual(response.status_code, 302)
        loan = m.PawnLoan.objects.get()
        review = self.client.get(response.url)
        self.assertEqual(self.confirm(response.url, review).status_code, 302)
        from apps.tenant_apps.loans.selectors.release_readiness import (
            get_pawn_loan_release_readiness,
        )

        readiness = get_pawn_loan_release_readiness(
            loan.pk,
            selected_item_ids=[loan.collateral_items.first().pk],
            as_of_date=loan.loan_date,
        )
        self.assertEqual(readiness.retained_collateral_value, Decimal("5000"))
        self.assertEqual(readiness.principal_reduction_required, Decimal("4500"))

    def test_portable_exception_roundtrip_and_no_downgrade(self):
        from datetime import date
        from uuid import uuid4
        from apps.orgs.models import Company
        from apps.tenancy.context import without_workspace_context, workspace_context
        from apps.tenancy.testing import start_workspace_trial
        from apps.tenant_apps.party.models import Party
        from apps.tenant_apps.data_portability.models import (
            PartyIdentity,
            SourceIdentity,
        )
        from apps.tenant_apps.loans.services.license_series import create_license
        from apps.tenant_apps.loans.services.servicing_bundle import (
            export_servicing_bundle,
            restore_servicing_bundle,
        )
        from apps.tenant_apps.loans.services.servicing_bundle_contract import (
            read_bundle,
            decode,
        )

        from apps.tenant_apps.loans.services.license_series import update_license

        update_license(
            self.license, actor=self.owner, notes="Fictional original licence evidence"
        )
        loan, path, _, review = self.exceptional()
        self.confirm(path, review)
        content = export_servicing_bundle(
            workspace_id=self.tenant.pk, actor=self.owner, loan_id=loan.pk
        )
        document, _ = read_bundle(content)
        self.assertEqual(document["profile"], "loan-servicing-bundle/9")
        source_approval = document["tables"]["PawnLoanApprovalSnapshot"][0]
        with self.assertRaisesMessage(ValueError, "version 9"):
            decode(
                "PawnLoanApprovalSnapshot",
                source_approval,
                profile="loan-servicing-bundle/8",
            )
        with without_workspace_context():
            target = Company.objects.create(
                name="LTV restore target",
                schema_name="ltv_restore_" + uuid4().hex,
                owner=self.owner,
                creator=self.owner,
            )
        with without_workspace_context(), workspace_context(target.pk):
            role, _ = Role.objects.get_or_create(name="Owner")
            Membership.objects.get_or_create(
                user=self.owner, company=target, defaults={"role": role}
            )
            start_workspace_trial(target)
            key = str(loan.pk)
            setup = document["setup"][key]
            party = Party.objects.create(
                workspace=target, display_name="Fictional restored borrower"
            )
            identity = PartyIdentity.objects.create(workspace=target, party=party)
            SourceIdentity.objects.create(
                workspace=target,
                identity=identity,
                source_system=setup["borrower"]["source_system"],
                external_id=setup["borrower"]["id"],
                accepted_digest="a" * 64,
                local_digest="a" * 64,
            )
            license_ = create_license(
                workspace=target,
                actor=self.owner,
                name="Restored register",
                license_number=setup["licence_number"],
                issued_on=date(2020, 1, 1),
                expires_on=date(2099, 1, 1),
            )
            series = m.LoanSeries.objects.create(
                license=license_, name="Restored", code="R"
            )
            product = m.LoanProduct.objects.create(
                workspace=target, code="R", name="Restored"
            )
            version = m.LoanProductVersion.objects.create(
                product=product,
                version=1,
                status="RETIRED",
                maximum_tenor_months=1200,
                **setup["product"],
            )
            args = dict(
                workspace_id=target.pk,
                actor=self.owner,
                content=content,
                mapping={
                    key: dict(
                        borrower_id=party.pk,
                        revision_id=license_.revisions.get().pk,
                        series_id=series.pk,
                        product_version_id=version.pk,
                    )
                },
            )
            preview = restore_servicing_bundle(**args)
            self.assertFalse(m.PawnLoan.objects.filter(workspace=target).exists())
            result = restore_servicing_bundle(
                **args, expected_sha256=preview["sha256"], confirmed=True
            )
            restored = m.PawnLoan.objects.get(pk=result["loans"][0])
            self.assertEqual(restored.policy_snapshot.maximum_ltv_ratio, Decimal(".9"))
            self.assertEqual(restored.ltv_override_ratio, Decimal(".9"))
            self.assertEqual(restored.ltv_override_reason, loan.ltv_override_reason)
            again, _ = read_bundle(
                export_servicing_bundle(
                    workspace_id=target.pk, actor=self.owner, loan_id=restored.pk
                )
            )
            self.assertEqual(again["profile"], "loan-servicing-bundle/9")
            self.assertEqual(
                again["positions"][str(restored.pk)]["recorded"],
                document["positions"][key]["recorded"],
            )

    def test_public_download_keeps_exception_when_no_photos_force_a_wider_bundle(self):
        from apps.tenant_apps.loans.services.license_series import update_license
        from apps.tenant_apps.loans.services.opening_export import export_loan_data
        from apps.tenant_apps.loans.services.history_export import export_history
        from apps.tenant_apps.loans.services.servicing_bundle_contract import (
            read_bundle,
        )

        update_license(
            self.license, actor=self.owner, notes="Fictional source licence evidence"
        )
        data = self._payload(self.license, self.series)
        data.pop("collateral-0-photograph")
        data.update(
            action="review",
            ltv_override_ratio=".9",
            ltv_override_reason="One-loan lending decision",
            **{
                "collateral-0-latest_appraised_value": "10000",
                "collateral-0-allocated_principal": "9000",
            },
        )
        response = self.client.post(reverse("loans:pawn_loan_create"), data)
        self.assertEqual(response.status_code, 302)
        self.confirm(response.url, self.client.get(response.url))
        loan = m.PawnLoan.objects.get()
        self.assertFalse(m.PawnCollateralPhoto.objects.exists())
        content, filename = export_loan_data(
            workspace_id=self.tenant.pk, actor=self.owner, loan_id=loan.pk
        )
        self.assertEqual(filename, "loan-servicing.zip")
        document, _ = read_bundle(content)
        self.assertEqual(document["profile"], "loan-servicing-bundle/9")
        with self.assertRaisesMessage(ValueError, "version 9"):
            export_history(
                workspace_id=self.tenant.pk, actor=self.owner, loan_id=loan.pk
            )
