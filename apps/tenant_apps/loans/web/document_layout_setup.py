"""Document layout setup; existing services own business rules."""

from copy import deepcopy
from urllib.parse import urlencode
import fitz
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Prefetch
from django.http import (
    HttpResponse,
    HttpResponseGone,
)
from django.urls import reverse
from django.shortcuts import (
    get_object_or_404,
    redirect,
    render,
)
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST, require_http_methods

from apps.tenant_apps.loans.access import loans_setup_required
from apps.tenant_apps.loans.domain import TransactionKind
from apps.tenant_apps.loans.web.document_forms import (
    LoanDocumentAssetUploadForm,
    LoanDocumentAssignmentForm,
    LoanDocumentFlowBlockForm,
    LoanDocumentFlowSettingsForm,
    LoanDocumentLayoutCreateForm,
    LoanDocumentLayoutDefinitionForm,
    LoanDocumentLayoutPackImportForm,
    LoanDocumentOverlayBlockForm,
    LoanDocumentOverlayLogicalSettingsForm,
    LoanDocumentOverlaySettingsForm,
    LoanDocumentSignatureAreasForm,
)
from apps.tenant_apps.loans.documents import (
    ConfigurableDocumentRenderer,
    DocumentLayoutValidator,
    PawnLoanDocumentProjectionBuilder,
    PrintProfileValidator,
    built_in_print_profile,
    starter_layout,
)
from apps.tenant_apps.loans.documents.integrity import get_document_integrity_findings
from apps.tenant_apps.loans.documents.packs import (
    LayoutPackError,
    export_layout_pack,
    import_layout_pack,
)
from apps.tenant_apps.loans.models import (
    LoanDocumentLayout,
    LoanDocumentLayoutAssignment,
    LoanDocumentLayoutRevision,
    LoanDocumentPrintProfileRevision,
    PawnLoan,
    PawnLoanEvent,
    PawnLoanAuction,
    PawnLoanRelease,
    PawnLoanRenewal,
)
from apps.tenant_apps.loans.services import (
    DocumentLayoutServiceError,
    LoanDocumentLayoutService,
)
from apps.tenant_apps.loans.services.document_assets import (
    revision_assets as _revision_assets,
)
from apps.tenant_apps.loans.services.ticket_documents import prepare_ticket_document
from apps.tenant_apps.party.document_selectors import DocumentAddressSelectionRequired
from .document_selection import address_selection_response
from apps.tenant_apps.loans.services.print_profiles import (
    LoanDocumentPrintProfileService,
)
from apps.tenant_apps.loans.documents.ticket_setup import (
    sample_ticket_payload,
    ticket_paper_preset,
)
from apps.tenant_apps.loans.services.ticket_scope_review import ticket_registers
from apps.tenant_apps.loans.web.ticket_template_activation import TicketScopeForm
from .document_revision_management import review_revision_action
from apps.tenant_apps.loans.services.document_revision_management import (
    describe_revision_usage,
)

_OVERLAY_PAGE_DIMENSIONS_MM = {
    "A4": (210, 297),
    "A5": (148, 210),
    "LETTER": (216, 279),
}


def _fit_overlay_geometry(definition, target_page_size):
    """Proportionally fit flat absolute-overlay blocks to another page size."""
    source_page_size = definition.get("page_size", "A4")
    if source_page_size == target_page_size:
        return
    source_width, source_height = _OVERLAY_PAGE_DIMENSIONS_MM[source_page_size]
    target_width, target_height = _OVERLAY_PAGE_DIMENSIONS_MM[target_page_size]
    width_ratio = target_width / source_width
    height_ratio = target_height / source_height
    for page_blocks in (
        definition.get("blocks", []),
        definition.get("back_blocks", []),
    ):
        for block in page_blocks:
            width = max(5, round(float(block["width_mm"]) * width_ratio))
            # Preserve useful text/table height while fitting its top-left
            # position. Narrower A5 blocks wrap more often and therefore need
            # at least their original vertical allowance.
            height = max(1, round(float(block["height_mm"])))
            block["width_mm"] = min(width, target_width)
            block["height_mm"] = min(height, target_height)
            block["x_mm"] = min(
                max(0, round(float(block["x_mm"]) * width_ratio)),
                target_width - block["width_mm"],
            )
            block["y_mm"] = min(
                max(0, round(float(block["y_mm"]) * height_ratio)),
                target_height - block["height_mm"],
            )
    definition["page_size"] = target_page_size


@loans_setup_required
def document_layout_list(request):
    layouts = LoanDocumentLayout.objects.filter(
        workspace=request.loans_workspace
    ).prefetch_related(
        "revisions",
        Prefetch(
            "revisions__assignments",
            queryset=LoanDocumentLayoutAssignment.objects.select_related(
                "license", "series__license"
            ),
        ),
    )
    for layout in layouts:
        for revision in layout.revisions.all():
            describe_revision_usage(revision)
    scope_form = TicketScopeForm(request.GET or None, workspace=request.loans_workspace)
    series = (
        scope_form.cleaned_data.get("series")
        if scope_form.is_bound and scope_form.is_valid()
        else None
    )
    registers = list(
        ticket_registers(
            request.loans_workspace, [None, *scope_form.fields["series"].queryset]
        )
    )
    current = next(row for row in registers if row["register"] == series)
    if (
        not request.GET
        and len(registers) == 2
        and registers[1]["design"]
        and registers[1]["design"].definition.get("standard")
    ):
        current = registers[1]
        series = current["register"]
        scope_form.initial["series"] = series.pk
    active_layout = current["design"]
    active_profile = LoanDocumentPrintProfileService.resolved_paper(
        current["paper"],
        "SERIES" if current["paper_source"] == "Register" else "WORKSPACE",
    )
    undo = None
    if active_layout and active_layout.definition.get("standard") and series:
        from ..services.standard_ticket import undo_key, undo_state

        saved = request.session.get(undo_key(request.loans_workspace, series))
        if (
            saved
            and saved["user"] == request.user.pk
            and saved["state"]
            == undo_state(request.loans_workspace, series, active_layout)
        ):
            undo = saved
    paper_value = ""
    if active_layout:
        paper = active_profile.revision
        paper_value = str(paper.pk) if paper else "preset:A5_BOTH_SIMPLEX"
        sample_url = (
            reverse(
                "workspace_loans:document_layout_preview",
                kwargs={
                    "workspace_slug": request.workspace.slug,
                    "revision_pk": active_layout.pk,
                },
            )
            + "?sample=1&mode=print&"
            + (f"profile={paper.pk}" if paper else "preset=A5_BOTH_SIMPLEX")
        )
    else:
        sample_url = (
            reverse(
                "workspace_loans:ticket_setup_sample",
                kwargs={"workspace_slug": request.workspace.slug},
            )
            + "?ready_made_design=classic_a4"
        )
    return render(
        request,
        "loans/setup/documents/list.html",
        {
            "undo": undo,
            "layouts": layouts,
            "registers": registers[1:],
            "current": current,
            "paper_value": paper_value,
            "sample_url": sample_url,
            "scope_form": scope_form,
            "series": series,
            "active_layout": active_layout,
            "active_profile": active_profile,
            "pack_form": LoanDocumentLayoutPackImportForm(),
        },
    )


@loans_setup_required
def document_layout_guide(request):
    return render(request, "loans/setup/documents/guide.html")


@loans_setup_required
def document_layout_create(request):
    form = LoanDocumentLayoutCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            document_type = form.cleaned_data["document_type"]
            revision = LoanDocumentLayoutService.create_layout(
                workspace=request.loans_workspace,
                document_type=document_type,
                name=form.cleaned_data["name"],
                definition=starter_layout(
                    document_type,
                    schema_version=4 if form.cleaned_data["precision_overlay"] else 3,
                    layout_mode=form.cleaned_data["layout_mode"] or "FLOW",
                ).canonical_dict(),
                actor=request.user,
                request=request,
            )
        except (DocumentLayoutServiceError, ValidationError, ValueError) as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, "Starter document layout created as a draft.")
            destination = (
                "document_layout_overlay_designer"
                if revision.definition.get("layout_mode") == "ABSOLUTE_OVERLAY"
                else "document_layout_designer"
            )
            return redirect(
                f"workspace_loans:{destination}",
                revision_pk=revision.pk,
                workspace_slug=request.workspace.slug,
            )
    return render(request, "loans/setup/documents/create.html", {"form": form})


def _document_revision(request, revision_pk):
    return get_object_or_404(
        LoanDocumentLayoutRevision.objects.select_related(
            "layout", "layout__workspace"
        ).prefetch_related(
            "assets", "assignments__license", "assignments__series__license"
        ),
        pk=revision_pk,
        layout__workspace=request.loans_workspace,
    )


@loans_setup_required
def document_layout_detail(request, revision_pk):
    revision = _document_revision(request, revision_pk)
    describe_revision_usage(revision)
    return render(
        request,
        "loans/setup/documents/detail.html",
        {
            "revision": revision,
            "definition_form": LoanDocumentLayoutDefinitionForm(
                initial={"definition": revision.definition}
            ),
            "asset_form": LoanDocumentAssetUploadForm(),
            "assignment_form": LoanDocumentAssignmentForm(
                workspace=request.loans_workspace
            ),
            "sample_loan": (
                PawnLoan.objects.filter(
                    workspace=request.loans_workspace, approval_snapshots__isnull=False
                )
                .order_by("-pk")
                .first()
                if request.loans_workspace_access.can("data.view")
                else None
            ),
        },
    )


@loans_setup_required
def document_layout_designer(request, revision_pk):
    revision = _document_revision(request, revision_pk)
    try:
        layout = DocumentLayoutValidator.load(revision.definition)
    except ValueError as exc:
        messages.error(request, str(exc))
        return redirect(
            "workspace_loans:document_layout_detail",
            revision_pk=revision.pk,
            workspace_slug=request.workspace.slug,
        )
    if layout.schema_version < 2 or layout.layout_mode != "FLOW":
        messages.error(
            request, "The visual editor supports Flow schema-v2+ drafts only."
        )
        return redirect(
            "workspace_loans:document_layout_detail",
            revision_pk=revision.pk,
            workspace_slug=request.workspace.slug,
        )
    if request.method == "POST":
        if revision.state != revision.State.DRAFT:
            messages.error(
                request,
                "Published revisions are immutable. Clone this revision before editing.",
            )
            return redirect(
                "workspace_loans:document_layout_detail",
                revision_pk=revision.pk,
                workspace_slug=request.workspace.slug,
            )
        definition = deepcopy(revision.definition)
        operation = request.POST.get("operation")
        try:
            if operation == "save_settings":
                form = LoanDocumentFlowSettingsForm(request.POST)
                if not form.is_valid():
                    raise ValueError("Page or theme settings are invalid.")
                definition["page_size"] = form.cleaned_data["page_size"]
                definition["page"] = {"margin_mm": form.cleaned_data["margin_mm"]}
                definition["theme"] = {
                    key: form.cleaned_data[key]
                    for key in (
                        "primary_color",
                        "border_color",
                        "font_family",
                        "body_font_size_pt",
                        "heading_font_size_pt",
                    )
                }
            elif operation == "add_block":
                form = LoanDocumentFlowBlockForm(request.POST)
                if not form.is_valid():
                    raise ValueError("New block settings are invalid.")
                definition["blocks"].append(form.block_definition())
            elif operation in {"move_up", "move_down", "remove"}:
                index = int(request.POST.get("index", "-1"))
                if not 0 <= index < len(definition["blocks"]):
                    raise ValueError("Selected block no longer exists.")
                if operation == "remove":
                    definition["blocks"].pop(index)
                else:
                    target = index - 1 if operation == "move_up" else index + 1
                    if 0 <= target < len(definition["blocks"]):
                        definition["blocks"][index], definition["blocks"][target] = (
                            definition["blocks"][target],
                            definition["blocks"][index],
                        )
            else:
                raise ValueError("Unknown visual editor operation.")
            revision = LoanDocumentLayoutService.update_draft(
                revision=revision,
                definition=definition,
                actor=request.user,
                request=request,
            )
        except (DocumentLayoutServiceError, ValidationError, ValueError) as exc:
            messages.error(request, str(exc))
        else:
            messages.success(request, "Flow draft updated and validated.")
        return redirect(
            "workspace_loans:document_layout_designer",
            revision_pk=revision.pk,
            workspace_slug=request.workspace.slug,
        )
    settings_form = LoanDocumentFlowSettingsForm(
        initial={
            "page_size": layout.page_size,
            "margin_mm": layout.margin_mm,
            "primary_color": layout.primary_color,
            "border_color": layout.border_color,
            "font_family": layout.font_family,
            "body_font_size_pt": layout.body_font_size_pt,
            "heading_font_size_pt": layout.heading_font_size_pt,
        }
    )
    return render(
        request,
        "loans/setup/documents/designer.html",
        {
            "revision": revision,
            "layout": layout,
            "settings_form": settings_form,
            "block_form": LoanDocumentFlowBlockForm(),
            "sample_loan": (
                PawnLoan.objects.filter(
                    workspace=request.loans_workspace,
                    approval_snapshots__isnull=False,
                )
                .order_by("-pk")
                .first()
                if request.loans_workspace_access.can("data.view")
                else None
            ),
        },
    )


@loans_setup_required
@never_cache
def document_layout_overlay_background(request, revision_pk):
    revision = _document_revision(request, revision_pk)
    layout = DocumentLayoutValidator.load(revision.definition)
    if layout.layout_mode != "ABSOLUTE_OVERLAY":
        return HttpResponseGone("This revision is not an absolute overlay layout.")
    copy_scope = "DUPLICATE" if request.GET.get("copy") == "DUPLICATE" else "ORIGINAL"
    background_key = layout.surface_background(f"{copy_scope}_FRONT")
    asset = get_object_or_404(revision.assets, key=background_key, kind="BACKGROUND")
    asset.file.open("rb")
    content = asset.file.read()
    asset.file.close()
    if asset.mime_type != "application/pdf":
        return HttpResponse(content, content_type=asset.mime_type)
    document = fitz.open(stream=content, filetype="pdf")
    try:
        pixmap = document[0].get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False)
        preview = pixmap.tobytes("png")
    finally:
        document.close()
    return HttpResponse(preview, content_type="image/png")


@loans_setup_required
def document_layout_overlay_designer(request, revision_pk):
    selected_copy = (
        "DUPLICATE" if request.GET.get("copy") == "DUPLICATE" else "ORIGINAL"
    )
    revision = _document_revision(request, revision_pk)
    try:
        layout = DocumentLayoutValidator.load(revision.definition)
    except ValueError as exc:
        messages.error(request, str(exc))
        return redirect(
            "workspace_loans:document_layout_detail",
            revision_pk=revision.pk,
            workspace_slug=request.workspace.slug,
        )
    if layout.schema_version < 2 or layout.layout_mode != "ABSOLUTE_OVERLAY":
        messages.error(
            request,
            "The overlay editor supports absolute-overlay schema-v2+ drafts only.",
        )
        return redirect(
            "workspace_loans:document_layout_detail",
            revision_pk=revision.pk,
            workspace_slug=request.workspace.slug,
        )
    background_keys = tuple(
        revision.assets.filter(kind="BACKGROUND").values_list("key", flat=True)
    )
    image_keys = tuple(
        revision.assets.filter(kind="IMAGE").values_list("key", flat=True)
    )
    if (
        request.method == "POST"
        and request.POST.get("operation") == "save_signature_areas"
    ):
        form = LoanDocumentSignatureAreasForm(request.POST)
        try:
            if not form.is_valid():
                raise ValueError("Choose a signature-area source for each copy.")
            LoanDocumentLayoutService.configure_ticket_signatures(
                revision=revision,
                sources={
                    scope: form.cleaned_data[f"{scope.lower()}_source"]
                    for scope in ("ORIGINAL", "DUPLICATE")
                },
                confirmed={
                    scope: form.cleaned_data[f"{scope.lower()}_confirmed"]
                    for scope in ("ORIGINAL", "DUPLICATE")
                },
                require_interest_rate=form.cleaned_data["require_interest_rate"],
                actor=request.user,
                request=request,
                business_name_preprinted=form.cleaned_data["business_name_preprinted"],
            )
        except (DocumentLayoutServiceError, ValidationError, ValueError) as exc:
            messages.error(request, str(exc))
        else:
            messages.success(
                request,
                "Signature choices saved. Move any added frames, then check the PDF preview.",
            )
        if selected_copy == "DUPLICATE":
            return redirect(f"{request.path}?copy=DUPLICATE")
        return redirect(
            "workspace_loans:document_layout_overlay_designer",
            revision_pk=revision.pk,
            workspace_slug=request.workspace.slug,
        )
    if request.method == "POST":
        if revision.state != revision.State.DRAFT:
            messages.error(
                request,
                "Published revisions are immutable. Clone this revision before editing.",
            )
            return redirect(
                "workspace_loans:document_layout_detail",
                revision_pk=revision.pk,
                workspace_slug=request.workspace.slug,
            )
        definition = deepcopy(revision.definition)
        operation = request.POST.get("operation")
        try:
            if operation == "save_settings":
                if layout.schema_version >= 3:
                    form = LoanDocumentOverlayLogicalSettingsForm(
                        request.POST,
                        background_keys=background_keys,
                        loan_ticket=layout.document_type == "loan_ticket",
                        schema_version=layout.schema_version,
                    )
                else:
                    form = LoanDocumentOverlaySettingsForm(
                        request.POST,
                        background_keys=background_keys,
                        sheet_composition_enabled=layout.document_type == "loan_ticket",
                    )
                if not form.is_valid():
                    errors = "; ".join(
                        f"{form.fields.get(field).label if field in form.fields else 'Settings'}: {message}"
                        for field, field_errors in form.errors.get_json_data().items()
                        for message in (error["message"] for error in field_errors)
                    )
                    raise ValueError(errors or "Overlay page settings are invalid.")
                if layout.schema_version >= 3:
                    definition["page_size"] = form.cleaned_data["page_size"]
                    definition["background_asset_key"] = form.cleaned_data[
                        "background_asset_key"
                    ]
                    backgrounds = form.surface_backgrounds()
                    definition["surfaces"] = (
                        {"backgrounds": backgrounds} if backgrounds else None
                    )
                    definition.pop("copy_mode", None)
                    definition.pop("sheet", None)
                else:
                    composition = form.cleaned_data.get("sheet_composition")
                    if composition and definition.get("page_size", "A4") != "A5":
                        _fit_overlay_geometry(definition, "A5")
                    else:
                        definition["page_size"] = form.cleaned_data["page_size"]
                    if composition:
                        # Compact A5 ticket fields should reduce type before
                        # rejecting realistic values that wrap by one line.
                        for block in definition.get("blocks", []):
                            if block.get("type") in {
                                "title",
                                "field",
                                "verification",
                                "signature",
                            }:
                                block["overflow_policy"] = "SHRINK"
                    definition["copy_mode"] = form.cleaned_data["copy_mode"]
                    if composition:
                        definition["background_asset_key"] = ""
                        definition["sheet"] = {
                            "composition": composition,
                            "backgrounds": {
                                surface: form.cleaned_data[surface]
                                for surface in (
                                    "original_front",
                                    "duplicate_front",
                                    "original_back",
                                    "duplicate_back",
                                )
                            },
                        }
                    else:
                        definition["sheet"] = None
                        definition["background_asset_key"] = form.cleaned_data[
                            "background_asset_key"
                        ]
            elif operation in {"add_block", "save_block"}:
                form = LoanDocumentOverlayBlockForm(
                    request.POST,
                    asset_keys=image_keys,
                    schema_version=layout.schema_version,
                )
                if not form.is_valid():
                    raise ValueError("Overlay block settings are invalid.")
                block = form.block_definition()
                if operation == "add_block":
                    if layout.schema_version >= 4 and block["type"] in {
                        "title",
                        "field",
                        "table",
                        "signature",
                        "verification",
                    }:
                        block["overflow_policy"] = "SHRINK"
                    definition["blocks"].append(block)
                else:
                    index = int(request.POST.get("index", "-1"))
                    if not 0 <= index < len(definition["blocks"]):
                        raise ValueError("Selected overlay block no longer exists.")
                    existing = definition["blocks"][index]
                    for key in (
                        "value_format",
                        "overflow_policy",
                        "max_characters",
                        "visible_when",
                        "table_columns",
                        "repeat_header",
                        "style_variant",
                    ):
                        if key in existing and key not in block:
                            block[key] = existing[key]
                    definition["blocks"][index] = block
            elif operation == "remove":
                index = int(request.POST.get("index", "-1"))
                if not 0 <= index < len(definition["blocks"]):
                    raise ValueError("Selected overlay block no longer exists.")
                definition["blocks"].pop(index)
            else:
                raise ValueError("Unknown overlay editor operation.")
            revision = LoanDocumentLayoutService.update_draft(
                revision=revision,
                definition=definition,
                actor=request.user,
                request=request,
            )
        except (DocumentLayoutServiceError, ValidationError, ValueError) as exc:
            messages.error(request, str(exc))
        else:
            messages.success(request, "Overlay draft updated and validated.")
        if selected_copy == "DUPLICATE":
            return redirect(f"{request.path}?copy=DUPLICATE")
        return redirect(
            "workspace_loans:document_layout_overlay_designer",
            revision_pk=revision.pk,
            workspace_slug=request.workspace.slug,
        )
    page_width_mm, page_height_mm = _OVERLAY_PAGE_DIMENSIONS_MM[layout.page_size]
    if layout.schema_version >= 4 and layout.page_size == "LETTER":
        page_width_mm, page_height_mm = 215.9, 279.4
    if layout.schema_version >= 3:
        settings_form = LoanDocumentOverlayLogicalSettingsForm(
            background_keys=background_keys,
            loan_ticket=layout.document_type == "loan_ticket",
            schema_version=layout.schema_version,
            initial={
                "page_size": layout.page_size,
                "background_asset_key": layout.background_asset_key,
                **(
                    {
                        surface: layout.surfaces.background(surface)
                        for surface in (
                            "original_front",
                            "duplicate_front",
                            "original_back",
                            "duplicate_back",
                        )
                    }
                    if layout.surfaces
                    else {}
                ),
            },
        )
    else:
        settings_form = LoanDocumentOverlaySettingsForm(
            background_keys=background_keys,
            sheet_composition_enabled=layout.document_type == "loan_ticket",
            initial={
                "page_size": layout.page_size,
                "copy_mode": layout.copy_mode,
                "background_asset_key": layout.background_asset_key,
                "sheet_composition": layout.sheet.composition if layout.sheet else "",
                **(
                    {
                        surface: layout.sheet.background(surface)
                        for surface in (
                            "original_front",
                            "duplicate_front",
                            "original_back",
                            "duplicate_back",
                        )
                    }
                    if layout.sheet
                    else {}
                ),
            },
        )
    signature_warning = ""
    try:
        layout.validate_signature_backgrounds(
            {asset.key: asset for asset in revision.assets.all()}
        )
    except ValueError as exc:
        signature_warning = str(exc)
    return render(
        request,
        "loans/setup/documents/overlay_designer.html",
        {
            "revision": revision,
            "layout": layout,
            "settings_form": settings_form,
            "add_form": LoanDocumentOverlayBlockForm(
                asset_keys=image_keys, schema_version=layout.schema_version
            ),
            "precision_overlay": layout.schema_version >= 4,
            "signature_warning": signature_warning,
            "selected_copy": selected_copy,
            "signature_form": LoanDocumentSignatureAreasForm(
                initial={
                    "original_source": (
                        layout.signature_area("ORIGINAL")[1]
                        if layout.signature_area("ORIGINAL")
                        else "FRAMES"
                    ),
                    "duplicate_source": (
                        layout.signature_area("DUPLICATE")[1]
                        if layout.signature_area("DUPLICATE")
                        else "FRAMES"
                    ),
                    "require_interest_rate": layout.require_interest_rate,
                    "business_name_preprinted": layout.business_name_preprinted,
                }
            ),
            "preview_profiles": LoanDocumentPrintProfileRevision.objects.filter(
                profile__workspace=request.loans_workspace,
                state__in=["DRAFT", "PUBLISHED"],
            ).select_related("profile"),
            "geometry_step": "0.1" if layout.schema_version >= 4 else "1",
            "can_preview": set(layout.background_asset_keys()).issubset(
                background_keys
            ),
            "image_keys": image_keys,
            "page_width_mm": page_width_mm,
            "page_height_mm": page_height_mm,
            "legacy_composition_controls": layout.schema_version <= 2,
            "preview_background_key": layout.surface_background(
                f"{selected_copy}_FRONT"
            ),
            "has_background": layout.surface_background(f"{selected_copy}_FRONT")
            in background_keys,
            "sample_loan": (
                PawnLoan.objects.filter(
                    workspace=request.loans_workspace,
                    approval_snapshots__isnull=False,
                )
                .order_by("-pk")
                .first()
                if request.loans_workspace_access.can("data.view")
                else None
            ),
        },
    )


@loans_setup_required
@require_POST
def document_layout_update(request, revision_pk):
    revision = _document_revision(request, revision_pk)
    form = LoanDocumentLayoutDefinitionForm(request.POST)
    if form.is_valid():
        try:
            LoanDocumentLayoutService.update_draft(
                revision=revision,
                definition=form.cleaned_data["definition"],
                actor=request.user,
                request=request,
            )
        except (DocumentLayoutServiceError, ValidationError, ValueError) as exc:
            messages.error(request, str(exc))
        else:
            messages.success(request, "Draft layout validated and saved.")
    else:
        messages.error(request, "Layout JSON is invalid.")
    return redirect(
        "workspace_loans:document_layout_detail",
        revision_pk=revision.pk,
        workspace_slug=request.workspace.slug,
    )


@loans_setup_required
@require_POST
def document_layout_asset_add(request, revision_pk):
    revision = _document_revision(request, revision_pk)
    form = LoanDocumentAssetUploadForm(request.POST, request.FILES)
    if form.is_valid():
        upload = form.cleaned_data["file"]
        try:
            LoanDocumentLayoutService.add_asset(
                revision=revision,
                key=form.cleaned_data["key"],
                kind=form.cleaned_data["kind"],
                content=upload.read(),
                filename=upload.name,
                actor=request.user,
            )
        except (DocumentLayoutServiceError, ValidationError, ValueError) as exc:
            messages.error(request, str(exc))
        else:
            messages.success(request, "Validated document asset added.")
    else:
        messages.error(request, "Asset upload is invalid.")
    return redirect(
        "workspace_loans:document_layout_detail",
        revision_pk=revision.pk,
        workspace_slug=request.workspace.slug,
    )


@loans_setup_required
@require_POST
def document_layout_clone(request, revision_pk):
    revision = _document_revision(request, revision_pk)
    clone = LoanDocumentLayoutService.clone_revision(
        revision=revision, actor=request.user, request=request
    )
    messages.success(request, f"Created draft revision {clone.version}.")
    if (
        request.POST.get("profile")
        and revision.layout.document_type == "loan_ticket"
        and revision.definition.get("schema_version", 1) >= 3
    ):
        url = reverse(
            "workspace_loans:ticket_template_use",
            kwargs={"workspace_slug": request.workspace.slug, "revision_pk": clone.pk},
        )
        return redirect(
            url
            + "?"
            + urlencode(
                {
                    "profile": request.POST["profile"],
                    "series": request.POST.get("series", ""),
                }
            )
        )
    return redirect(
        "workspace_loans:document_layout_detail",
        revision_pk=clone.pk,
        workspace_slug=request.workspace.slug,
    )


@loans_setup_required
@require_POST
def document_layout_publish(request, revision_pk):
    revision = _document_revision(request, revision_pk)
    try:
        LoanDocumentLayoutService.publish(
            revision=revision, actor=request.user, request=request
        )
    except (DocumentLayoutServiceError, ValidationError, ValueError) as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, "Layout revision published and frozen.")
    return redirect(
        "workspace_loans:document_layout_detail",
        revision_pk=revision.pk,
        workspace_slug=request.workspace.slug,
    )


@loans_setup_required
@require_POST
def document_layout_assign(request, revision_pk):
    revision = _document_revision(request, revision_pk)
    form = LoanDocumentAssignmentForm(request.POST, workspace=request.loans_workspace)
    if form.is_valid():
        try:
            LoanDocumentLayoutService.assign(
                revision=revision,
                workspace=request.loans_workspace,
                license=form.cleaned_data["license"],
                series=form.cleaned_data["series"],
                actor=request.user,
                request=request,
            )
        except (DocumentLayoutServiceError, ValidationError, ValueError) as exc:
            messages.error(request, str(exc))
        else:
            messages.success(request, "Published layout assigned.")
    else:
        messages.error(request, "Assignment scope is invalid.")
    return redirect(
        "workspace_loans:document_layout_detail",
        revision_pk=revision.pk,
        workspace_slug=request.workspace.slug,
    )


@loans_setup_required
@never_cache
@require_http_methods(["GET", "POST"])
def document_layout_retire(request, revision_pk):
    revision = _document_revision(request, revision_pk)
    return review_revision_action(
        request, revision=revision, kind="layout", action="retire"
    )


@loans_setup_required
@never_cache
@require_http_methods(["GET", "POST"])
def document_layout_delete_draft(request, revision_pk):
    revision = _document_revision(request, revision_pk)
    return review_revision_action(
        request, revision=revision, kind="layout", action="delete"
    )


@loans_setup_required
@never_cache
def document_layout_preview(request, revision_pk):
    revision = _document_revision(request, revision_pk)
    try:
        sample = request.GET.get("sample") == "1"
        if not sample:
            request.loans_workspace_access.require("data.view")
        if sample and (
            revision.layout.document_type != "loan_ticket" or request.GET.get("loan")
        ):
            return HttpResponse(
                "Choose either a fictional ticket sample or an eligible source loan.",
                status=400,
                content_type="text/plain",
            )
        payload = (
            sample_ticket_payload(
                workspace_id=request.loans_workspace.pk,
                case=request.GET.get("sample_case", "standard"),
            )
            if sample
            else _preview_document_payload(request, revision)
        )
        if payload is None:
            return HttpResponse(
                "Create an eligible source document before previewing this layout.",
                status=409,
                content_type="text/plain",
            )
        layout = DocumentLayoutValidator.load(revision.definition)
        assets = _revision_assets(revision)
        if payload.document_type == "loan_ticket":
            profile = built_in_print_profile()
            loan = None
            if not sample:
                loan_key = next(
                    field.value
                    for field in payload.fields
                    if field.key == "loan.source_id"
                )
                loan = get_object_or_404(
                    PawnLoan,
                    pk=str(loan_key).split(":")[-1],
                    workspace=request.loans_workspace,
                )
            if layout.schema_version >= 4 and not sample:
                prepared = prepare_ticket_document(
                    loan=loan,
                    layout=layout,
                    actor=request.user,
                    address_id=request.GET.get("address"),
                    preview=True,
                )
                payload, assets = prepared.payload, assets + prepared.assets
            if request.GET.get("profile") and request.GET.get("preset"):
                return HttpResponse(
                    "Choose one paper profile or preset.",
                    status=400,
                    content_type="text/plain",
                )
            if request.GET.get("profile"):
                selected = get_object_or_404(
                    LoanDocumentPrintProfileRevision,
                    pk=request.GET["profile"],
                    workspace=request.loans_workspace,
                    profile__document_type="loan_ticket",
                    state__in=["DRAFT", "PUBLISHED"],
                )
                profile = PrintProfileValidator.load(selected.definition)
            elif request.GET.get("preset"):
                profile = ticket_paper_preset(request.GET["preset"])
            elif layout.standard and sample:
                profile = ticket_paper_preset("EXACT_A4_SIDE_BY_SIDE_DUPLEX")
            elif loan is not None or sample:
                profile = LoanDocumentPrintProfileService.resolve(
                    workspace=request.loans_workspace,
                    document_type="loan_ticket",
                    series=loan.series if loan is not None else None,
                ).definition
            result = ConfigurableDocumentRenderer.render_with_print_profile(
                payload,
                layout,
                profile,
                preview=True,
                design_preview=layout.schema_version >= 4
                and request.GET.get("mode") == "design",
                assets=assets,
            )
        else:
            result = ConfigurableDocumentRenderer.render(
                payload, layout, preview=True, assets=assets
            )
    except DocumentAddressSelectionRequired as exc:
        return address_selection_response(request, exc)
    except (ValueError, ValidationError) as exc:
        return HttpResponse(str(exc), status=409, content_type="text/plain")
    response = HttpResponse(result.pdf, content_type="application/pdf")
    disposition = "attachment" if request.GET.get("download") == "1" else "inline"
    response["Content-Disposition"] = (
        f'{disposition}; filename="preview-{payload.file_name}"'
    )
    response["X-Rokkad-Preview"] = "true"
    if sample:
        response["X-Rokkad-Sample"] = "true"
    response["X-Rokkad-Preview-Mode"] = (
        "design"
        if layout.schema_version >= 4 and request.GET.get("mode") == "design"
        else "print"
    )
    return response


@loans_setup_required
def document_layout_export(request, revision_pk):
    revision = _document_revision(request, revision_pk)
    try:
        content = export_layout_pack(revision)
    except (LayoutPackError, OSError, ValueError) as exc:
        return HttpResponse(str(exc), status=409, content_type="text/plain")
    response = HttpResponse(content, content_type="application/zip")
    response["Content-Disposition"] = (
        f'attachment; filename="loan-layout-{revision.layout_id}-v{revision.version}.zip"'
    )
    return response


@loans_setup_required
@require_POST
def document_layout_import(request):
    form = LoanDocumentLayoutPackImportForm(request.POST, request.FILES)
    if not form.is_valid():
        messages.error(request, "Layout pack upload is invalid.")
        return redirect(
            "workspace_loans:document_layout_list",
            workspace_slug=request.workspace.slug,
        )
    upload = form.cleaned_data["pack"]
    try:
        revision = import_layout_pack(
            workspace=request.loans_workspace,
            content=upload.read(),
            actor=request.user,
            request=request,
            name=form.cleaned_data["name"] or None,
        )
    except (
        LayoutPackError,
        DocumentLayoutServiceError,
        ValidationError,
        ValueError,
    ) as exc:
        messages.error(request, str(exc))
        return redirect(
            "workspace_loans:document_layout_list",
            workspace_slug=request.workspace.slug,
        )
    messages.success(
        request, "Layout pack imported as an unpublished draft for review."
    )
    return redirect(
        "workspace_loans:document_layout_detail",
        revision_pk=revision.pk,
        workspace_slug=request.workspace.slug,
    )


@loans_setup_required
def document_layout_diagnostics(request):
    findings = get_document_integrity_findings()
    return render(
        request, "loans/setup/documents/diagnostics.html", {"findings": findings}
    )


def _preview_document_payload(request, revision):
    workspace = request.loans_workspace
    kind = revision.layout.document_type
    if kind == "loan_ticket":
        source = (
            get_object_or_404(PawnLoan, pk=request.GET.get("loan"), workspace=workspace)
            if request.GET.get("loan")
            else PawnLoan.objects.filter(
                workspace=workspace, approval_snapshots__isnull=False
            )
            .order_by("-pk")
            .first()
        )
        return PawnLoanDocumentProjectionBuilder.loan_ticket(source) if source else None
    if kind == "repayment_receipt":
        source = (
            PawnLoanEvent.objects.filter(
                loan__workspace=workspace, event_kind=TransactionKind.REPAYMENT.value
            )
            .select_related("loan__workspace", "loan__license", "loan__borrower")
            .order_by("-pk")
            .first()
        )
        return (
            PawnLoanDocumentProjectionBuilder.repayment_receipt(source)
            if source
            else None
        )
    if kind == "release_memo":
        source = (
            PawnLoanRelease.objects.filter(workspace=workspace)
            .select_related(
                "loan__workspace", "loan__license", "loan__borrower", "loan_event"
            )
            .prefetch_related("items__collateral_item")
            .order_by("-pk")
            .first()
        )
        return (
            PawnLoanDocumentProjectionBuilder.release_memo(source) if source else None
        )
    if kind in {"auction_notice", "auction_recovery"}:
        source = (
            PawnLoanAuction.objects.filter(workspace=workspace)
            .select_related(
                "loan__workspace",
                "loan__license",
                "loan__borrower",
                "loan_event",
                "notice",
            )
            .prefetch_related("items__collateral_item")
            .order_by("-pk")
            .first()
        )
        if not source:
            return None
        return (
            PawnLoanDocumentProjectionBuilder.auction_notice(source)
            if kind == "auction_notice"
            else PawnLoanDocumentProjectionBuilder.auction_recovery_memo(source)
        )
    source = (
        PawnLoanRenewal.objects.filter(workspace=workspace)
        .select_related(
            "source_loan__workspace",
            "source_loan__license",
            "source_loan__borrower",
            "successor_loan",
            "settlement_event",
            "opening_event",
        )
        .order_by("-pk")
        .first()
    )
    return PawnLoanDocumentProjectionBuilder.renewal_memo(source) if source else None
