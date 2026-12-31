"""Review or explicitly activate one legacy loan as current-state authority."""

import json
from datetime import date

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.core.management.base import BaseCommand, CommandError

from apps.orgs.access import resolve_workspace_access
from apps.tenant_apps.loans.current_state_rollout import current_state_lending_enabled
from apps.tenant_apps.loans.management.workspace import command_workspace
from apps.tenant_apps.loans.selectors.current_position import get_current_loan_position
from apps.tenant_apps.loans.services.current_balance_shadow import (
    sync_current_balance_shadow,
)
from apps.tenant_apps.loans.services.current_state_activation import (
    activate_current_state_balance,
    require_compatible_schedule,
    require_transferable_collateral,
)


class Command(BaseCommand):
    help = (
        "Review one legacy loan against current-state totals; activate only with "
        "the exact reviewed revision and fingerprint."
    )

    def add_arguments(self, parser):
        parser.add_argument("--workspace-id", type=int, required=True)
        parser.add_argument("--actor-id", type=int, required=True)
        parser.add_argument("--loan-id", type=int, required=True)
        parser.add_argument("--as-of-date", type=date.fromisoformat, required=True)
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--expected-revision", type=int)
        parser.add_argument("--expected-fingerprint")
        parser.add_argument("--accepted-interest")

    def handle(self, *args, **options):
        try:
            actor = get_user_model().objects.get(pk=options["actor_id"])
            with command_workspace(options["workspace_id"]) as workspace:
                resolve_workspace_access(actor=actor, workspace=workspace).require(
                    "workspace.settings.manage"
                )
                if options["apply"]:
                    if (
                        not options["expected_revision"]
                        or not options["expected_fingerprint"]
                    ):
                        raise ValueError(
                            "Activation requires the reviewed revision and fingerprint."
                        )
                    if not current_state_lending_enabled(workspace):
                        raise CommandError(
                            "Enable current-state servicing before activation."
                        )
                    balance = activate_current_state_balance(
                        options["loan_id"],
                        actor=actor,
                        as_of_date=options["as_of_date"],
                        expected_revision=options["expected_revision"],
                        expected_fingerprint=options["expected_fingerprint"],
                        accepted_interest_outstanding=options["accepted_interest"],
                    )
                    result = {
                        "action": "activated",
                        "loan_id": balance.loan_id,
                        "position_date": balance.position_date,
                        "revision": balance.revision,
                        "recorded_total_due": balance.total_due,
                    }
                else:
                    balance = sync_current_balance_shadow(
                        options["loan_id"],
                        as_of_date=options["as_of_date"],
                        actor=actor,
                    )
                    position = get_current_loan_position(
                        options["loan_id"], as_of_date=options["as_of_date"]
                    )
                    require_transferable_collateral(position.loan)
                    require_compatible_schedule(position)
                    result = {
                        "action": "reviewed",
                        "loan_id": balance.loan_id,
                        "position_date": balance.position_date,
                        "revision": balance.revision,
                        "fingerprint": balance.source_fingerprint,
                        "recorded_total_due": position.recorded_total_due,
                        "collection_total_due": position.collection_total_due,
                        "collection_interest_outstanding": (
                            position.collection_interest_outstanding
                        ),
                        "projected_interest": position.projected_interest,
                        "complete": position.complete,
                        "warnings": position.warnings,
                    }
                self.stdout.write(json.dumps(result, default=str, sort_keys=True))
        except (
            ValueError,
            PermissionDenied,
            get_user_model().DoesNotExist,
        ) as exc:
            raise CommandError(str(exc)) from exc
