"""Loan documents; existing services own business rules."""

import hashlib
from types import SimpleNamespace
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from apps.tenant_apps.loans.access import loans_workspace_required
from apps.tenant_apps.loans.domain import TransactionKind
from apps.tenant_apps.loans.documents import PawnLoanDocumentProjectionBuilder
from apps.tenant_apps.loans.models import (
    PawnLoan,
    LoanDocumentIssue,
    PawnLoanEvent,
    PawnLoanPayment,
    PawnLoanAuction,
    PawnLoanRelease,
    PawnLoanRenewal,
)
from apps.tenant_apps.loans.services import (
    DocumentLayoutServiceError,
    LoanDocumentLayoutService,
    PawnLoanDocumentError,
    PawnLoanDocumentService,
    issue_configurable_document,
)
from apps.tenant_apps.loans.services.print_profiles import PrintProfileServiceError
from apps.tenant_apps.party.document_selectors import DocumentAddressSelectionRequired
from .document_selection import address_selection_response
from apps.tenant_apps.loans.web.pawn_read_helpers import (
    _can_administer,
    _pawn_loan_for_workspace,
)


def _configurable_document_response(
    request,
    *,
    payload,
    loan,
    source_type,
    source_id,
    source_fingerprint,
    use_fixed_layout=False,
):
    use_fixed = request.GET.get("renderer") == "fixed"
    if use_fixed and not _can_administer(request):
        return HttpResponse(
            "Fixed-renderer recovery requires workspace administration access.",
            status=403,
            content_type="text/plain",
        )
    use_legacy_profile = request.GET.get("print_profile") == "legacy"
    if use_legacy_profile and not _can_administer(request):
        return HttpResponse(
            "Legacy print-profile recovery requires workspace administration access.",
            status=403,
            content_type="text/plain",
        )
    try:
        result = issue_configurable_document(
            workspace=request.loans_workspace,
            payload=payload,
            loan=loan,
            source_type=source_type,
            source_id=source_id,
            source_fingerprint=source_fingerprint,
            actor=request.user,
            request=request,
            fixed_recovery=use_fixed,
            legacy_profile_recovery=use_legacy_profile,
            use_fixed_layout=use_fixed_layout,
        )
    except DocumentAddressSelectionRequired as exc:
        return address_selection_response(request, exc)
    except (
        ValueError,
        ValidationError,
        DocumentLayoutServiceError,
        PrintProfileServiceError,
    ) as exc:
        return HttpResponse(str(exc), status=409, content_type="text/plain")
    if result.use_fixed_renderer:
        return None
    return _issued_document_response(result.issue, payload)


def _issued_document_response(issue, payload):
    try:
        pdf = LoanDocumentLayoutService.read_verified_artifact(issue)
    except DocumentLayoutServiceError as exc:
        response = HttpResponse(str(exc), status=409, content_type="text/plain")
        response["Cache-Control"] = "private, no-store"
        return response
    response = HttpResponse(pdf, content_type="application/pdf")
    response["Content-Disposition"] = f'inline; filename="{payload.file_name}"'
    response["Cache-Control"] = "private, no-store"
    response["X-Rokkad-Verification-ID"] = payload.verification_id
    response["X-Rokkad-Document-Issue"] = str(issue.pk)
    if issue.print_profile_hash:
        response["X-Rokkad-Print-Profile"] = issue.print_profile_name
        response["X-Rokkad-Print-Profile-Hash"] = issue.print_profile_hash
    return response


@loans_workspace_required
@require_GET
def pawn_imported_ticket_preview(request, pk):
    return _imported_ticket_response(request, pk, as_copy=False)


@loans_workspace_required
@require_GET
def pawn_imported_ticket_copy(request, pk):
    return _imported_ticket_response(request, pk, as_copy=True)


def _imported_ticket_response(request, pk, *, as_copy):
    from apps.tenant_apps.loans.services.imported_ticket_preview import (
        render_imported_ticket_copy,
        render_imported_ticket_preview,
    )

    loan = _pawn_loan_for_workspace(request, pk)
    try:
        renderer = (
            render_imported_ticket_copy if as_copy else render_imported_ticket_preview
        )
        pdf, filename = renderer(
            loan=loan, actor=request.user, address_id=request.GET.get("address")
        )
    except DocumentAddressSelectionRequired as exc:
        return address_selection_response(request, exc)
    except (ValueError, ValidationError) as exc:
        return HttpResponse(str(exc), status=409, content_type="text/plain")
    response = HttpResponse(pdf, content_type="application/pdf")
    response["Content-Disposition"] = f'inline; filename="{filename}"'
    response["Cache-Control"] = "private, no-store"
    if not as_copy:
        response["X-Rokkad-Preview"] = "true"
    response["X-Rokkad-Document-Kind"] = (
        "imported-copy" if as_copy else "imported-preview"
    )
    return response


def _ticket_browser_response(request, pk, response):
    """Preserve error status and plain PDF-client responses, add a way back for staff."""
    if (
        response.status_code == 409
        and response.get("Content-Type", "").startswith("text/plain")
        and "text/html" in request.headers.get("Accept", "")
    ):
        response = render(
            request,
            "loans/pawn/ticket_unavailable.html",
            {"loan_pk": pk, "reason": response.content.decode(response.charset)},
            status=409,
        )
        response["Cache-Control"] = "private, no-store"
    return response


@loans_workspace_required
def pawn_loan_ticket_pdf(request, pk):
    response = _loan_ticket_response(request, pk)
    if (
        request.GET.get("download") == "1"
        and response.get("Content-Type") == "application/pdf"
    ):
        response["Content-Disposition"] = response.get(
            "Content-Disposition", 'inline; filename="ticket.pdf"'
        ).replace("inline", "attachment", 1)
    return _ticket_browser_response(request, pk, response)


@loans_workspace_required
@never_cache
@require_GET
def pawn_loan_ticket_preview(request, pk):
    response = _loan_ticket_response(request, pk, preview=True)
    if response["Content-Type"] == "application/pdf":
        response["X-Rokkad-Preview"] = "true"
    return _ticket_browser_response(request, pk, response)


def _loan_ticket_response(request, pk, *, preview=False):
    issued = request.GET.get("issued")
    loans = PawnLoan.objects.filter(workspace=request.loans_workspace)
    if issued is None and not preview:
        loans = loans.select_for_update(of=("self",))
    loan = get_object_or_404(loans, pk=pk)
    if issued is not None:
        try:
            issue_pk = int(issued)
        except ValueError:
            issue_pk = 0
        issue = get_object_or_404(
            LoanDocumentIssue,
            pk=issue_pk,
            workspace=request.loans_workspace,
            source_type="PawnLoan",
            source_id=str(loan.pk),
            document_type="loan_ticket",
            issue_kind=LoanDocumentIssue.Kind.OFFICIAL,
        )
        return _issued_document_response(
            issue,
            SimpleNamespace(
                file_name=f"issued_pawn_ticket_{loan.pk}_{issue.pk}.pdf",
                verification_id=(issue.source_snapshot or {}).get("verification_id")
                or PawnLoanDocumentProjectionBuilder._verification(
                    loan, issue.source_fingerprint
                ),
            ),
        )
    try:
        if loan.state == "DRAFT":
            return HttpResponse(
                "Loan ticket is unavailable while the loan is an editable draft.",
                status=409,
                content_type="text/plain",
            )
        if loan.state == "CANCELLED" and not loan.approval_snapshots.exists():
            source = PawnLoanDocumentProjectionBuilder.current_state_ticket_source(loan)
            existing = LoanDocumentLayoutService.find_official_issue(
                workspace=request.loans_workspace,
                document_type="loan_ticket",
                source_type="PawnLoan",
                source_id=loan.pk,
                source_fingerprint=source,
            )
            if existing is None:
                return HttpResponse(
                    "No issued ticket is available for this cancelled loan.",
                    status=409,
                    content_type="text/plain",
                )
            return _issued_document_response(
                existing,
                SimpleNamespace(
                    file_name=f"original_pawn_ticket_{loan.pk}.pdf",
                    verification_id=PawnLoanDocumentProjectionBuilder._verification(
                        loan, source
                    ),
                ),
            )
        from apps.tenant_apps.loans.services.borrower_corrections import (
            borrower_document_fingerprint,
        )

        from apps.tenant_apps.loans.services.recorded_collections import recording_for
        from apps.tenant_apps.loans.services.document_issuance import (
            recorded_ticket_source,
            render_loan_ticket_preview,
        )

        approval = loan.approval_snapshots.order_by("-version").first()
        recorded = bool(recording_for(loan))
        if recorded and not preview:
            return _recorded_document_response(request, loan)
        source_type, source_id = "PawnLoan", loan.pk
        payload = None
        if recorded:
            source_type = "PawnLoanEvent"
            source_id, source_fingerprint = recorded_ticket_source(loan)
            payload = PawnLoanDocumentProjectionBuilder.recorded_contract(loan)
        elif approval:
            source_fingerprint = borrower_document_fingerprint(
                loan, approval.fingerprint
            )
        else:
            source_fingerprint = (
                PawnLoanDocumentProjectionBuilder.current_state_ticket_source(loan)
            )

        if preview or (
            request.GET.get("renderer") != "fixed"
            and request.GET.get("print_profile") != "legacy"
        ):
            existing = LoanDocumentLayoutService.find_official_issue(
                workspace=request.loans_workspace,
                document_type="loan_ticket",
                source_type=source_type,
                source_id=source_id,
                source_fingerprint=source_fingerprint,
            )
            if existing:
                if payload is not None:
                    return _issued_document_response(existing, payload)
                verification_source = (
                    f"approval:{approval.pk}:v{approval.version}:{source_fingerprint}"
                    if approval
                    else source_fingerprint
                )
                return _issued_document_response(
                    existing,
                    SimpleNamespace(
                        file_name=(
                            f"pawn_loan_ticket_{approval.payload['loan_number'] if approval else loan.loan_number}.pdf"
                        ),
                        verification_id=(existing.source_snapshot or {}).get(
                            "verification_id"
                        )
                        or PawnLoanDocumentProjectionBuilder._verification(
                            loan, verification_source
                        ),
                    ),
                )
        payload = payload or PawnLoanDocumentProjectionBuilder.loan_ticket(loan)
        if preview:
            pdf = render_loan_ticket_preview(
                loan=loan,
                payload=payload,
                actor=request.user,
                address_id=request.GET.get("address"),
                recorded=recorded,
            )
            response = HttpResponse(pdf, content_type="application/pdf")
            response["Content-Disposition"] = (
                f'inline; filename="preview-{payload.file_name}"'
            )
            return response
        response = _configurable_document_response(
            request,
            payload=payload,
            loan=loan,
            source_type="PawnLoan",
            source_id=loan.pk,
            source_fingerprint=source_fingerprint,
        )
        if response is not None:
            return response
        result = PawnLoanDocumentService.render_loan_ticket(loan)
    except DocumentAddressSelectionRequired as exc:
        return address_selection_response(request, exc, preview=preview)
    except (PawnLoanDocumentError, ValueError, ValidationError) as exc:
        return HttpResponse(str(exc), status=409, content_type="text/plain")
    return PawnLoanDocumentService.build_pdf_response(result)


@loans_workspace_required
def pawn_loan_kfs_schedule_pdf(request, pk):
    loan = _pawn_loan_for_workspace(request, pk)
    try:
        loan = get_object_or_404(
            PawnLoan.objects.select_for_update(of=("self",)),
            pk=loan.pk,
            workspace=request.loans_workspace,
        )
        from apps.tenant_apps.loans.services.borrower_corrections import (
            borrower_document_fingerprint,
        )
        from apps.tenant_apps.loans.services.recorded_collections import recording_for

        if recording_for(loan):
            return _recorded_document_response(request, loan, position=True)
        payload = PawnLoanDocumentProjectionBuilder.loan_kfs_schedule(loan)
        schedule = loan.repayment_schedules.order_by("-version").first()
        existing = LoanDocumentLayoutService.find_official_issue(
            workspace=request.loans_workspace,
            document_type=payload.document_type,
            source_type="RepaymentScheduleVersion",
            source_id=schedule.pk,
            source_fingerprint=borrower_document_fingerprint(
                loan, schedule.fingerprint
            ),
        )
        if existing:
            return _issued_document_response(existing, payload)
        result = PawnLoanDocumentService.render_loan_kfs_schedule(loan)
        render_result = SimpleNamespace(
            pdf=result.pdf,
            renderer_version="fixed-kfs-v1",
            payload_hash=hashlib.sha256(repr(payload).encode()).hexdigest(),
            layout_hash="",
            asset_hashes={},
        )
        issue = LoanDocumentLayoutService.issue(
            workspace=request.loans_workspace,
            document_type=payload.document_type,
            source_type="RepaymentScheduleVersion",
            source_id=schedule.pk,
            source_fingerprint=borrower_document_fingerprint(
                loan, schedule.fingerprint
            ),
            payload_schema_version=payload.schema_version,
            render_result=render_result,
            filename=payload.file_name,
            actor=request.user,
        )
        return _issued_document_response(issue, payload)
    except (PawnLoanDocumentError, ValueError, ValidationError) as exc:
        return HttpResponse(str(exc), status=409, content_type="text/plain")


def _recorded_document_response(request, loan, *, position=False):
    """Retain fixed recorded copies without passing through approval-based layouts."""
    from apps.tenant_apps.loans.services.document_issuance import (
        issue_recorded_document,
    )

    issue, payload = issue_recorded_document(
        workspace=request.loans_workspace,
        loan=loan,
        actor=request.user,
        position=position,
    )
    return _issued_document_response(issue, payload)


@loans_workspace_required
def pawn_repayment_receipt_pdf(request, pk, event_pk):
    event = get_object_or_404(
        PawnLoanEvent.objects.select_related(
            "loan",
            "loan__workspace",
            "loan__license",
            "loan__borrower",
            "reversed_by_event",
        ),
        pk=event_pk,
        loan_id=pk,
        loan__workspace=request.loans_workspace,
        event_kind=TransactionKind.REPAYMENT.value,
    )
    # Borrower corrections and issuance share the aggregate lock. Reload Party
    # facts after acquiring it so the new issue cannot bind a stale customer.
    from apps.tenant_apps.loans.services.borrower_corrections import (
        borrower_document_fingerprint,
    )

    event.loan = get_object_or_404(
        PawnLoan.objects.select_for_update(of=("self",)),
        pk=event.loan_id,
        workspace=request.loans_workspace,
    )
    payload = PawnLoanDocumentProjectionBuilder.repayment_receipt(event)
    response = _configurable_document_response(
        request,
        payload=payload,
        loan=event.loan,
        source_type="PawnLoanEvent",
        source_id=event.pk,
        source_fingerprint=borrower_document_fingerprint(
            event.loan, event.payload_fingerprint
        ),
    )
    if response is not None:
        return response
    return PawnLoanDocumentService.build_pdf_response(
        PawnLoanDocumentService.render_repayment_receipt(event)
    )


@loans_workspace_required
@require_GET
@transaction.atomic
def current_state_payment_receipt_pdf(request, pk, payment_pk):
    workspace = request.loans_workspace
    loan = get_object_or_404(
        PawnLoan.objects.select_for_update(of=("self",)),
        pk=pk,
        workspace=workspace,
    )
    payment = get_object_or_404(
        PawnLoanPayment, pk=payment_pk, loan=loan, workspace=workspace
    )
    payload = PawnLoanDocumentProjectionBuilder.current_state_payment_receipt(payment)
    try:
        result = issue_configurable_document(
            workspace=workspace,
            payload=payload,
            loan=loan,
            source_type="PawnLoanPayment",
            source_id=payment.pk,
            source_fingerprint=hashlib.sha256(
                payload.verification_id.encode()
            ).hexdigest(),
            actor=request.user,
            request=request,
            use_fixed_layout=True,
        )
    except (ValueError, ValidationError, DocumentLayoutServiceError) as exc:
        return HttpResponse(str(exc), status=409, content_type="text/plain")
    return _issued_document_response(result.issue, payload)


@loans_workspace_required
@require_GET
def pawn_form_h_pdf(request, release_pk):
    release = get_object_or_404(
        PawnLoanRelease.objects.select_related(
            "loan__license",
            "loan__license_revision",
            "loan__workspace",
            "loan_event",
            "reversal",
        ),
        pk=release_pk,
        workspace=request.loans_workspace,
    )
    if not release.can_print_form_h:
        raise Http404("Form H is available for completed full redemptions.")
    response = PawnLoanDocumentService.build_pdf_response(
        PawnLoanDocumentService.render_form_h(release)
    )
    response["Cache-Control"] = "private, no-store"
    return response


@loans_workspace_required
def pawn_release_memo_pdf(request, release_pk):
    from apps.tenant_apps.loans.selectors.recorded_settlements import restated_release

    release = get_object_or_404(
        PawnLoanRelease.objects.select_related(
            "workspace",
            "loan",
            "loan__license",
            "loan__borrower",
            "loan_event",
            "reversal",
        ).prefetch_related("items__collateral_item"),
        pk=release_pk,
        workspace=request.loans_workspace,
    )
    release = restated_release(release)
    payload = PawnLoanDocumentProjectionBuilder.release_memo(release)
    from apps.tenant_apps.loans.services.paper_handover import (
        release_document_fingerprint,
    )

    response = _configurable_document_response(
        request,
        payload=payload,
        loan=release.loan,
        source_type="PawnLoanRelease",
        source_id=release.pk,
        source_fingerprint=release_document_fingerprint(release),
        use_fixed_layout=any(
            (release.valuation_snapshot or {}).get(key)
            for key in (
                "borrower_handover",
                "agent_handover",
                "representative_handover",
                "assignment_handover",
                "ownership_handover",
            )
        ),
    )
    if response is not None:
        return response
    return PawnLoanDocumentService.build_pdf_response(
        PawnLoanDocumentService.render_payload(payload)
    )


@loans_workspace_required
def pawn_loan_auction_notice_pdf(request, auction_pk):
    auction = _pawn_auction_for_workspace(request, auction_pk)
    if (auction.current_state_sale or {}).get("imported_from_workbook"):
        return HttpResponse(
            "The original auction notice requires the matching database and private media.",
            status=409,
        )
    payload = PawnLoanDocumentProjectionBuilder.auction_notice(auction)
    response = _configurable_document_response(
        request,
        payload=payload,
        loan=auction.loan,
        source_type="PawnLoanAuctionNotice",
        source_id=auction.pk,
        source_fingerprint=hashlib.sha256(payload.verification_id.encode()).hexdigest(),
    )
    if response is not None:
        return response
    return PawnLoanDocumentService.build_pdf_response(
        PawnLoanDocumentService.render_auction_notice(auction)
    )


@loans_workspace_required
def pawn_loan_auction_recovery_pdf(request, auction_pk):
    auction = _pawn_auction_for_workspace(request, auction_pk)
    if (auction.current_state_sale or {}).get("imported_from_workbook"):
        return HttpResponse(
            "The original sale memo requires the matching database and private media.",
            status=409,
        )
    try:
        payload = PawnLoanDocumentProjectionBuilder.auction_recovery_memo(auction)
        response = _configurable_document_response(
            request,
            payload=payload,
            loan=auction.loan,
            source_type="PawnLoanAuction",
            source_id=auction.pk,
            source_fingerprint=PawnLoanDocumentProjectionBuilder.auction_recovery_source_fingerprint(
                auction
            ),
            use_fixed_layout=bool(auction.current_state_sale),
        )
        if response is not None:
            return response
        result = PawnLoanDocumentService.render_auction_recovery_memo(auction)
    except (PawnLoanDocumentError, ValueError) as exc:
        return HttpResponse(str(exc), status=409)
    return PawnLoanDocumentService.build_pdf_response(result)


@loans_workspace_required
def pawn_loan_renewal_pdf(request, renewal_pk):
    from apps.tenant_apps.loans.selectors.recorded_settlements import restated_renewal

    renewal = restated_renewal(_pawn_renewal_for_workspace(request, renewal_pk))
    payload = PawnLoanDocumentProjectionBuilder.renewal_memo(renewal)
    response = _configurable_document_response(
        request,
        payload=payload,
        loan=renewal.source_loan,
        source_type="PawnLoanRenewal",
        source_id=renewal.pk,
        source_fingerprint=PawnLoanDocumentProjectionBuilder.renewal_source_fingerprint(
            renewal
        ),
    )
    if response is not None:
        return response
    return PawnLoanDocumentService.build_pdf_response(
        PawnLoanDocumentService.render_renewal_memo(renewal)
    )


def _pawn_auction_for_workspace(request, pk):
    return get_object_or_404(
        PawnLoanAuction.objects.select_related(
            "loan",
            "loan__workspace",
            "loan__license",
            "loan__borrower",
            "loan_event",
        ).prefetch_related("items__collateral_item"),
        pk=pk,
        workspace=request.loans_workspace,
    )


def _pawn_renewal_for_workspace(request, pk):
    return get_object_or_404(
        PawnLoanRenewal.objects.select_related(
            "source_loan",
            "source_loan__workspace",
            "source_loan__license",
            "source_loan__borrower",
            "successor_loan",
            "settlement_event",
            "opening_event",
        ),
        pk=pk,
        workspace=request.loans_workspace,
    )
