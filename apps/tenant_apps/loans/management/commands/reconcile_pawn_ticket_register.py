"""Preview or apply an explicitly reviewed ticket identity conversion."""

import json
import re
from datetime import date

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from apps.tenant_apps.loans.domain.series_numbering import TicketNumberError
from apps.tenant_apps.loans.management.workspace import command_workspace
from apps.tenant_apps.loans.models import LoanSeries
from apps.tenant_apps.loans.services.chronological_issuance import (
    apply_chronological_backfill,
    apply_forward_ticket_cutoff,
    review_chronological_backfill,
    review_forward_ticket_cutoff,
)


class Command(BaseCommand):
    help = "Review one register's numeric ticket mapping or apply the exact reviewed digest."

    def add_arguments(self, parser):
        parser.add_argument("--workspace-id", required=True, type=int)
        parser.add_argument("--series-id", required=True, type=int)
        parser.add_argument("--minimum", required=True, type=int)
        parser.add_argument(
            "--forward-cutoff",
            type=date.fromisoformat,
            help="Preview a forward-only cutoff using YYYY-MM-DD.",
        )
        parser.add_argument(
            "--retained-reference",
            action="append",
            default=[],
            metavar="PRINTED=NUMBER",
            help="Record paper-book evidence for an irregular ticket. Use PRINTED=outside if it occupies no number in this series.",
        )
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--expected-digest")
        parser.add_argument("--actor-id", type=int)

    def handle(self, *args, **options):
        if connection.vendor != "postgresql" or connection.in_atomic_block:
            raise CommandError("Run on PostgreSQL outside an existing transaction.")
        applying = options["apply"]
        cutoff = options["forward_cutoff"]
        retained_numbers = {}
        if options["retained_reference"] and cutoff is None:
            raise CommandError("Use --retained-reference with --forward-cutoff.")
        for item in options["retained_reference"]:
            reference, separator, value = item.rpartition("=")
            if (
                not separator
                or not reference
                or reference in retained_numbers
                or (value != "outside" and not re.fullmatch(r"[1-9][0-9]{0,18}", value))
            ):
                raise CommandError(
                    "Supply each retained reference once as PRINTED=NUMBER or PRINTED=outside."
                )
            retained_numbers[reference] = None if value == "outside" else int(value)
        digest, actor_id = options["expected_digest"], options["actor_id"]
        if applying and (
            not actor_id or not re.fullmatch(r"[0-9a-f]{64}", digest or "")
        ):
            raise CommandError(
                "Apply requires --actor-id and the reviewed --expected-digest."
            )
        if not applying and (digest is not None or actor_id is not None):
            raise CommandError(
                "Use --actor-id and --expected-digest only with --apply."
            )
        try:
            with transaction.atomic():
                if not applying:
                    with connection.cursor() as cursor:
                        cursor.execute(
                            "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"
                        )
                with command_workspace(
                    options["workspace_id"], read_only=not applying
                ) as workspace:
                    series = (
                        LoanSeries.objects.filter(
                            workspace_id=workspace.pk,
                            pk=options["series_id"],
                        )
                        .select_related("license__workspace")
                        .first()
                    )
                    if series is None:
                        raise CommandError("Register not found in this Workspace.")
                    if applying:
                        actor = (
                            get_user_model()
                            .objects.filter(pk=actor_id, is_active=True)
                            .first()
                        )
                        if actor is None:
                            raise CommandError(
                                "Choose an active actor with setup authority."
                            )
                        arguments = dict(
                            minimum=options["minimum"],
                            expected_digest=digest,
                            actor=actor,
                        )
                        if cutoff is not None:
                            result = apply_forward_ticket_cutoff(
                                series,
                                cutoff=cutoff,
                                retained_numbers=retained_numbers,
                                **arguments,
                            )
                        else:
                            result = apply_chronological_backfill(series, **arguments)
                    elif cutoff is not None:
                        result = review_forward_ticket_cutoff(
                            series,
                            minimum=options["minimum"],
                            cutoff=cutoff,
                            retained_numbers=retained_numbers,
                        )
                    else:
                        result = review_chronological_backfill(
                            series, minimum=options["minimum"]
                        )
        except (PermissionDenied, TicketNumberError) as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(json.dumps(result, sort_keys=True))
