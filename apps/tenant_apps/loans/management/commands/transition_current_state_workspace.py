"""Review and convert all active legacy loans in one Workspace."""

import json
from datetime import date
from decimal import Decimal, InvalidOperation

from django.core.exceptions import PermissionDenied
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.orgs.access import resolve_workspace_access
from apps.tenant_apps.loans.current_state_rollout import current_state_lending_enabled
from apps.tenant_apps.loans.management.workspace import command_workspace
from apps.tenant_apps.loans.models import (
    PawnLoan,
    PawnLoanAuction,
    PawnLoanCurrentBalance,
)
from apps.tenant_apps.loans.selectors.current_position import get_current_loan_position
from apps.tenant_apps.loans.services.current_balance_shadow import (
    sync_current_balance_shadow,
)
from apps.tenant_apps.loans.services.current_state_activation import (
    activate_current_state_balance,
)


class Command(BaseCommand):
    help = "Review or atomically convert all active legacy loans in one Workspace."

    def add_arguments(self, parser):
        parser.add_argument("--workspace-id", type=int, required=True)
        parser.add_argument("--actor-id", type=int, required=True)
        parser.add_argument("--as-of-date", type=date.fromisoformat, required=True)
        mode = parser.add_mutually_exclusive_group()
        mode.add_argument("--apply", action="store_true")
        mode.add_argument("--rehearse", action="store_true")
        parser.add_argument("--expected-count", type=int)
        parser.add_argument("--expected-collection-interest", type=Decimal)

    def handle(self, *args, **options):
        day = options["as_of_date"]
        writing = options["apply"] or options["rehearse"]
        try:
            with transaction.atomic():
                with command_workspace(
                    options["workspace_id"], read_only=not writing
                ) as workspace:
                    if workspace.owner_id != options["actor_id"]:
                        raise CommandError(
                            "Use the Workspace owner who reviewed the cutover."
                        )
                    actor = workspace.owner
                    resolve_workspace_access(actor=actor, workspace=workspace).require(
                        "workspace.settings.manage"
                    )
                    if writing:
                        if not current_state_lending_enabled(workspace):
                            raise CommandError(
                                "Enable current-state servicing before conversion."
                            )
                        if day != timezone.localdate():
                            raise CommandError(
                                "Use the current business date for conversion."
                            )
                    result = self.convert(workspace, actor, day, writing, options)
                if options["rehearse"]:
                    transaction.set_rollback(True)
        except (InvalidOperation, PermissionDenied, ValueError) as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(json.dumps(result, default=str, sort_keys=True))

    def convert(self, workspace, actor, day, writing, options):
        active = PawnLoan.objects.filter(state="ACTIVE")
        accepted_ids = PawnLoanCurrentBalance.objects.filter(
            source=PawnLoanCurrentBalance.Source.CURRENT_STATE
        ).values("loan_id")
        candidates = active.exclude(pk__in=accepted_ids).order_by("pk")
        if writing:
            candidates = candidates.select_for_update()
        loans = list(candidates)
        open_auctions = set(
            PawnLoanAuction.objects.filter(
                loan_id__in=[loan.pk for loan in loans],
                state__in=("INITIATED", "IN_PROGRESS"),
            ).values_list("loan_id", flat=True)
        )
        reviewed = []
        for loan in loans:
            custody = self.custody(loan)
            if not custody or any(item[1] != "IN_VAULT" for item in custody):
                raise CommandError(f"Loan {loan.pk} requires custody review.")
            if loan.pk in open_auctions:
                raise CommandError(f"Loan {loan.pk} has an open auction.")
            position = get_current_loan_position(loan.pk, as_of_date=day)
            if not position.complete:
                raise CommandError(
                    f"Loan {loan.pk} has an unresolved position warning."
                )
            reviewed.append((loan, position, custody))

        recorded_interest = sum(
            (position.recorded_interest_outstanding for _, position, _ in reviewed),
            Decimal("0"),
        )
        collection_interest = sum(
            (position.collection_interest_outstanding for _, position, _ in reviewed),
            Decimal("0"),
        )
        result = {
            "workspace": workspace.slug,
            "date": day,
            "action": "reviewed",
            "legacy_active_count": len(reviewed),
            "recorded_interest": recorded_interest,
            "collection_interest": collection_interest,
            "additional_interest": collection_interest - recorded_interest,
        }
        if not writing:
            return result

        if (
            options["expected_count"] != len(reviewed)
            or options["expected_collection_interest"] != collection_interest
        ):
            raise CommandError(
                "The reviewed loan count or collection interest does not match."
            )
        for loan, position, custody in reviewed:
            shadow = sync_current_balance_shadow(
                loan.pk,
                as_of_date=day,
                actor=actor,
                financial_inputs=position.financial_inputs,
            )
            accepted = activate_current_state_balance(
                loan.pk,
                actor=actor,
                as_of_date=day,
                expected_revision=shadow.revision,
                expected_fingerprint=shadow.source_fingerprint,
                accepted_interest_outstanding=position.collection_interest_outstanding,
            )
            if (
                accepted.total_due != position.collection_total_due
                or accepted.principal_outstanding != position.principal_outstanding
                or accepted.interest_outstanding
                != position.collection_interest_outstanding
                or accepted.fees_outstanding != position.fees_outstanding
                or self.custody(loan) != custody
            ):
                raise CommandError(
                    f"Loan {loan.pk} failed balance or custody reconciliation."
                )
        if active.exclude(pk__in=accepted_ids).exists():
            raise CommandError(
                "Active legacy loans remain. No conversions were committed."
            )
        result["action"] = "rehearsed" if options["rehearse"] else "applied"
        return result

    @staticmethod
    def custody(loan):
        return tuple(
            loan.collateral_items.order_by("pk").values_list(
                "pk", "custody_state", "current_storage_location_id"
            )
        )
