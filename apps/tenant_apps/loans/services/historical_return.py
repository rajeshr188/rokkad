"""Only previously unrecorded, fully settled paper tickets with known return dates."""

from django.db import transaction

from apps.tenant_apps.data_portability.models import PartyIdentity, WorkspaceNamespace
from apps.tenant_apps.party.models import Party
from .closed_position import preview_closed_position, admit_closed_position
from .history_setup import require_history_setup_access


@transaction.atomic
def historical_return(
    *,
    workspace,
    actor,
    register,
    ticket,
    customer_code,
    returned_on,
    evidence,
    token="",
    confirmed=False,
):
    require_history_setup_access(workspace.pk, actor)
    if register.workspace_id != workspace.pk:
        raise ValueError("Choose a register in this workspace.")
    try:
        party = (
            Party.objects.select_for_update()
            .exclude(status="ARCHIVED")
            .get(workspace=workspace, party_code=customer_code)
        )
    except Party.DoesNotExist as exc:
        raise ValueError("Check the exact customer code in this workspace.") from exc
    namespace, _ = WorkspaceNamespace.objects.get_or_create(workspace=workspace)
    identity, _ = PartyIdentity.objects.get_or_create(workspace=workspace, party=party)
    day = returned_on.isoformat()
    document = dict(
        profile="loan-closed-position/1",
        source=dict(
            namespace=str(namespace.public_id),
            system="owner-return-register",
            loan_id=f"{register.license_id}/{ticket}",
        ),
        loan=dict(
            number=ticket,
            borrower_reference=dict(
                system=f"rokkad:{namespace.public_id}", id=str(identity.public_id)
            ),
            original_date=None,
            closed_on=day,
            original_principal=None,
            monthly_rate=None,
            tenure_months=None,
        ),
        position=dict(
            state="CLOSED",
            as_of=day,
            currency="INR",
            principal="0",
            interest="0",
            fees="0",
            custody="RETURNED_TO_BORROWER",
            basis="OWNER_CLOSED_POSITION",
            evidence_reference=evidence,
        ),
        earlier_history="UNAVAILABLE",
        retained_evidence=None,
    )
    args = dict(
        workspace_id=workspace.pk,
        actor=actor,
        document=document,
        borrower_id=party.pk,
        series_id=register.pk,
    )
    if token:
        loan, _ = admit_closed_position(**args, review_token=token, confirmed=confirmed)
        return dict(loan=loan)
    _, token = preview_closed_position(**args)
    return dict(customer=party, token=token)
