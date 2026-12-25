"""Validate the effective ticket settings inside the assignment transaction."""

from apps.orgs.models import Company
from apps.tenant_apps.loans.documents import (
    ConfigurableDocumentRenderer,
    DocumentLayoutValidator,
    PrintProfileValidator,
    built_in_print_profile,
)
from apps.tenant_apps.loans.models import (
    LoanDocumentLayoutAssignment,
    LoanDocumentPrintProfileAssignment,
    LoanSeries,
)


def lock_ticket_settings(workspace_id):
    # Take this before revision locks, including when retiring either half.
    Company.objects.select_for_update(no_key=True).get(pk=workspace_id)


def check_ticket_pairs(workspace_id, error, *, layouts=(), papers=()):
    """Check changed scopes and their descendants before committing.

    Include workspace and licence defaults even without a current register.
    Resolve in bulk, without the 100-row display limit. A change at a narrower
    scope must remain possible when repairing unrelated historic mismatches.
    """
    if not layouts and not papers:
        return
    active = dict(
        workspace_id=workspace_id,
        document_type="loan_ticket",
        is_active=True,
        revision__state="PUBLISHED",
    )
    designs = {
        (None if a.series_id else a.license_id, a.series_id): a.revision
        for a in LoanDocumentLayoutAssignment.objects.filter(**active).select_related(
            "revision"
        )
    }
    profiles = {
        a.series_id: a.revision
        for a in LoanDocumentPrintProfileAssignment.objects.filter(
            **active
        ).select_related("revision")
    }
    layouts = {(None if reg else lic, reg) for lic, reg in layouts}
    checked = set()

    def check(licence, register, label):
        design_keys = [(None, None)]
        if licence is not None:
            design_keys.insert(0, (licence, None))
        if register is not None:
            design_keys.insert(0, (None, register))
        paper_keys = [register, None] if register is not None else [None]
        if not any(k in layouts for k in design_keys) and not any(
            k in papers for k in paper_keys
        ):
            return
        design = next((designs[k] for k in design_keys if k in designs), None)
        if design is None:
            return  # Classic A4 owns its paper.
        paper = next((profiles[k] for k in paper_keys if k in profiles), None)
        pair = (design.pk, paper.pk if paper else None)
        if pair in checked:
            return
        try:
            layout = DocumentLayoutValidator.load(design.definition)
            if layout.standard:
                from ..documents.standard import require_practice

                require_practice()
            profile = (
                PrintProfileValidator.load(paper.definition)
                if paper
                else built_in_print_profile()
            )
            if layout.content_hash != design.content_hash or (
                paper and profile.content_hash != paper.content_hash
            ):
                raise ValueError("Published revision checksum mismatch.")
            ConfigurableDocumentRenderer.assert_print_profile_compatible(
                layout, profile
            )
        except ValueError as exc:
            raise error(
                f"{label} has an incompatible loan-ticket layout and paper setting. "
                f"Review both together. {exc}"
            ) from exc
        checked.add(pair)

    check(None, None, "Workspace default")
    for licence, register in designs:
        if licence is not None and register is None:
            check(licence, None, "Licence default")
    for licence, register, code in LoanSeries.objects.filter(
        workspace_id=workspace_id
    ).values_list("license_id", "pk", "code"):
        check(licence, register, f"Register {code}")
