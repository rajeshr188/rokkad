from apps.subscriptions.access_policy import workspace_activity
from .services.contact_details import (
    save_identifier_form,
    save_role_form,
    save_relationship_form,
)
from .services.contact_details import (
    sync_party_primary_contact as _sync_party_primary_contact,
    save_contact_form as _save_contact_form,
    save_address_form as _save_address_form,
)
import base64
from pathlib import Path
import uuid

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.http import FileResponse, Http404, HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.cache import never_cache
from django.views.decorators.vary import vary_on_headers
from django.views.decorators.http import require_POST

from apps.tenant_apps.loans.access import LOANS_WORKSPACE_ACTION
from apps.tenant_apps.loans.selectors.directory_metrics import (
    BORROWER_ORDERS,
    borrower_ranking,
)
from apps.tenant_apps.loans.selectors.party_loans import (
    count_party_non_performing_loans,
    get_party_loan_history_summary,
)

from .access import assert_party_action_permission, party_action_required
from .forms import (
    PartyAddressForm,
    PartyContactMethodForm,
    PartyDocumentForm,
    PartyForm,
    PartyIdentifierForm,
    PartyProfilePhotoForm,
    PartyRelationshipForm,
    PartyRoleForm,
    PartyMergeForm,
)
from .models import (
    Party,
    PartyAddress,
    PartyContactMethod,
    PartyDocument,
    PartyIdentifier,
    PartyPhoto,
    PartyRelationship,
    PartyRole,
)
from .selectors import party_detail_queryset
from .communication_views import owner, timeline
from apps.tenant_apps.loans.selectors.borrower_maturity import borrower_maturities
from .services.communications import directory as communication_directory
from .resources import PartyResource
from .services.party_merge import merge_parties
from .services.sandbox_kyc import sandbox_available

PARTY_EXPORT_FORMATS = {
    "csv": "text/csv",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}


def _party_autocomplete_response(request, widget):
    from django.core import signing
    from django_select2.views import AutoResponseView
    from .widgets import PartyAutocompleteWidget

    class PartyResponseView(AutoResponseView):
        def get_widget_or_404(self):
            try:
                url = signing.loads(
                    request.GET.get("field_id", ""),
                    salt=PartyAutocompleteWidget.token_salt,
                    max_age=PartyAutocompleteWidget.token_max_age,
                )
            except signing.BadSignature as exc:
                raise Http404("Invalid or expired borrower search token.") from exc
            if url != request.path:
                raise Http404("Borrower search token belongs to another URL.")
            self.queryset = widget.get_queryset()
            return widget

    return PartyResponseView.as_view()(request)


@party_action_required("view")
def party_autocomplete(request):
    from .widgets import PartyAutocompleteWidget

    return _party_autocomplete_response(
        request, PartyAutocompleteWidget(data_url=request.path)
    )


@never_cache
@party_action_required("edit")
def party_merge_autocomplete(request, pk):
    from .widgets import PartyMergeAutocompleteWidget

    target = get_object_or_404(Party, pk=pk, workspace=request.workspace)
    return _party_autocomplete_response(
        request,
        PartyMergeAutocompleteWidget(target_party=target, data_url=request.path),
    )


@never_cache
@party_action_required("edit")
def party_relationship_autocomplete(request, pk):
    from .widgets import PartyRelationshipAutocompleteWidget

    party = get_object_or_404(Party, pk=pk, workspace=request.workspace)
    return _party_autocomplete_response(
        request,
        PartyRelationshipAutocompleteWidget(from_party=party, data_url=request.path),
    )


def _party_detail_url(request, party, tab="overview"):
    url = reverse(
        "workspace_slug_party_detail",
        kwargs={
            "workspace_slug": request.workspace.slug,
            "pk": party.pk,
        },
    )
    return f"{url}?tab={tab}"


def _can_export_party_data(request):
    try:
        assert_party_action_permission(request, "export")
        return True
    except PermissionDenied:
        return False


PARTY_ORDERS = {
    "name": ("display_name", "party_code"),
    "name_desc": ("-display_name", "party_code"),
    "newest": ("-created_at", "-pk"),
    "oldest": ("created_at", "pk"),
    "code": ("party_code",),
    "code_desc": ("-party_code",),
}


def _party_queryset_from_request(request):
    query = (request.GET.get("q") or "").strip()
    status = request.GET.get("status") or ""
    role_key = request.GET.get("role") or ""

    parties = (
        Party.objects.prefetch_related("roles__role_type")
        .annotate(
            active_role_count=Count(
                "roles",
                filter=Q(roles__status=PartyRole.RoleStatus.ACTIVE),
                distinct=True,
            )
        )
        .order_by(*PARTY_ORDERS.get(request.GET.get("sort"), PARTY_ORDERS["name"]))
    )

    if query:
        parties = parties.filter(
            Q(display_name__icontains=query)
            | Q(legal_name__icontains=query)
            | Q(party_code__icontains=query)
            | Q(primary_phone__icontains=query)
            | Q(primary_email__icontains=query)
            | Q(tax_pan__icontains=query)
            | Q(gstin__icontains=query)
        )
    if status:
        parties = parties.filter(status=status)
    if role_key:
        parties = parties.filter(
            roles__role_type__key=role_key,
            roles__status=PartyRole.RoleStatus.ACTIVE,
        )

    return parties.distinct(), query, status, role_key


def _party_export_querystring(request):
    params = request.GET.copy()
    params.pop("page", None)
    params.pop("_export", None)
    return params.urlencode()


def _rank_borrowers(request, parties, key):
    metrics = borrower_ranking(
        parties,
        workspace_id=request.workspace.pk,
        key=key,
        maturities=getattr(request, "borrower_maturities", None),
    )
    ids = list(parties.values_list("pk", flat=True))

    def rank(pk):
        n, value = metrics.get(pk, (0, None))
        return (
            not n,
            value is None,
            value if key == "earliest" or value is None else -value,
        )

    ids.sort(key=rank)
    return ids, metrics


def _export_parties(request, parties, export_format, metric_key=None):
    if export_format not in PARTY_EXPORT_FORMATS:
        return HttpResponseBadRequest(f"Invalid export format '{export_format}'.")
    try:
        assert_party_action_permission(request, "export")
    except PermissionDenied as exc:
        raise PermissionDenied("Party export permission is required.") from exc

    if metric_key:
        request.party_workspace_access.require("report.export")
        ids, metrics = _rank_borrowers(request, parties, metric_key)
        records = {party.pk: party for party in parties}
        parties = [records[pk] for pk in ids if pk in records]
    dataset = PartyResource().export(parties)
    if metric_key:
        values = []
        for party in parties:
            n, value = metrics.get(party.pk, (0, None))
            if value is None:
                value = "Incomplete" if n else "No active loans"
            elif metric_key == "ltv":
                value = value * 100
            values.append(value)
        label = BORROWER_ORDERS[metric_key]
        if metric_key == "ltv":
            label += " (%)"
        elif metric_key == "longest":
            label += " (days)"
        elif metric_key in ("interest", "total", "outstanding", "recorded_interest"):
            label += " (INR)"
        dataset.append_col(values, header=label)
    export_data = dataset.export(export_format)
    response = HttpResponse(
        export_data,
        content_type=PARTY_EXPORT_FORMATS[export_format],
    )
    response["Content-Disposition"] = f'attachment; filename="parties.{export_format}"'
    return response


def _party_detail_context(
    request,
    party,
    *,
    active_tab=None,
    contact_form=None,
    address_form=None,
    identifier_form=None,
    document_form=None,
    photo_form=None,
    relationship_form=None,
    merge_form=None,
):
    edit_contact_id = request.GET.get("edit_contact")
    edit_address_id = request.GET.get("edit_address")
    edit_identifier_id = request.GET.get("edit_identifier")
    edit_document_id = request.GET.get("edit_document")
    edit_relationship_id = request.GET.get("edit_relationship")

    edit_contact = (
        party.contact_methods.filter(pk=edit_contact_id).first()
        if edit_contact_id
        else None
    )
    edit_address = (
        party.addresses.filter(pk=edit_address_id).first() if edit_address_id else None
    )
    edit_identifier = (
        party.identifiers.filter(pk=edit_identifier_id).first()
        if edit_identifier_id
        else None
    )
    edit_document = (
        party.documents.filter(pk=edit_document_id).first()
        if edit_document_id
        else None
    )
    edit_relationship = (
        party.relationships_from.filter(pk=edit_relationship_id).first()
        if edit_relationship_id
        else None
    )

    active_tab = active_tab or request.GET.get("tab") or "overview"
    loan_history = get_party_loan_history_summary(
        party,
        page_size=20,
        active_page=request.GET.get("active_page"),
        closed_page=request.GET.get("closed_page"),
        sort=request.GET.get("loan_sort", "newest"),
    )
    for kind, other in (("active", "closed"), ("closed", "active")):
        page = loan_history[f"{kind}_page"]
        loan_history[f"{kind}_page_numbers"] = page.paginator.get_elided_page_range(
            page.number,
            on_each_side=1,
            on_ends=1,
        )
        loan_history[f"{kind}_page_url"] = (
            f"?tab=loans&loan_sort={loan_history['sort']}"
            f"&{other}_page={loan_history[f'{other}_page'].number}&{kind}_page="
        )
    identifier_form = identifier_form or PartyIdentifierForm(
        instance=edit_identifier, party=party
    )
    document_form = document_form or PartyDocumentForm(
        instance=edit_document, party=party
    )
    # Both forms contain expires_on; distinct IDs preserve label/error targets.
    identifier_form.auto_id = "identity_%s"
    document_form.auto_id = "document_%s"
    access = request.party_workspace_access
    can_edit_customer = workspace_activity(request.workspace).can_write and any(
        access.can(p) for p in ("contact.edit", "data.edit")
    )
    borrower_sections = (
        ("overview", _("Overview")),
        ("loans", _("Loans")),
        ("kyc", _("Identity and documents")),
    )
    borrower_other_sections = (
        ("contacts", _("Contacts")),
        ("addresses", _("Addresses")),
        ("roles", _("Roles")),
        ("relationships", _("Relationships")),
        ("transactions", _("Transactions")),
        ("activity", _("Notes and activity")),
    )
    if can_edit_customer:
        borrower_other_sections += (("merge", _("Merge")),)
    if active_tab not in dict(borrower_sections + borrower_other_sections):
        active_tab = "overview"
    return {
        "party": party,
        "role_form": PartyRoleForm(),
        "loan_history": loan_history,
        "non_performing_loan_count": (
            count_party_non_performing_loans(party)
            if access.can(LOANS_WORKSPACE_ACTION)
            else 0
        ),
        "active_tab": active_tab,
        "borrower_sections": borrower_sections,
        "borrower_other_sections": borrower_other_sections,
        "borrower_other_section_open": active_tab in dict(borrower_other_sections),
        "photo_form": photo_form or PartyProfilePhotoForm(),
        "gallery_photos": party.photos.order_by("pk"),
        "contact_form": contact_form or PartyContactMethodForm(instance=edit_contact),
        "address_form": address_form or PartyAddressForm(instance=edit_address),
        "identifier_form": identifier_form,
        "document_form": document_form,
        "can_edit_customer": can_edit_customer,
        "can_preview_sandbox_kyc": can_edit_customer
        and sandbox_available(party.workspace_id, request.user.pk),
        "can_start_customer_loan": workspace_activity(request.workspace).can_write
        and access.can("data.view")
        and access.can("data.create"),
        "can_export_customer_loans": access.can("data.view")
        and access.can("report.export"),
        "can_manage_customer_setup": workspace_activity(request.workspace).can_write
        and access.can("workspace.settings.manage"),
        "relationship_form": relationship_form
        or PartyRelationshipForm(instance=edit_relationship, from_party=party),
        "merge_form": merge_form or PartyMergeForm(target_party=party),
        "edit_contact": edit_contact,
        "edit_address": edit_address,
        "edit_identifier": edit_identifier,
        "edit_document": edit_document,
        "edit_relationship": edit_relationship,
    }


def _render_party_detail(request, party, **kwargs):
    communications = timeline(party) if owner(request) else []
    # The newest scheduling or completion event supersedes earlier reminders.
    next_contact = next(
        (
            item.follow_up
            for item in communications
            if item.outcome in ("schedule", "done")
        ),
        None,
    )
    return render(
        request,
        "party/detail.html",
        {
            **_party_detail_context(request, party, **kwargs),
            "communications": communications,
            "next_contact": next_contact,
        },
    )


def _image_file_from_data_uri(image_data):
    if not image_data:
        return None
    if len(image_data) > 14_000_000:
        raise ValueError("Captured image is too large.")
    base64_str = image_data.split(",", 1)[1] if "," in image_data else image_data
    return ContentFile(
        base64.b64decode(base64_str, validate=True),
        name=f"{uuid.uuid4()}.jpg",
    )


@party_action_required("view")
@never_cache
@vary_on_headers("HX-Request", "HX-Target", "HX-History-Restore-Request", "HX-Boosted")
def party_list(request):
    parties, query, status, role_key = _party_queryset_from_request(request)
    contact_filter = request.GET.get("communication", "")
    if owner(request):
        parties = communication_directory(parties, request.workspace, contact_filter)
    elif contact_filter:
        raise PermissionDenied
    access = request.party_workspace_access
    metric_key = request.GET.get("sort")
    if metric_key not in BORROWER_ORDERS:
        metric_key = None
    elif not access.can(LOANS_WORKSPACE_ACTION):
        raise PermissionDenied("Loan access required for financial rankings.")
    overdue_only = request.GET.get("overdue") == "1"
    if overdue_only and not access.can(LOANS_WORKSPACE_ACTION):
        raise PermissionDenied
    if overdue_only or metric_key in ("overdue", "longest"):
        request.borrower_maturities = borrower_maturities(
            request.workspace.pk, parties.order_by().values("pk")
        )
        if overdue_only:
            parties = parties.filter(
                pk__in=[
                    pk for pk, m in request.borrower_maturities.items() if m.overdue
                ]
            )
    export_format = request.GET.get("_export")
    if export_format:
        if overdue_only:
            access.require("report.export")
        return _export_parties(request, parties, export_format, metric_key)
    if metric_key:
        ids, metrics = _rank_borrowers(request, parties, metric_key)
        page_obj = Paginator(ids, 50).get_page(request.GET.get("page"))
        records = {p.pk: p for p in parties.filter(pk__in=page_obj.object_list)}
        page_obj.object_list = [
            records[pk] for pk in page_obj.object_list if pk in records
        ]
        for party in page_obj.object_list:
            party.active_loans, party.rank_value = metrics.get(party.pk, (0, None))
    else:
        page_obj = Paginator(parties, 50).get_page(request.GET.get("page"))

    if access.can(LOANS_WORKSPACE_ACTION):
        summaries = getattr(request, "borrower_maturities", None)
        if summaries is None:
            summaries = borrower_maturities(
                request.workspace.pk, [p.pk for p in page_obj.object_list]
            )
        for party in page_obj.object_list:
            party.maturity = summaries.get(party.pk)
    role_options = (
        PartyRole.objects.filter(status=PartyRole.RoleStatus.ACTIVE)
        .values_list("role_type__key", "role_type__label")
        .distinct()
        .order_by("role_type__label")
    )

    fragment = (
        request.headers.get("HX-Request") == "true"
        and request.headers.get("HX-Target") == "party-results"
        and request.headers.get("HX-History-Restore-Request") != "true"
        and request.headers.get("HX-Boosted") != "true"
    )
    response = render(
        request,
        "party/list.html#results" if fragment else "party/list.html",
        {
            "page_obj": page_obj,
            "query": query,
            "status": status,
            "role_key": role_key,
            "status_choices": Party.PartyStatus.choices,
            "role_options": role_options,
            "loan_orders": (
                BORROWER_ORDERS if access.can(LOANS_WORKSPACE_ACTION) else {}
            ),
            "can_contact": owner(request),
            "metric_key": metric_key,
            "metric_label": BORROWER_ORDERS.get(metric_key),
            "can_export_parties": _can_export_party_data(request)
            and (not (metric_key or overdue_only) or access.can("report.export")),
            "can_import_parties": request.party_workspace_access.can("data.import"),
            "can_create_parties": workspace_activity(request.workspace).can_write
            and any(
                request.party_workspace_access.can(p)
                for p in ("contact.create", "data.create")
            ),
            "can_edit_parties": workspace_activity(request.workspace).can_write
            and any(
                request.party_workspace_access.can(p)
                for p in ("contact.edit", "data.edit")
            ),
            "export_querystring": _party_export_querystring(request),
        },
    )
    if fragment:
        response["X-Rokkad-Fragment"] = "party-results"
    return response


@party_action_required("view")
def party_detail(request, pk):
    party = get_object_or_404(
        party_detail_queryset().prefetch_related(
            "relationships_from__to_party",
            "relationships_to__from_party",
        ),
        pk=pk,
    )

    return _render_party_detail(request, party)


@party_action_required("create")
@never_cache
def party_create(request):
    from .services.creation import create_party_from_form

    form = PartyForm(
        request.POST if request.method == "POST" else None, request.FILES or None
    )
    if request.method == "POST" and form.is_valid():
        party = create_party_from_form(
            form=form,
            workspace_id=request.workspace.pk,
            actor=request.user,
        )
        messages.success(request, _("Customer record created."))
        return redirect(
            "workspace_slug_party_detail",
            workspace_slug=request.workspace.slug,
            pk=party.pk,
        )

    return render(
        request,
        "party/form.html",
        {"form": form, "title": _("Add customer"), "submit_label": _("Save customer")},
    )


@party_action_required("edit")
@never_cache
@transaction.atomic
def party_update(request, pk):
    party = get_object_or_404(Party.objects.select_for_update(), pk=pk)
    previous_photo = party.profile_photo.name or ""
    previous_status = party.status
    form = PartyForm(
        request.POST if request.method == "POST" else None,
        request.FILES or None,
        instance=party,
    )
    if request.method == "POST" and form.is_valid():
        party = form.save(commit=False)
        party.updated_by = request.user
        party.save()
        if party.status != previous_status:
            from apps.orgs.audit import AuditLog

            AuditLog.log(
                "UPDATE",
                user=request.user,
                company=request.workspace,
                content_object=party,
                description="Changed customer status.",
                data={
                    "operation": "PARTY_STATUS_CHANGE",
                    "field": "status",
                    "before": previous_status,
                    "after": party.status,
                },
                request=request,
            )
        from .services.photos import remember_profile_photo

        remember_profile_photo(party, previous_name=previous_photo, actor=request.user)
        messages.success(request, _("Customer record updated."))
        return redirect(
            "workspace_slug_party_detail",
            workspace_slug=request.workspace.slug,
            pk=party.pk,
        )

    return render(
        request,
        "party/form.html",
        {
            "form": form,
            "party": party,
            "title": _("Edit customer"),
            "submit_label": _("Save changes"),
        },
    )


@party_action_required("edit")
def party_role_add(request, pk):
    party = get_object_or_404(Party, pk=pk)
    form = PartyRoleForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            save_role_form(form, party)
            messages.success(request, "Role added.")
        except IntegrityError:
            messages.error(request, "An active role of that type already exists.")
    return redirect(_party_detail_url(request, party))


@party_action_required("edit")
def party_role_end(request, pk, role_pk):
    party = get_object_or_404(Party, pk=pk)
    role = get_object_or_404(PartyRole, pk=role_pk, party=party)
    if request.method == "POST":
        role.status = PartyRole.RoleStatus.ENDED
        role.effective_to = role.effective_to or timezone.localdate()
        role.save(update_fields=["status", "effective_to", "updated_at"])
        messages.success(request, "Role ended.")
    return redirect(_party_detail_url(request, party))


@party_action_required("edit")
@require_POST
@transaction.atomic
def party_profile_photo_update(request, pk):
    from .services.photos import remember_profile_photo

    party = get_object_or_404(Party.objects.select_for_update(), pk=pk)
    previous = party.profile_photo.name or ""
    files = request.FILES.copy()
    image_data = request.POST.get("image_data", "").strip()
    if image_data:
        try:
            files["profile_photo"] = _image_file_from_data_uri(image_data)
        except ValueError, TypeError:
            messages.error(request, "Captured photo could not be processed.")
            return _render_party_detail(request, party, active_tab="overview")
    form = PartyProfilePhotoForm(request.POST, files, instance=party)
    if form.is_valid() and files.get("profile_photo"):
        form.instance.updated_by = request.user
        party = form.save()
        remember_profile_photo(party, previous_name=previous, actor=request.user)
        messages.success(
            request,
            "Photo added and selected as default. Earlier photos remain in the gallery.",
        )
        return redirect(_party_detail_url(request, party, "overview"))
    messages.error(
        request, "Capture a photo or choose a valid image file before saving."
    )
    return _render_party_detail(request, party, active_tab="overview", photo_form=form)


@party_action_required("edit")
@require_POST
def party_profile_photo_remove(request, pk):
    from .services.photos import remove_photo

    party = get_object_or_404(Party, pk=pk)
    remove_photo(party=party, actor=request.user)
    messages.success(
        request, "Photo removed. Another saved photo becomes the default if available."
    )
    return redirect(_party_detail_url(request, party, "overview"))


@party_action_required("edit")
@require_POST
def party_photo_default(request, pk, photo_pk):
    from .services.photos import choose_photo

    photo = get_object_or_404(
        PartyPhoto, pk=photo_pk, party_id=pk, workspace=request.workspace
    )
    choose_photo(party=photo.party, photo_id=photo.pk, actor=request.user)
    messages.success(request, "Default customer photo updated.")
    return redirect(_party_detail_url(request, photo.party, "overview"))


@party_action_required("edit")
@require_POST
def party_gallery_photo_remove(request, pk, photo_pk):
    from .services.photos import remove_photo

    photo = get_object_or_404(
        PartyPhoto, pk=photo_pk, party_id=pk, workspace=request.workspace
    )
    remove_photo(party=photo.party, photo_id=photo.pk, actor=request.user)
    messages.success(request, "Photo removed from the gallery.")
    return redirect(_party_detail_url(request, photo.party, "overview"))


@never_cache
@party_action_required("view")
def party_gallery_photo(request, pk, photo_pk):
    photo = get_object_or_404(
        PartyPhoto, pk=photo_pk, party_id=pk, workspace=request.workspace
    )
    return _private_party_file(photo.file, image=True)


@party_action_required("edit")
@require_POST
def party_contact_save(request, pk, contact_pk=None):
    party = get_object_or_404(Party, pk=pk)
    instance = None
    if contact_pk is not None:
        instance = get_object_or_404(PartyContactMethod, pk=contact_pk, party=party)
    form = PartyContactMethodForm(request.POST, instance=instance)
    if form.is_valid():
        try:
            _save_contact_form(form, party, actor=request.user)
            messages.success(request, "Contact saved.")
            return redirect(_party_detail_url(request, party, "contacts"))
        except IntegrityError:
            form.add_error(None, "A primary contact of this type already exists.")
    messages.error(request, "Contact could not be saved.")
    return _render_party_detail(
        request,
        party,
        active_tab="contacts",
        contact_form=form,
    )


@party_action_required("edit")
@require_POST
def party_contact_delete(request, pk, contact_pk):
    party = get_object_or_404(Party, pk=pk)
    contact = get_object_or_404(PartyContactMethod, pk=contact_pk, party=party)
    from .services.contact_details import delete_contact

    try:
        delete_contact(party=party, contact_id=contact.pk, actor=request.user)
    except ValidationError as exc:
        messages.error(request, "; ".join(exc.messages))
    else:
        messages.success(request, "Contact deleted.")
    return redirect(_party_detail_url(request, party, "contacts"))


@party_action_required("edit")
@require_POST
def party_address_save(request, pk, address_pk=None):
    party = get_object_or_404(Party, pk=pk)
    instance = None
    if address_pk is not None:
        instance = get_object_or_404(PartyAddress, pk=address_pk, party=party)
    form = PartyAddressForm(request.POST, instance=instance)
    if form.is_valid():
        try:
            _save_address_form(form, party, actor=request.user)
            messages.success(request, "Address saved.")
            return redirect(_party_detail_url(request, party, "addresses"))
        except IntegrityError:
            form.add_error(None, "A default address of this type already exists.")
    messages.error(request, "Address could not be saved.")
    return _render_party_detail(
        request,
        party,
        active_tab="addresses",
        address_form=form,
    )


@party_action_required("edit")
@require_POST
def party_address_delete(request, pk, address_pk):
    party = get_object_or_404(Party, pk=pk)
    address = get_object_or_404(PartyAddress, pk=address_pk, party=party)
    from .services.contact_details import delete_address

    delete_address(party=party, address_id=address.pk, actor=request.user)
    messages.success(request, "Address deleted.")
    return redirect(_party_detail_url(request, party, "addresses"))


@party_action_required("edit")
@require_POST
def party_identifier_save(request, pk, identifier_pk=None):
    party = get_object_or_404(Party, pk=pk)
    instance = None
    if identifier_pk is not None:
        instance = get_object_or_404(PartyIdentifier, pk=identifier_pk, party=party)
    form = PartyIdentifierForm(request.POST, instance=instance, party=party)
    if form.is_valid():
        save_identifier_form(form, party)
        messages.success(request, "Identifier saved.")
        return redirect(_party_detail_url(request, party, "kyc"))
    messages.error(request, "Identifier could not be saved.")
    return _render_party_detail(
        request,
        party,
        active_tab="kyc",
        identifier_form=form,
    )


@party_action_required("edit")
@require_POST
def party_identifier_delete(request, pk, identifier_pk):
    party = get_object_or_404(Party, pk=pk)
    identifier = get_object_or_404(PartyIdentifier, pk=identifier_pk, party=party)
    identifier.delete()
    messages.success(request, "Identifier deleted.")
    return redirect(_party_detail_url(request, party, "kyc"))


@party_action_required("edit")
@require_POST
def party_document_save(request, pk, document_pk=None):
    party = get_object_or_404(Party, pk=pk)
    instance = None
    if document_pk is not None:
        instance = get_object_or_404(PartyDocument, pk=document_pk, party=party)
    form = PartyDocumentForm(
        request.POST, request.FILES, instance=instance, party=party
    )
    if form.is_valid():
        document = form.save(commit=False)
        document.party = party
        document.save()
        messages.success(request, "Document saved.")
        return redirect(_party_detail_url(request, party, "kyc"))
    messages.error(request, "Document could not be saved.")
    return _render_party_detail(
        request,
        party,
        active_tab="kyc",
        document_form=form,
    )


@party_action_required("edit")
@require_POST
def party_document_delete(request, pk, document_pk):
    party = get_object_or_404(Party, pk=pk)
    document = get_object_or_404(PartyDocument, pk=document_pk, party=party)
    document.delete()
    messages.success(request, "Document deleted.")
    return redirect(_party_detail_url(request, party, "kyc"))


@party_action_required("edit")
@require_POST
def party_relationship_save(request, pk, relationship_pk=None):
    party = get_object_or_404(Party, pk=pk)
    instance = None
    if relationship_pk is not None:
        instance = get_object_or_404(
            PartyRelationship,
            pk=relationship_pk,
            from_party=party,
        )
    form = PartyRelationshipForm(
        request.POST,
        instance=instance,
        from_party=party,
    )
    if form.is_valid():
        save_relationship_form(form, party)
        messages.success(request, "Relationship saved.")
        return redirect(_party_detail_url(request, party, "relationships"))
    messages.error(request, "Relationship could not be saved.")
    return _render_party_detail(
        request,
        party,
        active_tab="relationships",
        relationship_form=form,
    )


@party_action_required("edit")
@require_POST
def party_relationship_delete(request, pk, relationship_pk):
    party = get_object_or_404(Party, pk=pk)
    relationship = get_object_or_404(
        PartyRelationship,
        pk=relationship_pk,
        from_party=party,
    )
    relationship.delete()
    messages.success(request, "Relationship deleted.")
    return redirect(_party_detail_url(request, party, "relationships"))


@party_action_required("edit")
@require_POST
def party_merge(request, pk):
    party = get_object_or_404(Party, pk=pk)
    form = PartyMergeForm(request.POST, target_party=party)
    if form.is_valid():
        source = form.cleaned_data["source_party"]
        try:
            result = merge_parties(target=party, source=source, actor=request.user)
            message = (
                f"Merged {source.display_name} into {party.display_name}. "
                f"Moved {result.contacts_moved} contacts, {result.addresses_moved} "
                f"addresses, {result.identifiers_moved} identifiers, "
                f"{result.documents_moved} documents, {result.loans_moved} loans "
                f"and {result.khata_accounts_moved} Khata accounts."
            )
            if result.skipped:
                message = (
                    f"{message} Some relationship or role duplicates were skipped."
                )
            messages.success(request, message)
            return redirect(_party_detail_url(request, party, "merge"))
        except ValidationError as exc:
            for error in exc.messages:
                form.add_error(None, error)
    messages.error(request, "Party merge could not be completed.")
    return _render_party_detail(
        request,
        party,
        active_tab="merge",
        merge_form=form,
    )


@never_cache
@party_action_required("view")
def party_profile_photo(request, pk):
    party = get_object_or_404(Party, pk=pk, workspace=request.workspace)
    return _private_party_file(party.profile_photo, image=True)


@never_cache
@party_action_required("view")
def party_document_download(request, pk, document_pk):
    document = get_object_or_404(
        PartyDocument,
        pk=document_pk,
        party_id=pk,
        workspace=request.workspace,
    )
    return _private_party_file(document.file)


def _private_party_file(field, *, image=False):
    if not field:
        raise Http404("File unavailable.")
    try:
        source = field.open("rb")
    except FileNotFoundError as exc:
        raise Http404("File unavailable.") from exc
    response = FileResponse(
        source, as_attachment=not image, filename=Path(field.name).name
    )
    # Only ordinary raster photos may render inline; uploaded documents download.
    if image and response["Content-Type"] not in {
        "image/jpeg",
        "image/png",
        "image/gif",
        "image/webp",
    }:
        source.close()
        raise Http404("Unsupported photo format.")
    response["X-Content-Type-Options"] = "nosniff"
    return response
