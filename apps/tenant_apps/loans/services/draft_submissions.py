"""One browser form intent creates one loan, including its uploaded photographs."""

from dataclasses import replace
from uuid import UUID, uuid4

from django.core import signing
from django.core.exceptions import PermissionDenied
from django.db import transaction

from apps.orgs.models import Company
from apps.tenancy.context import current_workspace_id
from apps.tenant_apps.loans.models import PawnLoan
from .action_access import require_workspace_action
from .pawn_drafts import create_pawn_draft_with_photos

SALT = "loans.new-draft-submission.v1"


def _authorize(workspace, actor):
    if current_workspace_id() != workspace.pk:
        raise PermissionDenied("Draft submission requires the active Workspace.")
    require_workspace_action(workspace, actor, "data.create")


def new_draft_submission(*, workspace, actor):
    _authorize(workspace, actor)
    return signing.dumps(
        {"workspace": workspace.pk, "actor": actor.pk, "submission": str(uuid4())},
        salt=SALT,
    )


def draft_submission_id(token, *, workspace, actor):
    _authorize(workspace, actor)
    try:
        values = signing.loads(token or "", salt=SALT)
        if values["workspace"] != workspace.pk or values["actor"] != actor.pk:
            raise PermissionDenied(
                "This New loan form belongs to another workspace or signed-in user."
            )
        return UUID(values["submission"])
    except (signing.BadSignature, ValueError, KeyError, TypeError) as exc:
        raise ValueError(
            "This form's save reference is missing or invalid. Check Loans for a recent save before opening a fresh New loan form."
        ) from exc


def _existing(workspace, actor, submission_id):
    loan = PawnLoan.objects.filter(
        workspace=workspace, creation_submission_id=submission_id
    ).first()
    if loan is not None and loan.created_by_id != actor.pk:
        raise PermissionDenied("This save reference belongs to another recording user.")
    return loan


def saved_draft_submission(*, workspace, actor, token):
    """Recover a completed save before revalidating now-stale form choices/files."""
    return _existing(
        workspace, actor, draft_submission_id(token, workspace=workspace, actor=actor)
    )


@transaction.atomic
def submit_new_draft(command, *, actor, token, photos=()):
    existing, submission_id = _lock_submission(command, actor=actor, token=token)
    if existing is not None:
        return existing, False
    return (
        create_pawn_draft_with_photos(
            command, actor=actor, submission_id=submission_id, photos=photos
        ),
        True,
    )


def _lock_submission(command, *, actor, token):
    if command.workspace_id != current_workspace_id():
        raise PermissionDenied("Draft submission requires the active Workspace.")
    # Lock before number allocation or storage writes. A second worker waits for
    # the first transaction, then sees its committed loan. Failed saves roll back
    # the number and identity together; existing photo compensation remains used.
    workspace = Company.objects.select_for_update().get(pk=command.workspace_id)
    submission_id = draft_submission_id(token, workspace=workspace, actor=actor)
    return _existing(workspace, actor, submission_id), submission_id


def submit_and_complete_new_loan(
    command,
    *,
    actor,
    token,
    effective_date,
    photos=(),
    current_state=False,
    sequence_number=None,
    payout_review="",
):
    """Create a loan and record its payout as one atomic user action."""
    stored_files = []
    try:
        with transaction.atomic():
            existing, submission_id = _lock_submission(
                command, actor=actor, token=token
            )
            if existing is not None:
                if existing.state == "ACTIVE":
                    return existing, False
                raise ValueError(
                    "This form was already saved. Open the saved loan and review it before confirming payout."
                )
            if current_state:
                from .current_state_origination import originate_current_state_loan

                if effective_date != command.loan_date:
                    raise ValueError("Payout date must match the loan date.")
                loan = originate_current_state_loan(
                    replace(command, payout_review=payout_review),
                    actor=actor,
                    submission_id=submission_id,
                    photos=photos,
                    rollback_files=stored_files,
                    sequence_number=sequence_number,
                )
                return loan, True

            loan = create_pawn_draft_with_photos(
                command,
                actor=actor,
                submission_id=submission_id,
                photos=photos,
                rollback_files=stored_files,
            )
            # Match the persisted decimals used by the separate draft/review flow;
            # an LTV input of .90 is stored as .900000 in PostgreSQL.
            loan.refresh_from_db()
            from .loan_workflow import make_review, review_and_disburse

            _, review_token = make_review(
                loan, actor=actor, effective_date=effective_date
            )
            review_and_disburse(
                loan.pk,
                actor=actor,
                effective_date=effective_date,
                token=review_token,
            )
            loan.refresh_from_db()
            return loan, True
    except Exception:
        # Media storage is external to the transaction. Remove photo files whose
        # rows rolled back if approval or payout validation fails afterward.
        for storage, name in stored_files:
            try:
                storage.delete(name)
            except Exception:
                # Keep the business error intact if the media backend is also down.
                pass
        raise
