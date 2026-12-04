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
from .pawn_drafts import (
    create_pawn_draft_with_photos,
    prepare_pawn_loan_for_issue,
    save_draft_with_photos,
)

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
    return _submit_loan(
        command,
        actor=actor,
        token=token,
        photos=photos,
        save=create_pawn_draft_with_photos,
    )


def _prepare_issue_with_photos(command, *, actor, submission_id, photos):
    return save_draft_with_photos(
        lambda: prepare_pawn_loan_for_issue(
            command, actor=actor, submission_id=submission_id
        ),
        photos=photos,
        actor=actor,
    )


def _submit_loan(command, *, actor, token, photos, save):
    if command.workspace_id != current_workspace_id():
        raise PermissionDenied("Draft submission requires the active Workspace.")
    # Lock before number allocation or storage writes. A second worker waits for
    # the first transaction, then sees its committed loan. Failed saves roll back
    # the number and identity together; existing photo compensation remains used.
    workspace = Company.objects.select_for_update().get(pk=command.workspace_id)
    submission_id = draft_submission_id(token, workspace=workspace, actor=actor)
    existing = _existing(workspace, actor, submission_id)
    if existing is not None:
        return existing, False
    loan = save(command, photos=photos, actor=actor, submission_id=submission_id)
    return loan, True


def submit_and_complete_new_loan(
    command,
    *,
    actor,
    token,
    effective_date,
    photos=(),
    current_state=False,
    accepted_balance_date=None,
    accepted_principal=None,
    initial_interest=0,
    initial_fees=0,
    historical_net_payout=None,
    sequence_number=None,
    payout_review="",
):
    """Create a loan and record its payout as one atomic user action."""
    stored_files = []
    try:
        with transaction.atomic():
            if historical_net_payout is not None and not current_state:
                raise ValueError("Enter historical payout in current-state New Loan.")
            if current_state:
                from .current_state_origination import prepare_current_state_draft

                command = prepare_current_state_draft(command)
                if not command.use_recorded_terms:
                    command = replace(command, payout_review=payout_review)
            loan, created = _submit_loan(
                command,
                actor=actor,
                token=token,
                photos=photos,
                save=(
                    _prepare_issue_with_photos
                    if current_state
                    else create_pawn_draft_with_photos
                ),
            )
            if not created and loan.state == "ACTIVE":
                return loan, False
            if not created:
                raise ValueError(
                    "This form was already saved. Open the saved loan and review it before confirming payout."
                )
            stored_files = [
                (photo.file.storage, photo.file.name)
                for item in loan.collateral_items.all()
                for photo in item.photos.all()
                if photo.file and photo.file.name
            ]
            # Match the persisted decimals used by the separate draft/review flow;
            # an LTV input of .90 is stored as .900000 in PostgreSQL.
            loan.refresh_from_db()
            if current_state:
                from .current_state_origination import _activate_new_current_state_loan

                if effective_date != loan.loan_date:
                    raise ValueError("Payout date must match the loan date.")
                return (
                    _activate_new_current_state_loan(
                        loan,
                        actor=actor,
                        accepted_balance_date=accepted_balance_date,
                        accepted_principal=accepted_principal,
                        interest=initial_interest,
                        fees=initial_fees,
                        historical_net_payout=historical_net_payout,
                        sequence_number=sequence_number,
                        recorded_terms=command.use_recorded_terms,
                    ),
                    True,
                )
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
            return loan, created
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
