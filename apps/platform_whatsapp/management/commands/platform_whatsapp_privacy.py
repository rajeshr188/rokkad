"""Private operator workflow; default planning never mutates business data."""

from datetime import datetime
import json
import os
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError, ObjectDoesNotExist
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError

from apps.platform_whatsapp import privacy
from apps.platform_whatsapp.privacy_journal import Journal, JournalError, digest


class Command(BaseCommand):
    help = "Plan or explicitly apply/recover platform WhatsApp personal-field removal. Never sends."

    def add_arguments(self, parser):
        parser.add_argument(
            "operation",
            choices=(
                "plan",
                "initialize-journal",
                "prepare",
                "apply",
                "cancel",
                "export-withdrawals",
                "replay",
                "expired-pairings",
            ),
        )
        parser.add_argument("--actor-id", type=int, required=True)
        parser.add_argument("--subject-id", type=int)
        parser.add_argument("--workspace-id", type=int, action="append", default=[])
        parser.add_argument("--delivery-id", type=int, action="append", default=[])
        parser.add_argument("--case-id")
        parser.add_argument("--review-at")
        parser.add_argument("--manifest")
        parser.add_argument("--confirm-digest")
        parser.add_argument("--authority-verified", action="store_true")
        parser.add_argument("--journal")
        parser.add_argument("--checkpoint")
        parser.add_argument("--key-file")
        parser.add_argument(
            "--apply",
            action="store_true",
            help="Required for expired-pairing cleanup only",
        )

    def handle(self, *args, **options):
        try:
            actor = get_user_model().objects.get(pk=options["actor_id"])
            privacy._operator(actor)
            operation = options["operation"]
            if operation == "plan":
                if len(options["workspace_id"]) != 1 or not all(
                    options[k] for k in ("subject_id", "case_id", "review_at")
                ):
                    raise ValueError(
                        "Explicit subject, case, one Workspace and review date required"
                    )
                manifest = privacy.plan_redaction(
                    actor=actor,
                    subject_id=options["subject_id"],
                    workspace_id=options["workspace_id"][0],
                    delivery_ids=options["delivery_id"],
                    case_id=options["case_id"],
                    review_at=datetime.fromisoformat(options["review_at"]),
                )
                if options["manifest"]:
                    # Refuse replacement of an earlier review or unrelated evidence.
                    fd = os.open(
                        options["manifest"], os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600
                    )
                    with os.fdopen(fd, "w", encoding="utf-8") as output:
                        json.dump(manifest, output, indent=2)
                result = {
                    "manifest_digest": digest(manifest),
                    "deliveries": len(manifest["rows"]),
                    "blocked_deliveries": len(manifest["blocked_delivery_ids"]),
                    "changed": 0,
                }
            elif operation == "expired-pairings":
                result = {
                    "contacts": len(
                        privacy.expired_pairings(actor=actor, apply=options["apply"])
                    ),
                    "applied": options["apply"],
                }
            else:
                if not all(options[k] for k in ("journal", "checkpoint", "key_file")):
                    raise ValueError(
                        "Independent journal, checkpoint and raw 32-byte key file required"
                    )
                key = Path(options["key_file"]).read_bytes()
                if Path(options["key_file"]).resolve() in (
                    Path(options["journal"]).resolve(),
                    Path(options["checkpoint"]).resolve(),
                ):
                    raise ValueError(
                        "Keep key custody separate from journal/checkpoint files"
                    )
                journal = Journal(
                    path=options["journal"],
                    checkpoint=options["checkpoint"],
                    key=key,
                    lineage=privacy.lineage(),
                )
                privacy._maintenance()
                if operation == "initialize-journal":
                    journal.initialize()
                    result = {"initialized": True}
                elif operation == "export-withdrawals":
                    result = {
                        "published": privacy.export_withdrawals(
                            actor=actor,
                            journal=journal,
                            workspace_ids=options["workspace_id"],
                        )
                    }
                elif operation == "replay":
                    result = {
                        "redacted": privacy.replay_journal(actor=actor, journal=journal)
                    }
                else:
                    if not options["authority_verified"] or not options["manifest"]:
                        raise ValueError(
                            "Record verified case authority and exact reviewed manifest"
                        )
                    manifest = json.loads(
                        Path(options["manifest"]).read_text(encoding="utf-8")
                    )
                    if options["confirm_digest"] != digest(manifest):
                        raise ValueError("Confirm the exact reviewed digest")
                    if operation == "prepare":
                        result = {
                            "prepared_digest": privacy.prepare_redaction(
                                actor=actor,
                                manifest=manifest,
                                journal=journal,
                                confirmed_digest=options["confirm_digest"],
                            )
                        }
                    elif operation == "cancel":
                        privacy.cancel_redaction(
                            actor=actor, manifest=manifest, journal=journal
                        )
                        result = {"cancelled": True}
                    else:
                        result = {
                            "redacted": privacy.apply_redaction(
                                actor=actor, manifest=manifest, journal=journal
                            )
                        }
            self.stdout.write(json.dumps(result, sort_keys=True))
        except (
            PermissionDenied,
            ValidationError,
            ObjectDoesNotExist,
            JournalError,
            ValueError,
            KeyError,
            TypeError,
            OSError,
            DatabaseError,
        ):
            raise CommandError(
                "Privacy operation unavailable; verify private scope, role, manifest and recovery evidence. No send was requested."
            ) from None
