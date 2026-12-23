"""Immutable projections used by every PawnLoan document renderer.

Projection builders and the first-issue ticket service read authorized sources.
Renderers receive typed values and never calculate loan-domain facts.
"""

from dataclasses import dataclass
from datetime import date
import hashlib
import json
from .display import collateral_description, display_date
from decimal import Decimal

from django.core.exceptions import ObjectDoesNotExist

from apps.tenant_apps.loans.domain import PawnLoanState, TransactionKind

TICKET_FIELD_KEYS = {
    "License proprietor": "license.proprietor_name",
    "License business name": "license.business_name",
    "License business address": "license.business_address",
    "Generated at": "document.generated_at",
    "License number": "license.number",
    "Customer name": "borrower.name",
    "Customer relationship": "borrower.relationship",
    "Customer address": "borrower.address",
    "Customer phone": "borrower.phone",
    "Customer contact block": "borrower.contact_block",
    "Approved collateral descriptions": "collateral.description_lines",
    "Approved net weight by metal": "collateral.net_weight_by_metal",
    "Approved appraisal total": "collateral.approved_appraisal_total",
    "Principal in words": "loan.principal_words",
    "Loan summary label": "loan.summary_label",
}
TICKET_MEDIA_KEYS = {
    "Customer profile photograph": "borrower.photo",
    "First approved collateral photograph": "collateral.first_approved_photo",
}


@dataclass(frozen=True)
class DocumentMedia:
    binding: str
    asset_key: str
    status: str
    optional: bool = False


class DocumentProjectionError(ValueError):
    """The source is not eligible for the requested document."""


@dataclass(frozen=True)
class DocumentSection:
    key: str
    heading: str
    rows: tuple[tuple[object, ...], ...]
    fixed_columns: tuple[int, ...] = ()

    @property
    def fixed_rows(self):
        if not self.fixed_columns:
            return self.rows
        return tuple(
            tuple(row[column] for column in self.fixed_columns) for row in self.rows
        )


@dataclass(frozen=True)
class DocumentField:
    key: str
    label: str
    value: object


@dataclass(frozen=True)
class DocumentPayload:
    schema_version: int
    document_type: str
    title: str
    file_name: str
    verification_id: str
    fields: tuple[DocumentField, ...]
    sections: tuple[DocumentSection, ...] = ()
    media: tuple[DocumentMedia, ...] = ()
    fixed_layout_exclusions: tuple[str, ...] = ()

    @property
    def details(self):
        """Fixed-renderer compatibility view over the typed field registry."""
        return tuple(
            (field.label, field.value)
            for field in self.fields
            if field.key not in self.fixed_layout_exclusions
        )


class PawnLoanDocumentProjectionBuilder:
    SCHEMA_VERSION = 1
    FIELD_KEYS = {
        "Original approval time (source claim)": "provenance.original_approval_time",
        "Agreement correction": "agreement.correction",
        "Original approval actor reference": "provenance.original_approval_actor",
        "Evidence imported at": "provenance.approval_evidence_imported_at",
        "Release batch": "release.batch_id",
        "Paid by": "release.paid_by",
        "Paper reference": "release.paper_reference",
        "Entry source": "release.entry_source",
        "Later handover confirmation": "release.handover_confirmation",
        "Collected by": "release.collector_name",
        "Collector relationship": "release.collector_relationship",
        "Collection authorization": "release.collection_authorization",
        "Workspace": "workspace.name",
        "Workspace source ID": "workspace.source_id",
        "Regulatory license": "license.display",
        "License source ID": "license.source_id",
        "License authority": "license.authority",
        "License validity": "license.validity",
        "Document": "document.name",
        "Document status": "document.status",
        "Loan source ID": "loan.source_id",
        "Approval source ID": "approval.source_id",
        "Approval version": "approval.version",
        "Approval fingerprint": "approval.fingerprint",
        "Official loan number": "loan.number",
        "Register": "loan.register",
        "Loan date": "loan.date",
        "Lifecycle state": "loan.lifecycle_state",
        "Principal": "loan.principal",
        "Monthly interest rate": "loan.monthly_interest_rate",
        "Interest basis": "loan.interest_basis",
        "Tenure": "loan.tenure",
        "Borrower": "borrower.display",
        "Borrower source ID": "borrower.source_id",
        "Borrower correction": "borrower.correction",
        "Collateral correction": "collateral.correction",
        "Repayment source ID": "repayment.source_id",
        "Payment received from": "repayment.paid_by",
        "Event fingerprint": "event.fingerprint",
        "Record basis": "record.basis",
        "Paper receipt reference": "repayment.paper_reference",
        "Receipt entered at": "repayment.recorded_at",
        "Effective date": "event.effective_date",
        "Amount received": "repayment.amount_received",
        "Fees": "amounts.fees",
        "Overdue interest": "amounts.overdue_interest",
        "Current interest": "amounts.current_interest",
        "Total interest": "amounts.total_interest",
        "Release source ID": "release.source_id",
        "Release number": "release.number",
        "Loan event ID": "loan.event_source_id",
        "Release type": "release.type",
        "Principal settled": "amounts.principal_settled",
        "Interest settled": "amounts.interest_settled",
        "Fees settled": "amounts.fees_settled",
        "Total settlement": "amounts.total_settlement",
        "Interest lost / concession": "amounts.interest_conceded",
        "Concession reason": "release.concession_reason",
        "Auction source ID": "auction.source_id",
        "Auction number": "auction.number",
        "Notice date": "auction.notice_date",
        "Scheduled auction date": "auction.scheduled_date",
        "Notice delivery job": "auction.notice_delivery_job",
        "Buyer": "auction.buyer",
        "Buyer reference": "auction.buyer_reference",
        "Principal recovered": "amounts.principal_recovered",
        "Interest recovered": "amounts.interest_recovered",
        "Fees recovered": "amounts.fees_recovered",
        "Total recovery": "amounts.total_recovery",
        "Gross proceeds": "amounts.gross_proceeds",
        "Sale costs": "amounts.sale_costs",
        "Surplus payable": "amounts.surplus",
        "Shortfall at sale": "amounts.auction_shortfall",
        "Signed sale reference": "auction.sale_reference",
        "Sale-cost evidence": "auction.sale_cost_reference",
        "Remitted by": "auction.paid_by",
        "Proceeds received on": "auction.received_on",
        "Remittance reference": "auction.remittance_reference",
        "Renewal source ID": "renewal.source_id",
        "Collection basis": "auction.collection_basis",
        "Paper coverage review": "auction.paper_coverage_review",
        "Renewal number": "renewal.number",
        "Renewal date": "renewal.date",
        "Mode": "renewal.mode",
        "Source loan": "renewal.source_loan",
        "Successor loan": "renewal.successor_loan",
        "Source principal settled": "renewal.source_principal_settled",
        "Principal paid": "renewal.principal_paid",
        "Top-up disbursed": "renewal.top_up_disbursed",
        "Gross new advance": "renewal.top_up_disbursed",
        "Successor principal": "renewal.successor_principal",
        "Successor advance interest": "renewal.successor_advance_interest",
        "Successor deducted fees": "renewal.successor_deducted_fees",
        "Net cash handoff": "renewal.net_cash_handoff",
        "Product": "contract.product",
        "Product version": "contract.product_version",
        "Repayment structure": "contract.repayment_structure",
        "Schedule fingerprint": "contract.schedule_fingerprint",
        "Maturity date": "contract.maturity_date",
        "Contractual interest": "contract.interest",
        "Total contractual repayment": "contract.total_repayment",
        "Advance interest deducted": "contract.advance_interest_deducted",
        "Document charge deducted": "contract.document_charge_deducted",
        "Paper proceeds after deductions": "contract.paper_proceeds",
        "Physical cash confirmation": "contract.physical_cash_confirmation",
        "Principal outstanding": "amounts.principal_outstanding",
        "Interest outstanding": "amounts.interest_outstanding",
        "Total due": "amounts.total_due",
    }
    SECTION_KEYS = {
        "Charged anniversary interest": "contract.repayment_schedule",
        "Collateral at paper closure": "release.collateral_returned",
        "Collateral": "collateral.items",
        "Collateral principal allocation": "repayment.principal_allocations",
        "Collateral returned": "release.collateral_returned",
        "Item principal settled": "release.principal_settled",
        "Collateral disposed": "auction.collateral_disposed",
        "Collateral movement": "renewal.collateral_movement",
        "Source item principal settled": "renewal.source_principal_settled",
        "Successor item principal opened": "renewal.successor_principal_opened",
        "Repayment schedule": "contract.repayment_schedule",
    }

    @classmethod
    def _collateral_correction_details(cls, loan):
        rows = list(
            loan.change_log.filter(event_kind="COLLATERAL_CORRECTED").order_by("pk")
        )
        text = "; ".join(
            f"Item #{row.metadata['collateral_correction']['item_id']}; audit #{row.pk}; {row.reason}"
            for row in rows
        )
        return (
            (("Collateral correction", text + "; original evidence retained"),)
            if rows
            else ()
        )

    @classmethod
    def loan_ticket(cls, loan):
        from apps.tenant_apps.loans.services.recorded_collections import recording_for

        if recording_for(loan):
            return cls.recorded_contract(loan)
        if loan.state == PawnLoanState.DRAFT.value:
            raise DocumentProjectionError(
                "Loan ticket is unavailable while the loan is an editable draft."
            )
        approval = loan.approval_snapshots.order_by("-version").first()
        if approval is None:
            if loan.state == PawnLoanState.CANCELLED.value:
                raise DocumentProjectionError(
                    "A cancelled loan cannot issue a new ticket."
                )
            from apps.tenant_apps.loans.models import PawnLoanCurrentBalance

            balance = PawnLoanCurrentBalance.objects.filter(
                loan=loan, source=PawnLoanCurrentBalance.Source.CURRENT_STATE
            ).first()
            if balance and loan.loan_number:
                return cls._current_state_ticket(loan)
            raise DocumentProjectionError(
                "Loan ticket is available only after the loan has an approval snapshot."
            )
        source = dict(approval.payload)
        historical = source.get("historical_approval")
        if (
            historical
            and hasattr(loan, "historical_import")
            and "collateral" not in source
        ):
            # Older approved-history admission freezes economics and source
            # claims rather than a prospective approval form. Project those
            # accepted facts without changing the immutable approval row.
            original = loan.historical_import.document.get("loan", {})
            references = loan.historical_import.references.get("items", {})
            if not original.get("collateral"):
                raise DocumentProjectionError(
                    "Imported approval is missing its retained original agreement."
                )
            source.update(
                loan_number=loan.loan_number,
                loan_date=original["disbursed_on"],
                borrower_id=loan.historical_import.references["mapping"]["borrower_id"],
                monthly_interest_rate=str(loan.monthly_interest_rate),
                tenure_months=original["tenure_months"],
                collateral=[
                    dict(
                        item_id=references[r["id"]],
                        description=r["description"],
                        metal=r["metal"],
                        net_weight=r["net_weight"],
                        purity_percentage=r["purity"],
                        latest_appraised_value=r["appraised_value"],
                    )
                    for r in original["collateral"]
                ],
            )
        from apps.tenant_apps.loans.services.borrower_corrections import (
            corrected_ticket_source,
            borrower_document_fingerprint,
        )

        source, borrower_correction = corrected_ticket_source(loan, source)
        from apps.tenant_apps.loans.services.agreement_corrections import (
            corrected_agreement_source,
        )

        source = corrected_agreement_source(loan, source)
        from apps.tenant_apps.loans.services.collateral_corrections import (
            corrected_collateral_source,
        )

        source["collateral"] = corrected_collateral_source(loan, source["collateral"])
        verification = cls._verification(
            loan,
            f"approval:{approval.pk}:v{approval.version}:{borrower_document_fingerprint(loan, approval.fingerprint)}",
        )
        details = cls._identity_rows(loan) + (
            ("Document", "Pawn loan ticket"),
            ("Loan source ID", f"PawnLoan:{loan.pk}"),
            ("Approval source ID", f"PawnLoanApprovalSnapshot:{approval.pk}"),
            ("Approval version", approval.version),
            ("Official loan number", source["loan_number"]),
            ("Loan date", source["loan_date"]),
            ("Lifecycle state", loan.get_state_display()),
            ("Principal", cls._money(source["principal_amount"])),
            ("Monthly interest rate", f"{source['monthly_interest_rate']}%"),
            ("Tenure", f"{source['tenure_months']} months"),
            ("Borrower", f"{loan.borrower.display_name} ({loan.borrower.party_code})"),
            ("Borrower source ID", f"Party:{source['borrower_id']}"),
            ("Approval fingerprint", approval.fingerprint),
        )
        if borrower_correction:
            details += (
                (
                    "Borrower correction",
                    f"Audit #{borrower_correction.pk}; {borrower_correction.reason}; original approval retained",
                ),
            )
        details += cls._collateral_correction_details(loan)
        corrected_status = ""
        if (
            getattr(loan, "disbursal_snapshot_id", None)
            and loan.disbursal_snapshot.basis == "CORRECTED"
        ):
            correction = loan.disbursal_snapshot.evidence["agreement_correction"]
            corrected_status = (
                f"Corrected agreement revision {correction['revision']}; source {correction['reference']}; "
                f"reason {correction['reason']}; genuine original approval retained; no new payout"
            )
            if not historical:
                details += (("Document status", corrected_status),)
        if historical:
            details += (
                (
                    "Document status",
                    "Imported source agreement; this copy does not attest to a new retrospective lending approval"
                    + ("; " + corrected_status if corrected_status else ""),
                ),
                (
                    "Original approval time (source claim)",
                    historical.get("at") or "Unknown",
                ),
                (
                    "Original approval actor reference",
                    historical.get("actor") or "Unknown",
                ),
                ("Evidence imported at", approval.approved_at.isoformat()),
            )
        rows = [
            (
                "Item ID",
                "Description",
                "Metal",
                "Net weight",
                "Purity",
                "Appraisal",
                "Custody",
            )
        ]
        rows.extend(
            (
                str(item["item_id"]),
                collateral_description(item),
                item["metal"].title(),
                item["net_weight"] if item["net_weight"] is not None else "Unknown",
                (
                    f"{item['purity_percentage']}%"
                    if item["purity_percentage"] is not None
                    else "Unknown"
                ),
                (
                    cls._money(item["latest_appraised_value"])
                    if item["latest_appraised_value"] is not None
                    else "—"
                ),
                "At approval",
            )
            for item in source["collateral"]
        )
        return cls._payload(
            "loan_ticket",
            "Pawn Loan Ticket",
            f"pawn_loan_ticket_{source['loan_number']}.pdf",
            verification,
            details,
            (("Collateral", rows),),
        )

    @staticmethod
    def current_state_ticket_source(loan):
        source = f"current-state-ticket:{loan.pk}"
        fields = (
            "borrower_id",
            "loan_number",
            "loan_date",
            "principal_amount",
            "monthly_interest_rate",
            "tenure_months",
            "collateral",
        )
        corrections = (
            loan.change_log.filter(
                event_kind="CURRENT_STATE_CORRECTED",
                metadata__profile__in=(
                    "current-state-loan-edit/1",
                    "current-state-position-correction/1",
                    "current-state-collateral-correction/1",
                ),
            )
            .order_by("-pk")
            .values_list("pk", "metadata")
        )
        for pk, metadata in corrections:
            before, after = metadata["before"], metadata["after"]
            changed = (
                before != after
                if metadata["profile"] == "current-state-collateral-correction/1"
                else any(before.get(field) != after.get(field) for field in fields)
            )
            if changed:
                return f"{source}:correction:{pk}"
        return source

    @classmethod
    def _current_state_ticket(cls, loan):
        source = cls.current_state_ticket_source(loan)
        details = cls._identity_rows(loan) + (
            ("Document", "Current loan record"),
            ("Record basis", "Current-state loan"),
            ("Loan source ID", f"PawnLoan:{loan.pk}"),
            ("Borrower source ID", f"Party:{loan.borrower_id}"),
            ("Official loan number", loan.loan_number),
            ("Register", loan.series.pawn_display_name),
            ("Loan date", loan.loan_date),
            ("Borrower", f"{loan.borrower.display_name} ({loan.borrower.party_code})"),
            ("Principal", cls._money(loan.principal_amount)),
            ("Monthly interest rate", f"{loan.monthly_interest_rate}%"),
            ("Tenure", f"{loan.tenure_months} months"),
        )
        basis = (loan.agreed_interest_terms or {}).get("interest_basis")
        if basis:
            details += (
                (
                    "Interest basis",
                    (
                        "Original principal until repaid"
                        if basis == "ORIGINAL"
                        else "Outstanding principal at period start"
                    ),
                ),
            )
        rows = [
            (
                "Item ID",
                "Description",
                "Metal",
                "Net weight",
                "Purity",
                "Appraisal",
                "Custody",
            )
        ]
        rows.extend(
            (
                str(item.pk),
                collateral_description(
                    {"description": item.description, "quantity": item.quantity}
                ),
                item.get_metal_display(),
                item.net_weight if item.net_weight is not None else "Unknown",
                (
                    f"{item.purity_percentage}%"
                    if item.purity_percentage is not None
                    else "Unknown"
                ),
                (
                    cls._money(item.latest_appraised_value)
                    if item.latest_appraised_value is not None
                    else "—"
                ),
                item.get_custody_state_display(),
            )
            for item in loan.collateral_items.order_by("pk")
        )
        return cls._payload(
            "loan_ticket",
            "Pawn Loan Ticket · Current Record",
            f"pawn_loan_ticket_{loan.loan_number}.pdf",
            cls._verification(loan, source),
            details,
            (("Collateral", rows),),
            fixed_layout_exclusions=(
                ("loan.register",) if loan.sequence_number is None else ()
            ),
            fixed_section_columns={"collateral.items": (1, 2, 3, 4, 6)},
        )

    @classmethod
    def loan_kfs_schedule(cls, loan):
        from apps.tenant_apps.loans.services.recorded_collections import recording_for

        if recording_for(loan):
            return cls.recorded_contract(loan, position=True)
        schedule = loan.repayment_schedules.order_by("-version").first()
        if schedule is None:
            raise DocumentProjectionError(
                "A key-facts schedule requires a persisted repayment schedule."
            )
        product_version = loan.product_version
        from apps.tenant_apps.loans.services.borrower_corrections import (
            borrower_document_fingerprint,
        )

        verification = cls._verification(
            loan,
            f"schedule:{schedule.pk}:{borrower_document_fingerprint(loan, schedule.fingerprint)}",
        )
        total = (
            schedule.principal
            + schedule.contractual_interest
            + schedule.rounding_adjustment
        )
        details = cls._identity_rows(loan) + (
            ("Document", "Key facts and repayment schedule"),
            ("Official loan number", loan.loan_number),
            ("Borrower", f"{loan.borrower.display_name} ({loan.borrower.party_code})"),
            ("Product", product_version.product.name),
            (
                "Product version",
                f"{product_version.product.code} v{product_version.version}",
            ),
            ("Repayment structure", product_version.get_repayment_structure_display()),
            ("Principal", cls._money(schedule.principal)),
            ("Contractual interest", cls._money(schedule.contractual_interest)),
            ("Total contractual repayment", cls._money(total)),
            ("Maturity date", schedule.maturity_date),
            ("Schedule fingerprint", schedule.fingerprint),
        )
        correction = (
            loan.change_log.filter(event_kind="BORROWER_CORRECTED")
            .order_by("pk")
            .last()
        )
        if correction:
            details += (
                (
                    "Borrower correction",
                    f"Audit #{correction.pk}; {correction.reason}; original schedule retained",
                ),
            )
        rows = [
            (
                "Sequence",
                "Due date",
                "Opening principal",
                "Principal due",
                "Interest due",
                "Closing principal",
            )
        ]
        rows.extend(
            (
                row.sequence,
                row.due_date,
                cls._money(row.opening_principal),
                cls._money(row.principal_due),
                cls._money(row.interest_due),
                cls._money(row.closing_principal),
            )
            for row in schedule.obligations.order_by("sequence")
        )
        return cls._payload(
            "loan_kfs_schedule",
            "Key Facts and Repayment Schedule",
            f"pawn_loan_kfs_{loan.loan_number}.pdf",
            verification,
            details,
            (("Repayment schedule", rows),),
        )

    @classmethod
    def recorded_position_fingerprint(cls, loan, day):
        from apps.tenant_apps.loans.selectors.transaction_completeness import (
            transaction_fingerprint,
            transaction_completeness,
        )

        material = dict(
            financial=transaction_fingerprint(loan),
            date=day.isoformat(),
            coverage=transaction_completeness(loan, day).evidence(),
        )
        return hashlib.sha256(json.dumps(material, sort_keys=True).encode()).hexdigest()

    @classmethod
    def recorded_contract(cls, loan, *, position=False, as_of_date=None):
        from django.utils import timezone
        from apps.tenant_apps.loans.services.recorded_collections import (
            recording_for,
            collection_state,
            collection_balance,
        )
        from apps.tenant_apps.loans.selectors.transaction_completeness import (
            transaction_completeness,
        )

        recording = recording_for(loan)
        origin = (
            loan.loan_events.filter(
                event_kind__in=("DISBURSAL", "RENEWAL_OPENING"),
                reversed_by_event__isnull=True,
            )
            .order_by("-pk")
            .first()
        )
        if not recording or not origin:
            raise DocumentProjectionError(
                "A recorded contract requires its original financial source."
            )
        terms, day = dict(recording["terms"]), as_of_date or timezone.localdate()
        from apps.tenant_apps.loans.services.collateral_corrections import (
            corrected_collateral_source,
            collateral_document_fingerprint,
        )

        terms["collateral"] = corrected_collateral_source(loan, terms["collateral"])
        identity = (
            cls.recorded_position_fingerprint(loan, day)
            if position
            else origin.payload_fingerprint
        )
        identity = collateral_document_fingerprint(loan, identity)
        status = f"Recorded from paper; source {recording['source_reference']}; entered {origin.created_at.isoformat()}; generated {timezone.now().isoformat()}; original digital approval absent"
        borrower_correction = (
            loan.change_log.filter(event_kind="BORROWER_CORRECTED")
            .order_by("pk")
            .last()
        )
        if borrower_correction:
            evidence = borrower_correction.metadata["borrower_correction"]
            identity += f":borrower-correction:{borrower_correction.pk}"
            status += f"; borrower corrected; audit #{borrower_correction.pk}; checked source {evidence['reference']}; reason {borrower_correction.reason}"
        if recording.get("origination_correction"):
            correction = recording["origination_correction"]
            status += f"; actual-paper origination correction; reversed digital attempts retained; reason {correction['reason']}"
        if recording.get("contract_correction"):
            correction = recording["contract_correction"]
            status += f"; corrected contract; previous event #{correction['source_event_id']}; checked source {correction['reference']}; reason {correction['reason']}"
        details = cls._identity_rows(loan) + (
            (
                "Document",
                (
                    "Recorded paper contract and current interest position"
                    if position
                    else "Recorded paper loan contract"
                ),
            ),
            ("Document status", status),
            ("Loan source ID", f"PawnLoan:{loan.pk}"),
            ("Loan event ID", f"PawnLoanEvent:{origin.pk}"),
            ("Event fingerprint", origin.payload_fingerprint),
            ("Official loan number", terms["loan_number"]),
            ("Loan date", recording["occurred_on"]),
            ("Borrower", f"{loan.borrower.display_name} ({loan.borrower.party_code})"),
            ("Principal", cls._money(terms["principal_amount"])),
            ("Monthly interest rate", f"{terms['monthly_interest_rate']}%"),
            ("Tenure", f"{terms['tenure_months']} months"),
        )
        funding = recording.get("funding", {})
        cash = recording.get("cash_evidence", {})
        charge = funding.get("document_charge", cash.get("new_document_charge", "0"))
        confirmation = (
            "Unspecified; proceeds may have settled another paper loan"
            if funding.get("basis") == "PROCEEDS"
            else (
                f"Net received {cash['cash_received']}; net paid {cash['cash_paid']}"
                if cash
                else "Cash payout recorded from paper"
            )
        )
        details += (
            ("Advance interest deducted", cls._money(recording["advance_interest"])),
            ("Document charge deducted", cls._money(charge)),
            (
                "Paper proceeds after deductions",
                cls._money(
                    Decimal(terms["principal_amount"])
                    - Decimal(recording["advance_interest"])
                    - Decimal(charge)
                ),
            ),
            ("Physical cash confirmation", confirmation),
        )
        rows = [
            (
                "Item ID",
                "Description",
                "Metal",
                "Net weight",
                "Purity",
                "Original appraisal",
            )
        ]
        details += cls._collateral_correction_details(loan)
        rows.extend(
            (
                row["item_id"],
                collateral_description(row),
                row["metal"],
                row["net_weight"],
                row["purity_percentage"],
                "Not recorded",
            )
            for row in terms["collateral"]
        )
        sections = [("Collateral", rows)]
        if position:
            balance = collection_balance(loan, day)
            coverage = transaction_completeness(loan, day)
            status += f"; transaction coverage {coverage.status}; paper checked through {coverage.through_date}"
            details = tuple(
                (label, status if label == "Document status" else value)
                for label, value in details
            )
            details += (
                ("Effective date", day),
                ("Principal paid", cls._money(balance.principal_paid)),
                ("Principal outstanding", cls._money(balance.principal_outstanding)),
                ("Interest outstanding", cls._money(balance.interest_outstanding)),
                ("Total due", cls._money(balance.total_due)),
            )
            months = collection_state(loan, day)["months"]
            charges = [
                (
                    "Anniversary",
                    "Principal charged",
                    "Full-month interest",
                    "First-month credit",
                )
            ]
            charges.extend(
                (
                    row["start"],
                    cls._money(row["principal"]),
                    cls._money(row["interest"]),
                    cls._money(recording["advance_interest"]) if index == 0 else "0",
                )
                for index, row in enumerate(months)
            )
            sections.append(("Charged anniversary interest", charges))
        return cls._payload(
            "loan_kfs_schedule" if position else "loan_ticket",
            (
                "Recorded Paper Contract and Interest Position"
                if position
                else "Recorded Paper Loan Contract"
            ),
            f"paper_{'position' if position else 'contract'}_{loan.loan_number}.pdf",
            cls._verification(loan, f"recorded:{identity}"),
            details,
            sections,
        )

    @classmethod
    def repayment_receipt(cls, event):
        if event.event_kind != TransactionKind.REPAYMENT.value:
            raise DocumentProjectionError(
                "A repayment receipt requires a repayment event."
            )
        loan = event.loan
        values = event.payload.get("values") or {}
        repayment = event.payload.get("repayment") or {}
        reversed_by = cls._related_or_none(event, "reversed_by_event")
        recording = repayment.get("recording")
        status = f"Reversed by event {reversed_by.pk}" if reversed_by else "Recorded"
        if recording:
            status += " from paper; allocation calculated from agreed terms"
        correction = event.payload.get("history_correction")
        if correction:
            status += (
                f"; historical correction recorded {event.created_at.isoformat()}; "
                f"{correction.get('description', 'Revised historical evidence')}; source event {correction.get('source_event_id') or 'missing receipt'}; "
                "not a new cash collection"
            )
        agreement = event.payload.get("agreement_correction")
        if agreement:
            status += (
                f"; agreement correction recorded {event.created_at.isoformat()}; "
                f"retained receipt event {agreement['source_event_id']}; {agreement['reason']}; not a new cash collection"
            )
        source = f"repayment:{event.pk}:{event.payload_fingerprint}"
        from apps.tenant_apps.loans.services.collateral_corrections import (
            collateral_document_fingerprint,
        )

        source = collateral_document_fingerprint(loan, source)
        borrower_correction = (
            loan.change_log.filter(event_kind="BORROWER_CORRECTED")
            .order_by("pk")
            .last()
        )
        if borrower_correction:
            status += f"; borrower corrected; audit #{borrower_correction.pk}; payment facts unchanged"
            source += f":borrower-correction:{borrower_correction.pk}"
        verification = cls._verification(loan, source)
        details = cls._identity_rows(loan) + (
            ("Document", "Repayment receipt"),
            ("Repayment source ID", f"PawnLoanEvent:{event.pk}"),
            ("Document status", status),
            ("Event fingerprint", event.payload_fingerprint),
            ("Effective date", event.effective_date),
            ("Official loan number", loan.loan_number),
            ("Borrower", f"{loan.borrower.display_name} ({loan.borrower.party_code})"),
            ("Amount received", cls._money(repayment.get("amount_received"))),
            ("Fees", cls._money(values.get("fees"))),
            ("Overdue interest", cls._money(values.get("overdue_interest"))),
            ("Current interest", cls._money(values.get("current_interest"))),
            ("Total interest", cls._money(values.get("interest"))),
            ("Principal", cls._money(values.get("principal"))),
        )
        if recording:
            details += (
                ("Paper receipt reference", recording["receipt_reference"]),
                ("Receipt entered at", event.created_at),
            )
        manager = cls._related_or_none(event, "repayment_allocation_lines")
        sections = ()
        if manager is not None:
            lines = manager.select_related("collateral_item").order_by(
                "allocation_order"
            )
            rows = [("Item", "Description", "Rate", "Before", "Principal", "After")]
            rows.extend(
                (
                    line.collateral_item_id,
                    line.collateral_item.description,
                    f"{line.monthly_interest_rate}%",
                    cls._money(line.balance_before),
                    cls._money(line.principal_applied),
                    cls._money(line.balance_after),
                )
                for line in lines
            )
            if len(rows) > 1:
                sections = (("Collateral principal allocation", rows),)
        return cls._payload(
            "repayment_receipt",
            "Pawn Loan Repayment Receipt",
            f"pawn_repayment_{loan.loan_number}_{event.pk}.pdf",
            verification,
            details,
            sections,
        )

    @classmethod
    def current_state_payment_receipt(cls, payment):
        loan = payment.loan
        voided = payment.status == "VOID"
        fields = cls._identity_rows(loan) + (
            ("Document status", "VOID — payment reversed" if voided else "Recorded"),
            ("Repayment source ID", str(payment.public_id)),
            ("Effective date", payment.payment_date),
            ("Register", f"{loan.series.name} ({loan.series.code})"),
            ("Official loan number", loan.loan_number),
            ("Borrower", f"{loan.borrower.display_name} ({loan.borrower.party_code})"),
            ("Payment received from", payment.paid_by or "Unrecorded"),
            ("Amount received", cls._money(payment.total_paid)),
            ("Principal", cls._money(payment.principal_paid)),
            ("Total interest", cls._money(payment.interest_paid)),
            ("Fees", cls._money(payment.fees_paid)),
        )
        return cls._payload(
            "repayment_receipt",
            (
                "VOID — Pawn Loan Repayment Receipt"
                if voided
                else "Pawn Loan Repayment Receipt"
            ),
            f"pawn_payment_{payment.public_id}{'_void' if voided else ''}.pdf",
            cls._verification(loan, f"payment:{payment.public_id}:{payment.status}"),
            fields,
        )

    @classmethod
    def release_memo(cls, release):
        from apps.tenant_apps.loans.selectors.recorded_settlements import (
            restated_release,
            correction_label,
        )

        release = restated_release(release)
        loan, event = release.loan, release.loan_event
        release_facts = getattr(release, "valuation_snapshot", None) or {}
        borrower_handover = release_facts.get("borrower_handover")
        agent_handover = release_facts.get("agent_handover")
        representative = release_facts.get("representative_handover")
        assignment = release_facts.get("assignment_handover")
        ownership = release_facts.get("ownership_handover")
        paper = (
            (getattr(event, "payload", {}) or {})
            .get("release", {})
            .get("paper_closure", {})
        )
        recorded_status = (
            f"Recorded from paper; source {paper.get('paper_reference', '')}; entered {event.created_at.isoformat()}"
            if paper.get("profile") == "recorded-history-closure/1"
            else "Completed"
        )
        recorded_status = correction_label(event) or recorded_status
        concession = (
            (getattr(event, "payload", {}) or {})
            .get("values", {})
            .get("interest_concession", "0")
        )
        interest_display = cls._money(release.interest_amount)
        if Decimal(str(concession)):
            # This existing mandatory binding also reaches previously published layouts.
            interest_display += (
                f" collected; {cls._money(concession)} forgone: "
                + event.payload["release"]["interest_concession_reason"]
            )
        reversal = cls._related_or_none(release, "reversal")
        from apps.tenant_apps.loans.services.mistaken_closures import correction_for

        mistaken_closure = correction_for(release)
        from apps.tenant_apps.loans.services.paper_handover import (
            release_document_fingerprint,
        )

        verification = cls._verification(
            loan,
            f"release:{release.pk}:{release.release_number}:{release_document_fingerprint(release)}",
        )
        details = cls._identity_rows(loan) + (
            ("Document", "Release memo"),
            ("Release source ID", f"PawnLoanRelease:{release.pk}"),
            (
                "Document status",
                (
                    f"Reversed by release reversal {reversal.pk}"
                    if reversal
                    else recorded_status
                ),
            ),
            (
                "Release number",
                release.release_number
                + (
                    " (system recording number; no original paper number)"
                    if paper.get("number_basis") == "SYSTEM_ASSIGNED"
                    else ""
                ),
            ),
            ("Official loan number", loan.loan_number),
            ("Effective date", release.effective_date),
            ("Release type", "Full" if release.is_full_release else "Partial"),
            ("Borrower", f"{loan.borrower.display_name} ({loan.borrower.party_code})"),
            ("Principal settled", cls._money(release.principal_amount)),
            ("Interest settled", interest_display),
            ("Fees settled", cls._money(release.fee_amount)),
            ("Total settlement", cls._money(release.settlement_amount)),
        )
        if event is not None:
            details += (
                ("Loan event ID", f"PawnLoanEvent:{event.pk}"),
                ("Event fingerprint", event.payload_fingerprint),
            )
        else:
            details += (("Record basis", "Current accepted rows"),)
        if mistaken_closure:
            details += (
                (
                    "Mistaken closure corrected",
                    "No settlement money received; collateral never left custody. "
                    + mistaken_closure["reference"]
                    + "; "
                    + mistaken_closure["reason"],
                ),
            )
        batch_line = cls._related_or_none(release, "batch_line")
        if borrower_handover and batch_line is None:
            details += (
                (
                    "Collected by",
                    f"{borrower_handover['name']} ({borrower_handover['party_code']})",
                ),
                ("Collector relationship", "Borrower"),
            )
            lost_ticket_reference = borrower_handover.get(
                "lost_ticket_declaration_reference"
            )
            if lost_ticket_reference:
                authorization = (
                    f"Signed lost-ticket declaration {lost_ticket_reference}"
                )
                security_reference = borrower_handover.get(
                    "lost_ticket_security_reference"
                )
                if security_reference:
                    authorization += f"\nSecurity reference {security_reference}"
            else:
                authorization = "Borrower identity and pawn ticket checked by staff"
            details += (("Collection authorization", authorization),)
        elif agent_handover and batch_line is None:
            details += (
                ("Collected by", agent_handover["name"]),
                ("Collector relationship", "Agent of the borrower"),
                (
                    "Collection authorization",
                    f"Signed agent declaration {agent_handover['declaration_reference']}",
                ),
            )
        elif representative and batch_line is None:
            if order := representative.get("court_order_reference"):
                authority = f"Civil court order {order}"
            else:
                authority = (
                    f"Declaration {representative['declaration_reference']}\n"
                    f"Indemnity bond {representative['bond_reference']}"
                )
            details += (
                ("Collected by", representative["name"]),
                ("Collector relationship", "Legal representative of deceased borrower"),
                ("Collection authorization", authority),
            )
        elif assignment and batch_line is None:
            authority = f"Assignment notice {assignment['assignment_notice_reference']}"
            if confirmation := assignment.get("borrower_confirmation_reference"):
                authority += f"\nBorrower confirmation {confirmation}"
            else:
                authority += (
                    f"\nRegistered post {assignment['registered_post_reference']}, "
                    f"posted {assignment['posted_on']}, expected delivery {assignment['expected_delivery_on']}"
                )
            details += (
                ("Collected by", assignment["name"]),
                ("Collector relationship", "Assignee of the borrower"),
                ("Collection authorization", authority),
            )
        elif ownership and batch_line is None:
            notices = (ownership["borrower_notice"], *ownership["claimant_notices"])
            latest_delivery = max(notice["expected_delivery_on"] for notice in notices)
            details += (
                ("Collected by", ownership["name"]),
                ("Collector relationship", "Ownership claimant"),
                (
                    "Collection authorization",
                    f"Declaration {ownership['declaration_reference']}. "
                    f"Registered-post notices: {len(notices)}. Latest expected delivery: {latest_delivery}.",
                ),
            )
        if paper.get("profile") == "recorded-history-closure/1":
            details += (
                ("Paper reference", paper["paper_reference"]),
                ("Collected by", paper["collector_name"]),
                (
                    "Entry source",
                    "Recorded paper history; actual return date retained, original operator and time unknown",
                ),
            )
            if paper.get("closure_basis") == "PAPER_SETTLEMENT":
                details = tuple(
                    (
                        label,
                        (
                            "Not confirmed by paper record"
                            if label == "Collected by"
                            else (
                                "Paper settlement; physical cash and customer handover unspecified"
                                if label == "Entry source"
                                else value
                            )
                        ),
                    )
                    for label, value in details
                )
            elif batch_line is None and "paid_by" in paper:
                details += (
                    ("Paid by", paper["paid_by"]),
                    (
                        "Collector relationship",
                        (
                            "Borrower"
                            if paper["collector_is_borrower"]
                            else paper["relationship"]
                        ),
                    ),
                    (
                        "Collection authorization",
                        paper["authorization_note"]
                        or "Borrower receipt attested from paper record",
                    ),
                )
        if Decimal(str(concession)):
            details += (
                ("Interest lost / concession", cls._money(concession)),
                (
                    "Concession reason",
                    event.payload["release"]["interest_concession_reason"],
                ),
            )
        if batch_line is not None:
            unspecified = paper.get("closure_basis") == "PAPER_SETTLEMENT"
            details += (
                ("Release batch", batch_line.batch_id),
                (
                    "Paid by",
                    (
                        "Not established"
                        if unspecified
                        else batch_line.paid_by
                        or batch_line.batch.paid_by
                        or "Not recorded"
                    ),
                ),
                (
                    "Collected by",
                    (
                        "Not confirmed by paper record"
                        if unspecified
                        else batch_line.collector_name
                    ),
                ),
                (
                    "Collector relationship",
                    (
                        "Not established"
                        if unspecified
                        else (
                            "Borrower"
                            if batch_line.collector_is_borrower
                            else batch_line.relationship
                        )
                    ),
                ),
                (
                    "Collection authorization",
                    (
                        "Not established"
                        if unspecified
                        else batch_line.authorization_note
                        or (
                            "Borrower receipt attested from paper record"
                            if batch_line.batch.mode == "PAPER"
                            else "Borrower verified; items ready for handover"
                        )
                    ),
                ),
            )
            if batch_line.batch.mode == "PAPER":
                details += (
                    ("Paper reference", batch_line.paper_reference or "Not supplied"),
                    (
                        "Entry source",
                        (
                            "Paper settlement; physical cash and customer handover unspecified"
                            if unspecified
                            else "Paper closure; return date attested, exact time unknown"
                        ),
                    ),
                )
        item_rows = [("Item ID", "Description", "Value at release", "Returned at")]
        for item in release.items.all():
            snapshot = item.valuation_snapshot or {}
            item_rows.append(
                (
                    str(item.collateral_item_id),
                    item.collateral_item.description,
                    (
                        "Not recorded"
                        if snapshot.get("valuation_amount") is None
                        and (
                            release_facts.get("profile") == "current-state-release/1"
                            or paper.get("profile") == "recorded-history-closure/1"
                        )
                        else cls._money(snapshot.get("valuation_amount"))
                    ),
                    (
                        display_date(item.returned_at)
                        if item.returned_at
                        else release.effective_date.strftime("%d/%m/%Y")
                        + " (time unknown; paper record)"
                    ),
                )
            )
        if paper.get("closure_basis") == "PAPER_SETTLEMENT":
            item_rows = [item_rows[0]] + [
                tuple(row[:3]) + ("Customer handover unconfirmed",)
                for row in item_rows[1:]
            ]
            from apps.tenant_apps.loans.services.paper_handover import confirmation_for

            handover = confirmation_for(release)
            if handover:
                facts = handover["facts"]
                details += (
                    (
                        "Later handover confirmation",
                        f"{facts['date']}; recipient {facts['recipient']}; source {facts['reference']}",
                    ),
                )
                item_rows = [item_rows[0]] + [
                    tuple(row[:3])
                    + (
                        facts["date"]
                        + " (confirmed later; original return time unknown)",
                    )
                    for row in item_rows[1:]
                ]
        if mistaken_closure:
            item_rows = [item_rows[0]] + [
                tuple(row[:3])
                + ("Prior return assertion corrected; item never left custody",)
                for row in item_rows[1:]
            ]
        sections = [
            (
                (
                    "Collateral in corrected closure"
                    if mistaken_closure
                    else (
                        "Collateral at paper closure"
                        if paper.get("closure_basis") == "PAPER_SETTLEMENT"
                        else "Collateral returned"
                    )
                ),
                item_rows,
            )
        ]
        manager = cls._related_or_none(event, "principal_closing_lines")
        if manager is not None:
            rows = [("Item", "Description", "Rate", "Before", "Settled", "After")]
            rows.extend(
                (
                    line.collateral_item_id,
                    line.collateral_item.description,
                    f"{line.monthly_interest_rate}%",
                    cls._money(line.balance_before),
                    cls._money(line.principal_settled),
                    cls._money(line.balance_after),
                )
                for line in manager.select_related("collateral_item").order_by(
                    "allocation_order"
                )
            )
            if len(rows) > 1:
                sections.append(("Item principal settled", rows))
        return cls._payload(
            "release_memo",
            "Pawn Loan Release Memo",
            f"pawn_release_{release.release_number}.pdf",
            verification,
            details,
            sections,
        )

    @classmethod
    def auction_notice(cls, auction):
        loan = auction.loan
        reversal = cls._related_or_none(auction, "reversal")
        verification = cls._verification(
            loan, f"auction-notice:{auction.pk}:{auction.auction_number}"
        )
        details = cls._identity_rows(loan) + (
            ("Document", "Pawn loan auction notice"),
            ("Auction source ID", f"PawnLoanAuction:{auction.pk}"),
            ("Auction number", auction.auction_number),
            (
                "Document status",
                (
                    f"Recovery reversed by {reversal.pk}"
                    if reversal
                    else auction.get_state_display()
                ),
            ),
            ("Official loan number", loan.loan_number),
            ("Borrower", f"{loan.borrower.display_name} ({loan.borrower.party_code})"),
            ("Notice date", auction.notice_date),
            ("Scheduled auction date", auction.scheduled_date),
            (
                "Notice delivery job",
                getattr(
                    getattr(auction, "notice", None),
                    "notification_job_id",
                    "Not requested",
                ),
            ),
        )
        return cls._payload(
            "auction_notice",
            "Pawn Loan Auction Notice",
            f"pawn_auction_notice_{auction.auction_number}.pdf",
            verification,
            details,
        )

    @classmethod
    def auction_recovery_memo(cls, auction):
        sale = getattr(auction, "current_state_sale", None)
        if not auction.loan_event_id and not sale:
            raise DocumentProjectionError(
                "Auction recovery memo is available only after completion."
            )
        loan, event = auction.loan, auction.loan_event
        fingerprint = cls.auction_recovery_source_fingerprint(auction)
        reversal = cls._related_or_none(auction, "reversal")
        verification = cls._verification(
            loan, f"auction-recovery:{auction.pk}:{fingerprint}"
        )
        details = cls._identity_rows(loan) + (
            ("Document", "Pawn loan auction recovery memo"),
            ("Auction source ID", f"PawnLoanAuction:{auction.pk}"),
            ("Auction number", auction.auction_number),
            (
                "Document status",
                (
                    f"Reversed by auction reversal {reversal.pk}"
                    if reversal
                    else "Completed"
                ),
            ),
            (
                "Effective date",
                (
                    date.fromisoformat(sale["effective_date"])
                    if sale
                    else event.effective_date
                ),
            ),
            ("Buyer", auction.buyer_name),
            ("Buyer reference", auction.buyer_reference or "Not recorded"),
            ("Principal recovered", cls._money(auction.principal_amount)),
            ("Interest recovered", cls._money(auction.interest_amount)),
            ("Fees recovered", cls._money(auction.fee_amount)),
            ("Total recovery", cls._money(auction.recovery_amount)),
        )
        if sale:
            details += (
                ("Gross proceeds", cls._money(Decimal(sale["gross_proceeds"]))),
                ("Sale costs", cls._money(Decimal(sale["sale_costs"]))),
                ("Surplus payable", cls._money(Decimal(sale["surplus"]))),
                ("Signed sale reference", sale["sale_reference"]),
                ("Sale-cost evidence", sale["sale_cost_reference"] or "No sale costs"),
                ("Remitted by", sale["paid_by"] or "Pending at sale recording"),
            )
            if receipt := sale.get("receipt_at_sale_entry"):
                details += (
                    (
                        "Proceeds received on",
                        date.fromisoformat(receipt["received_on"]),
                    ),
                    ("Remittance reference", receipt["reference"]),
                )
            if sale.get("shortfall"):
                details += (
                    ("Shortfall at sale", cls._money(Decimal(sale["shortfall"]))),
                )
        collection = (
            getattr(event, "payload", {}).get("auction", {}).get("recorded_collection")
        )
        if collection:
            coverage = collection["coverage"]
            if coverage.get("contract") == "recorded-position-coverage/1":
                details += (
                    (
                        "Collection basis",
                        "Agreed paper anniversary interest; actual principal history. Supported recorded position; book reconciliation is separate",
                    ),
                )
            else:
                details += (
                    (
                        "Collection basis",
                        "Agreed paper anniversary interest; actual principal history",
                    ),
                    ("Paper coverage review", str(coverage["review_id"])),
                )
        opening_collection = event.payload.get("opening_collection") if event else None
        if opening_collection:
            details += (
                (
                    "Collection basis",
                    "Reviewed opening checkpoint; original anniversary and post-cutover principal history",
                ),
                ("Opening source event", str(opening_collection["opening_event_id"])),
            )
        rows = [("Item ID", "Description", "Metal", "Net weight", "Purity")]
        for item in auction.items.select_related("collateral_item"):
            snapshot = item.snapshot or {}
            rows.append(
                (
                    str(item.collateral_item_id),
                    snapshot.get("description", item.collateral_item.description),
                    snapshot.get("metal", ""),
                    snapshot.get("net_weight", ""),
                    snapshot.get("purity_percentage", ""),
                )
            )
        return cls._payload(
            "auction_recovery",
            "Pawn Loan Auction Recovery Memo",
            f"pawn_auction_recovery_{auction.auction_number}.pdf",
            verification,
            details,
            (("Collateral disposed", rows),),
        )

    @staticmethod
    def auction_recovery_source_fingerprint(auction):
        sale = getattr(auction, "current_state_sale", None)
        if sale:
            return hashlib.sha256(
                json.dumps(sale, sort_keys=True, separators=(",", ":")).encode("utf-8")
            ).hexdigest()
        return auction.loan_event.payload_fingerprint

    @staticmethod
    def renewal_source_fingerprint(renewal):
        if renewal.settlement_event is None:
            return f"current-state-renewal:{renewal.pk}"
        return renewal.settlement_event.payload_fingerprint

    @classmethod
    def renewal_memo(cls, renewal):
        from apps.tenant_apps.loans.selectors.recorded_settlements import (
            restated_renewal,
            correction_label,
        )

        renewal = restated_renewal(renewal)
        source, successor = renewal.source_loan, renewal.successor_loan
        paper = renewal.valuation_snapshot.get("recorded_admission")
        cash_evidence = renewal.valuation_snapshot.get("cash_evidence") or {}
        reversal = cls._related_or_none(renewal, "reversal")
        verification = cls._verification(
            source,
            f"renewal:{renewal.pk}:{cls.renewal_source_fingerprint(renewal)}",
        )
        cash_received = (
            renewal.interest_settled
            + renewal.fees_settled
            + renewal.principal_paid
            + renewal.successor_advance_interest
            + renewal.successor_deducted_fees
        )
        net_cash = cash_received - renewal.top_up_amount
        if net_cash > 0:
            net_cash_handoff = f"Collect {cls._money(net_cash)} from customer"
        elif net_cash < 0:
            net_cash_handoff = f"Pay {cls._money(-net_cash)} to customer"
        else:
            net_cash_handoff = "No net cash handoff"
        if paper:
            net_cash_handoff = f"Received {cls._money(net_cash)} on {renewal.renewal_date}; principal carried without fresh payout"
        if cash_evidence:
            net_cash_handoff = (
                f"Received {cls._money(cash_evidence['cash_received'])}; paid out {cls._money(cash_evidence['cash_paid'])} "
                f"on {renewal.renewal_date}; old interest offset {cls._money(cash_evidence['interest_offset'])}; "
                f"principal carried {cls._money(cash_evidence['principal_carried'])}"
            )
        mode = (
            (
                "Actual full principal repayment and fresh advance"
                if cash_evidence.get("method") == "REPAY_REDRAW"
                else "Principal carry with reduction or top-up"
            )
            if cash_evidence
            else renewal.get_mode_display()
        )
        recorded_status = (
            f"Recorded from paper; source {renewal.valuation_snapshot['paper_reference']}; entered {renewal.created_at.isoformat()}"
            if paper
            else "Completed"
        )
        recorded_status = correction_label(renewal.settlement_event) or recorded_status
        details = cls._identity_rows(source) + (
            ("Document", "Pawn loan renewal agreement"),
            ("Renewal source ID", f"PawnLoanRenewal:{renewal.pk}"),
            ("Renewal number", renewal.renewal_number),
            (
                "Document status",
                f"Reversed by {reversal.pk}" if reversal else recorded_status,
            ),
            ("Renewal date", renewal.renewal_date),
            ("Mode", mode),
            ("Source loan", source.loan_number),
            ("Successor loan", successor.loan_number),
            (
                "Borrower",
                f"{source.borrower.display_name} ({source.borrower.party_code})",
            ),
            ("Source principal settled", cls._money(renewal.source_principal_amount)),
            ("Interest settled", cls._money(renewal.interest_settled)),
            ("Fees settled", cls._money(renewal.fees_settled)),
            ("Principal paid", cls._money(renewal.principal_paid)),
            (
                "Gross new advance" if cash_evidence else "Top-up disbursed",
                cls._money(renewal.top_up_amount),
            ),
            ("Successor principal", cls._money(renewal.successor_principal_amount)),
            (
                "Successor advance interest",
                cls._money(renewal.successor_advance_interest),
            ),
            ("Successor deducted fees", cls._money(renewal.successor_deducted_fees)),
            ("Net cash handoff", net_cash_handoff),
        )
        successor_items = tuple(
            successor.collateral_items.select_related("renewed_from").order_by("pk")
        )
        by_source = {
            item.renewed_from_id: item
            for item in successor_items
            if item.renewed_from_id is not None
        }
        values = {
            item["source_item_id"]: item
            for item in (renewal.valuation_snapshot.get("items") or [])
        }
        movement = [
            ("Movement", "Source item", "Successor item", "Description", "Value")
        ]
        for item in source.collateral_items.order_by("pk"):
            next_item, value = by_source.get(item.pk), values.get(item.pk) or {}
            movement_label = (
                "Returned and repledged; recipient " + cash_evidence["recipient"]
                if cash_evidence.get("custody") == "RETURNED_REPLEDGED"
                else ("Retained" if next_item else "Returned")
            )
            movement.append(
                (
                    movement_label,
                    str(item.pk),
                    str(next_item.pk) if next_item else "—",
                    item.description,
                    (
                        "Not recorded"
                        if paper and value.get("valuation_amount") is None
                        else cls._money(value.get("valuation_amount"))
                    ),
                )
            )
        for item in successor_items:
            if item.renewed_from_id is None:
                movement.append(
                    (
                        "Additional",
                        "—",
                        str(item.pk),
                        item.description,
                        cls._money(item.latest_appraised_value),
                    )
                )
        sections = [("Collateral movement", movement)]
        closing = cls._related_or_none(
            renewal.settlement_event, "principal_closing_lines"
        )
        if closing is not None:
            rows = [("Source item", "Rate", "Before", "Settled", "After")]
            rows.extend(
                (
                    line.collateral_item_id,
                    f"{line.monthly_interest_rate}%",
                    cls._money(line.balance_before),
                    cls._money(line.principal_settled),
                    cls._money(line.balance_after),
                )
                for line in closing.order_by("allocation_order")
            )
            if len(rows) > 1:
                sections.append(("Source item principal settled", rows))
        opening = cls._related_or_none(renewal.opening_event, "principal_opening_lines")
        if opening is not None:
            rows = [("Successor item", "Predecessor", "Rate", "Principal opened")]
            rows.extend(
                (
                    line.collateral_item_id,
                    line.predecessor_collateral_item_id or "Additional",
                    f"{line.monthly_interest_rate}%",
                    cls._money(line.principal_opened),
                )
                for line in opening.order_by("allocation_order")
            )
            if len(rows) > 1:
                sections.append(("Successor item principal opened", rows))
        return cls._payload(
            "renewal",
            "Pawn Loan Renewal Agreement",
            f"pawn_renewal_agreement_{renewal.renewal_number}.pdf",
            verification,
            details,
            sections,
        )

    @classmethod
    def _payload(
        cls,
        document_type,
        title,
        file_name,
        verification,
        details,
        sections=(),
        *,
        fixed_layout_exclusions=(),
        fixed_section_columns=None,
    ):
        unknown_fields = [
            label for label, _value in details if label not in cls.FIELD_KEYS
        ]
        unknown_sections = [
            heading for heading, _rows in sections if heading not in cls.SECTION_KEYS
        ]
        if unknown_fields or unknown_sections:
            raise DocumentProjectionError(
                f"Unregistered document bindings: fields={unknown_fields}, sections={unknown_sections}."
            )
        return DocumentPayload(
            schema_version=cls.SCHEMA_VERSION,
            document_type=document_type,
            title=title,
            file_name=file_name,
            verification_id=verification,
            fields=tuple(
                DocumentField(cls.FIELD_KEYS[label], label, value)
                for label, value in details
            ),
            sections=tuple(
                DocumentSection(
                    cls.SECTION_KEYS[heading],
                    heading,
                    tuple(tuple(row) for row in rows),
                    (fixed_section_columns or {}).get(cls.SECTION_KEYS[heading], ()),
                )
                for heading, rows in sections
            ),
            fixed_layout_exclusions=fixed_layout_exclusions,
        )

    @staticmethod
    def _identity_rows(loan):
        license_revision = getattr(loan, "license_revision", None)
        license = license_revision or loan.license
        source_type = "LoanLicenseRevision" if license_revision else "LoanLicense"
        return (
            ("Workspace", loan.workspace.name),
            ("Workspace source ID", f"Workspace:{loan.workspace_id}"),
            ("Regulatory license", f"{license.name} ({license.license_number})"),
            ("License source ID", f"{source_type}:{license.pk}"),
            ("License authority", license.issuing_authority or "—"),
            (
                "License validity",
                (
                    "Not recorded (legacy reference)"
                    if getattr(license, "is_legacy_reference", False)
                    else f"{license.issued_on} to {license.expires_on}"
                ),
            ),
        )

    @staticmethod
    def _verification(loan, source):
        return f"ROKKAD|workspace:{loan.workspace_id}|loan:{loan.pk}|{source}"

    @staticmethod
    def _related_or_none(source, name):
        try:
            return getattr(source, name)
        except AttributeError, ObjectDoesNotExist:
            return None

    @staticmethod
    def _money(value):
        from .display import display_money

        return "INR " + display_money(value, grouping=True)


__all__ = [
    "DocumentField",
    "DocumentPayload",
    "DocumentProjectionError",
    "DocumentSection",
    "PawnLoanDocumentProjectionBuilder",
]
