"""Application service for configurable official document issuance."""

from dataclasses import dataclass
import hashlib
from types import SimpleNamespace

from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils import timezone
from .action_access import require_loan_action

from apps.tenant_apps.loans.documents import (
    ConfigurableDocumentRenderer,
    DocumentAsset,
    DocumentLayoutValidator,
    legacy_print_profile,
)
from apps.tenant_apps.loans.services.document_layouts import LoanDocumentLayoutService
from apps.tenant_apps.loans.services.documents import PawnLoanDocumentService
from apps.tenant_apps.loans.services.print_profiles import (
    LoanDocumentPrintProfileService,
    ResolvedPrintProfile,
)


@dataclass(frozen=True)
class ConfigurableDocumentIssueResult:
    issue: object | None
    use_fixed_renderer: bool = False


def render_loan_ticket_preview(
    *, loan, payload, actor, address_id=None, recorded=False
):
    """Use the assigned print layout and paper without saving an issue."""
    if recorded:
        return PawnLoanDocumentService.render_payload(
            payload, copy_labels=(), preview=True
        ).pdf

    revision = LoanDocumentLayoutService.resolve(
        workspace=loan.workspace,
        document_type="loan_ticket",
        license=loan.license,
        series=loan.series,
    )
    if revision is None:
        return PawnLoanDocumentService.render_payload(payload, preview=True).pdf

    layout = DocumentLayoutValidator.load(revision.definition)
    assets = _revision_assets(revision)
    if layout.schema_version >= 4:
        from .ticket_documents import prepare_ticket_document

        prepared = prepare_ticket_document(
            loan=loan, layout=layout, actor=actor, address_id=address_id, preview=True
        )
        payload, assets = prepared.payload, assets + prepared.assets
    profile = LoanDocumentPrintProfileService.resolve(
        workspace=loan.workspace, document_type="loan_ticket", series=loan.series
    )
    return ConfigurableDocumentRenderer.render_with_print_profile(
        payload, layout, profile.definition, assets=assets, preview=True
    ).pdf


def recorded_ticket_source(loan):
    from .borrower_corrections import borrower_document_fingerprint

    origin = (
        loan.loan_events.filter(
            event_kind__in=("DISBURSAL", "RENEWAL_OPENING"),
            reversed_by_event__isnull=True,
        )
        .order_by("-pk")
        .first()
    )
    if origin is None:
        raise ValueError("The recorded ticket requires its original loan event.")
    return origin.pk, borrower_document_fingerprint(loan, origin.payload_fingerprint)


def issue_configurable_document(
    *,
    workspace,
    payload,
    loan,
    source_type,
    source_id,
    source_fingerprint,
    actor=None,
    request=None,
    fixed_recovery=False,
    legacy_profile_recovery=False,
    use_fixed_layout=False,
) -> ConfigurableDocumentIssueResult:
    """Resolve, render, and persist an official issue, or request fixed fallback."""

    if workspace.pk != loan.workspace_id:
        raise PermissionDenied("Document workspace does not match the loan.")
    require_loan_action(loan, actor, "data.view")
    if fixed_recovery or legacy_profile_recovery:
        require_loan_action(loan, actor, "workspace.settings.manage")

    if fixed_recovery:
        LoanDocumentLayoutService.audit_fixed_recovery(
            workspace=workspace,
            source_type=source_type,
            source_id=source_id,
            actor=actor,
            request=request,
        )
        return ConfigurableDocumentIssueResult(None, use_fixed_renderer=True)
    existing = LoanDocumentLayoutService.find_official_issue(
        workspace=workspace,
        document_type=payload.document_type,
        source_type=source_type,
        source_id=source_id,
        source_fingerprint=source_fingerprint,
    )
    if existing is not None:
        return ConfigurableDocumentIssueResult(existing)
    source_snapshot = None
    if (
        payload.document_type == "loan_ticket"
        and source_type == "PawnLoan"
        and (
            source_fingerprint == f"current-state-ticket:{source_id}"
            or source_fingerprint.startswith(
                f"current-state-ticket:{source_id}:correction:"
            )
        )
    ):
        source_snapshot = {
            "schema_version": 2,
            "workspace_id": workspace.pk,
            "captured_at": timezone.now().isoformat(),
            "verification_id": payload.verification_id,
            "document_fingerprint": source_fingerprint,
            "fields": {
                field.key: str(field.value)
                for field in payload.fields
                if field.key
                in {"borrower.display", "borrower.name", "borrower.address"}
                and field.value is not None
            },
        }
    revision = (
        None
        if use_fixed_layout
        else LoanDocumentLayoutService.resolve(
            workspace=workspace,
            document_type=payload.document_type,
            license=loan.license,
            series=loan.series,
        )
    )
    if revision is None:
        result = PawnLoanDocumentService.render_payload(payload)
        rendered = SimpleNamespace(
            pdf=result.pdf,
            renderer_version=PawnLoanDocumentService.fixed_renderer_version(
                payload.document_type
            ),
            payload_hash=hashlib.sha256(repr(payload).encode()).hexdigest(),
            layout_hash="",
            asset_hashes={},
        )
        issue = LoanDocumentLayoutService.issue(
            workspace=workspace,
            document_type=payload.document_type,
            source_type=source_type,
            source_id=source_id,
            source_fingerprint=source_fingerprint,
            payload_schema_version=payload.schema_version,
            render_result=rendered,
            filename=payload.file_name,
            actor=actor,
            source_snapshot=source_snapshot,
        )
        return ConfigurableDocumentIssueResult(issue)
    layout = DocumentLayoutValidator.load(revision.definition)
    if layout.schema_version >= 4 and payload.document_type == "loan_ticket":
        return _issue_precision_ticket(
            workspace=workspace,
            loan=loan,
            revision=revision,
            layout=layout,
            source_type=source_type,
            source_id=source_id,
            source_fingerprint=source_fingerprint,
            actor=actor,
            request=request,
            legacy_profile_recovery=legacy_profile_recovery,
        )
    print_profile = None
    assets = _revision_assets(revision)
    if payload.document_type == "loan_ticket":
        if legacy_profile_recovery:
            LoanDocumentLayoutService.audit_legacy_profile_recovery(
                workspace=workspace,
                source_type=source_type,
                source_id=source_id,
                actor=actor,
                request=request,
            )
            print_profile = ResolvedPrintProfile(
                source_scope="LEGACY_LAYOUT",
                definition=legacy_print_profile(layout),
            )
            rendered = ConfigurableDocumentRenderer.render(
                payload, layout, assets=assets
            )
        else:
            print_profile = LoanDocumentPrintProfileService.resolve(
                workspace=workspace,
                document_type=payload.document_type,
                series=loan.series,
            )
            rendered = ConfigurableDocumentRenderer.render_with_print_profile(
                payload,
                layout,
                print_profile.definition,
                assets=assets,
            )
    else:
        rendered = ConfigurableDocumentRenderer.render(payload, layout, assets=assets)
    issue = LoanDocumentLayoutService.issue(
        workspace=workspace,
        document_type=payload.document_type,
        source_type=source_type,
        source_id=source_id,
        source_fingerprint=source_fingerprint,
        payload_schema_version=payload.schema_version,
        render_result=rendered,
        filename=payload.file_name,
        actor=actor,
        revision=revision,
        print_profile=print_profile,
        source_snapshot=source_snapshot,
    )
    return ConfigurableDocumentIssueResult(issue)


@transaction.atomic
def _issue_precision_ticket(
    *,
    workspace,
    loan,
    revision,
    layout,
    source_type,
    source_id,
    source_fingerprint,
    actor,
    request,
    legacy_profile_recovery,
):
    from apps.tenant_apps.loans.models import PawnLoan
    from .ticket_documents import prepare_ticket_document

    if legacy_profile_recovery:
        raise ValueError(
            "Precision tickets require a print profile; legacy recovery is unavailable."
        )
    # Serialize first issue before reading mutable Party facts or private media.
    loan = PawnLoan.objects.select_for_update().get(pk=loan.pk, workspace=workspace)
    existing = LoanDocumentLayoutService.find_official_issue(
        workspace=workspace,
        document_type="loan_ticket",
        source_type=source_type,
        source_id=source_id,
        source_fingerprint=source_fingerprint,
    )
    if existing:
        return ConfigurableDocumentIssueResult(existing)
    prepared = prepare_ticket_document(
        loan=loan,
        layout=layout,
        actor=actor,
        address_id=request.GET.get("address") if request else None,
    )
    if prepared.source_snapshot.get("document_fingerprint") != source_fingerprint:
        raise ValueError("Loan approval changed. Refresh before issuing the ticket.")
    profile = LoanDocumentPrintProfileService.resolve(
        workspace=workspace, document_type="loan_ticket", series=loan.series
    )
    result = ConfigurableDocumentRenderer.render_with_print_profile(
        prepared.payload,
        layout,
        profile.definition,
        assets=_revision_assets(revision) + prepared.assets,
    )
    issue = LoanDocumentLayoutService.issue(
        workspace=workspace,
        document_type="loan_ticket",
        source_type=source_type,
        source_id=source_id,
        source_fingerprint=source_fingerprint,
        payload_schema_version=2,
        render_result=result,
        filename=prepared.payload.file_name,
        actor=actor,
        revision=revision,
        print_profile=profile,
        source_snapshot=prepared.source_snapshot,
    )
    return ConfigurableDocumentIssueResult(issue)


def _revision_assets(revision):
    values = []
    for asset in revision.assets.all():
        asset.file.open("rb")
        try:
            content = asset.file.read()
        finally:
            asset.file.close()
        values.append(
            DocumentAsset(
                asset.key,
                asset.kind,
                asset.mime_type,
                content,
                asset.workspace_id,
                asset.sha256,
                asset.width,
                asset.height,
                asset.page_count,
            )
        )
    return tuple(values)


@transaction.atomic
def issue_recorded_document(*, workspace, loan, actor, position=False):
    """Serialize a paper copy with its financial and transaction-coverage source."""
    from django.utils import timezone
    from apps.tenant_apps.loans.models import PawnLoan
    from apps.tenant_apps.loans.documents import (
        PawnLoanDocumentProjectionBuilder as Builder,
    )

    loan = PawnLoan.objects.select_for_update(of=("self",)).get(
        pk=loan.pk, workspace=workspace
    )
    require_loan_action(loan, actor, "data.view")
    day = timezone.localdate()
    payload = Builder.recorded_contract(loan, position=position, as_of_date=day)
    if position:
        from .borrower_corrections import borrower_document_fingerprint

        source_type, source_id = "PawnLoan", loan.pk
        fingerprint = borrower_document_fingerprint(
            loan, Builder.recorded_position_fingerprint(loan, day)
        )
    else:
        source_type = "PawnLoanEvent"
        source_id, fingerprint = recorded_ticket_source(loan)
    existing = LoanDocumentLayoutService.find_official_issue(
        workspace=workspace,
        document_type=payload.document_type,
        source_type=source_type,
        source_id=source_id,
        source_fingerprint=fingerprint,
    )
    if existing:
        return existing, payload
    rendered = PawnLoanDocumentService.render_payload(payload, copy_labels=())
    result = SimpleNamespace(
        pdf=rendered.pdf,
        renderer_version="fixed-recorded-contract-v1",
        payload_hash=hashlib.sha256(repr(payload).encode()).hexdigest(),
        layout_hash="",
        asset_hashes={},
    )
    issue = LoanDocumentLayoutService.issue(
        workspace=workspace,
        document_type=payload.document_type,
        source_type=source_type,
        source_id=source_id,
        source_fingerprint=fingerprint,
        payload_schema_version=payload.schema_version,
        render_result=result,
        filename=payload.file_name,
        actor=actor,
    )
    return issue, payload


__all__ = [
    "ConfigurableDocumentIssueResult",
    "issue_configurable_document",
    "issue_recorded_document",
]
