"""Pawn custody views; existing services own business rules."""

from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import (
    get_object_or_404,
    redirect,
    render,
)
from django.views.decorators.cache import never_cache
from django.urls import reverse
from django.utils.http import content_disposition_header

from apps.tenant_apps.loans.access import (
    LOANS_OWNER_ACTION,
    assert_loans_owner_access,
    loans_owner_required,
    loans_workspace_required,
)
from apps.tenant_apps.loans.filters import (
    PawnPhysicalVerificationSessionFilter,
    PawnStorageLocationFilter,
)
from apps.tenant_apps.loans.web.custody_forms import (
    PawnPhysicalVerificationObservationForm,
    PawnPhysicalVerificationStartForm,
    PawnStorageTransferForm,
)
from apps.tenant_apps.loans.models import (
    PawnCollateralItem,
    PawnCollateralPhoto,
    PawnPhysicalVerificationObservation,
    PawnPhysicalVerificationSession,
    PawnStorageLocation,
)
from apps.tenant_apps.loans.selectors.physical_verification import (
    get_physical_verification_detail,
    packet_counts,
    packet_page,
    vault_stock,
)
from apps.tenant_apps.loans.services import (
    PawnCollateralMediaError,
    PawnPhysicalVerificationError,
    record_physical_verification_observation,
    render_collateral_label,
    render_storage_location_label,
    start_physical_verification,
)
from apps.tenant_apps.loans.web.pawn_read_helpers import (
    _can_manage_storage,
    _pawn_loan_for_workspace,
)

_PENDING_STORAGE_ITEM_SESSION_KEY = "loans_pending_storage_item"


@loans_workspace_required
@never_cache
def pawn_collateral_photo_document(request, pk, item_pk, photo_pk):
    loan = _pawn_loan_for_workspace(request, pk)
    photo = get_object_or_404(
        PawnCollateralPhoto,
        pk=photo_pk,
        collateral_item_id=item_pk,
        collateral_item__loan=loan,
    )
    with photo.file.open("rb") as photo_file:
        content = photo_file.read()
    response = HttpResponse(content, content_type=photo.mime_type)
    response["Content-Disposition"] = content_disposition_header(
        request.GET.get("inline") != "1",
        photo.original_filename,
    )
    response["X-Content-Type-Options"] = "nosniff"
    return response


@loans_workspace_required
def pawn_collateral_label_pdf(request, pk, item_pk):
    loan = _pawn_loan_for_workspace(request, pk)
    item = get_object_or_404(PawnCollateralItem, pk=item_pk, loan=loan)
    action = request.GET.get("action", "PREVIEW").upper()
    scan_url = request.build_absolute_uri(
        reverse(
            "workspace_loans:pawn_collateral_scan",
            kwargs={
                "workspace_slug": request.loans_workspace.slug,
                "public_id": item.public_id,
            },
        )
    )
    try:
        result = render_collateral_label(
            item.pk,
            qr_target=scan_url,
            action=action,
            actor=request.user,
        )
    except (PawnCollateralMediaError, ValidationError, ValueError) as exc:
        return HttpResponse(str(exc), status=409)
    response = HttpResponse(result.content, content_type="application/pdf")
    response["Content-Disposition"] = content_disposition_header(
        False, f"{loan.loan_number}-{item.public_id}-label.pdf"
    )
    return response


@loans_workspace_required
def pawn_collateral_scan(request, public_id):
    item = get_object_or_404(
        PawnCollateralItem.objects.select_related("loan"),
        public_id=public_id,
        loan__workspace=request.loans_workspace,
    )
    verification = request.GET.get("verification")
    if verification:
        assert_loans_owner_access(request)
        session = get_object_or_404(
            PawnPhysicalVerificationSession,
            public_id=verification,
            workspace=request.loans_workspace,
        )
        return redirect(
            f"{reverse('workspace_loans:pawn_physical_verification_detail', kwargs={'workspace_slug': request.loans_workspace.slug, 'pk': session.pk})}?item={item.pk}"
        )
    if _can_manage_storage(request) and item.custody_state == "IN_VAULT":
        request.session[_PENDING_STORAGE_ITEM_SESSION_KEY] = {
            "workspace_id": request.loans_workspace.pk,
            "item_public_id": str(item.public_id),
        }
    return redirect(
        f"{reverse('workspace_slug_loan_detail', kwargs={'workspace_slug': request.loans_workspace.slug, 'pk': item.loan_id})}#collateral-{item.public_id}"
    )


@loans_owner_required
def pawn_storage_location_list(request):
    locations = (
        PawnStorageLocation.objects.filter(workspace=request.loans_workspace)
        .select_related(
            "parent",
            "parent__parent",
            "parent__parent__parent",
            "parent__parent__parent__parent",
        )
        .annotate(current_item_count=Count("current_collateral_items"))
        .order_by(
            "level",
            "code",
            "pk",
        )
    )
    location_filter = PawnStorageLocationFilter(
        request.GET,
        queryset=locations,
        workspace=request.loans_workspace,
    )
    page_obj = Paginator(location_filter.qs, 50).get_page(request.GET.get("page"))
    return render(
        request,
        "loans/storage/location_list.html",
        {
            "location_filter": location_filter,
            "locations": page_obj.object_list,
            "page_obj": page_obj,
        },
    )


@loans_owner_required
def pawn_storage_location_label(request, pk):
    location = get_object_or_404(
        PawnStorageLocation,
        pk=pk,
        workspace=request.loans_workspace,
    )
    qr_target = request.build_absolute_uri(
        reverse(
            "workspace_loans:pawn_storage_location_scan",
            kwargs={
                "workspace_slug": request.loans_workspace.slug,
                "public_id": location.public_id,
            },
        )
    )
    content = render_storage_location_label(location, qr_target=qr_target)
    response = HttpResponse(content, content_type="application/pdf")
    response["Content-Disposition"] = content_disposition_header(
        False, f"storage-{location.code}.pdf"
    )
    return response


@loans_owner_required
def pawn_storage_location_scan(request, public_id):
    location = get_object_or_404(
        PawnStorageLocation,
        public_id=public_id,
        workspace=request.loans_workspace,
        is_active=True,
    )
    item_public_id = request.GET.get("item")
    verification = request.GET.get("verification")
    if verification:
        session = get_object_or_404(
            PawnPhysicalVerificationSession,
            public_id=verification,
            workspace=request.loans_workspace,
        )
        query = f"?location={location.pk}"
        if item_public_id:
            item = get_object_or_404(
                PawnCollateralItem,
                public_id=item_public_id,
                loan__workspace=request.loans_workspace,
            )
            query += f"&item={item.pk}"
        return redirect(
            f"{reverse('workspace_loans:pawn_physical_verification_detail', kwargs={'workspace_slug': request.loans_workspace.slug, 'pk': session.pk})}{query}"
        )
    if location.level not in {
        PawnStorageLocation.Level.BOX,
        PawnStorageLocation.Level.SLOT,
    }:
        messages.info(request, "Collateral can only be placed in a Box or Slot.")
        return redirect(
            "workspace_loans:pawn_storage_location_list",
            workspace_slug=request.loans_workspace.slug,
        )
    if item_public_id:
        item = get_object_or_404(
            PawnCollateralItem,
            public_id=item_public_id,
            loan__workspace=request.loans_workspace,
        )
        return redirect(
            f"{reverse('workspace_loans:pawn_collateral_storage_transfer', kwargs={'workspace_slug': request.loans_workspace.slug, 'pk': item.loan_id, 'item_pk': item.pk})}?destination={location.pk}"
        )
    pending = request.session.get(_PENDING_STORAGE_ITEM_SESSION_KEY, {})
    if (
        _can_manage_storage(request)
        and pending.get("workspace_id") == request.loans_workspace.pk
        and pending.get("item_public_id")
    ):
        item = PawnCollateralItem.objects.filter(
            public_id=pending["item_public_id"],
            loan__workspace=request.loans_workspace,
            custody_state="IN_VAULT",
        ).first()
        if item is not None:
            return redirect(
                f"{reverse('workspace_loans:pawn_collateral_storage_transfer', kwargs={'workspace_slug': request.loans_workspace.slug, 'pk': item.loan_id, 'item_pk': item.pk})}?destination={location.pk}"
            )
        request.session.pop(_PENDING_STORAGE_ITEM_SESSION_KEY, None)
    messages.info(
        request, "Scan an in-vault collateral item before scanning its destination."
    )
    return redirect(
        "workspace_loans:pawn_storage_location_list",
        workspace_slug=request.loans_workspace.slug,
    )


@loans_owner_required
def vault_packets(request):
    from ..services.storage_operations import (
        packet_token,
        update_packets,
        PawnStorageError,
    )

    operation = request.POST.get("operation")
    transfer = PawnStorageTransferForm(
        request.POST if operation == "place" else None,
        workspace=request.loans_workspace,
    )
    if operation in ("place", "group"):
        try:
            grouping = operation == "group"
            if grouping or transfer.is_valid():
                update_packets(
                    workspace=request.loans_workspace,
                    actor=request.user,
                    tokens=request.POST.getlist("packets"),
                    destination_id=(
                        None if grouping else transfer.cleaned_data["destination"].pk
                    ),
                    reason="" if grouping else transfer.cleaned_data["reason"],
                    assignments=(
                        {
                            int(k[6:]): int(v)
                            for k, v in request.POST.items()
                            if k.startswith("group_")
                        }
                        if grouping
                        else None
                    ),
                )
                messages.success(request, "Packet details saved.")
                return redirect(
                    "workspace_loans:vault_packets",
                    workspace_slug=request.loans_workspace.slug,
                )
        except (ValueError, ValidationError, PawnStorageError) as exc:
            messages.error(request, str(exc))
    ticket = request.GET.get("ticket", "").strip()
    totals, stock = vault_stock(request.loans_workspace, group=request.GET.get("stock"))
    if ticket:
        stock = stock.filter(
            Q(loan__loan_number__icontains=ticket) | Q(description__icontains=ticket)
        )
    if request.GET.get("box"):
        stock = stock.filter(current_storage_location__code=request.GET["box"])
    selected = request.GET.get("loan", "")
    if selected:
        stock = (
            stock.filter(loan_id=int(selected))
            if selected.isdecimal() and len(selected) < 19
            else stock.none()
        )
    # Page the packet keys first. Joining loan, licence, series and storage
    # before DISTINCT makes counting the whole vault needlessly expensive.
    order = {"location": "current_storage_location__code", "item": "description"}.get(
        request.GET.get("sort"), "loan__loan_number"
    )
    representatives = (
        stock.order_by("loan_id", "packet_number", "pk")
        .distinct("loan_id", "packet_number")
        .values_list("pk", flat=True)
    )
    ordered = stock.filter(pk__in=representatives).order_by(
        order, "loan_id", "packet_number", "pk"
    )
    page = Paginator(ordered, 25).get_page(request.GET.get("stock_page"))
    packets = {(item.loan_id, item.packet_number): item for item in page}
    for item in packets.values():
        item.articles = []
    for article in (
        PawnCollateralItem.objects.filter(
            workspace=request.loans_workspace,
            loan_id__in={key[0] for key in packets},
            custody_state="IN_VAULT",
        )
        .select_related("current_storage_location")
        .order_by("pk")
    ):
        packet = packets.get((article.loan_id, article.packet_number))
        if packet:
            packet.articles.append(article)
    for item in packets.values():
        item.token = packet_token(item.articles)
    return render(
        request,
        "loans/verification/storage.html",
        {
            "boxes": PawnStorageLocation.objects.filter(
                workspace=request.loans_workspace,
                is_active=True,
                level__in=["BOX", "SLOT"],
            ).order_by("code"),
            "stock_totals": totals,
            "stock_page": page,
            "stock_orders": {
                "": "Ticket number",
                "location": "Location",
                "item": "Article name",
            },
            "transfer": transfer,
            "selected": selected,
            "ticket": ticket,
        },
    )


@loans_owner_required
def pawn_physical_verification_list(request):
    # Preserve existing loan placement links and forms from before the split.
    if request.POST.get("operation") or any(
        key in request.GET for key in ("stock", "loan", "stock_page", "ticket")
    ):
        return vault_packets(request)
    form = PawnPhysicalVerificationStartForm(
        request.POST or None, workspace=request.loans_workspace
    )
    if request.method == "POST" and form.is_valid():
        try:
            session = start_physical_verification(
                scope_location_id=getattr(
                    form.cleaned_data["scope_location"], "pk", None
                ),
                license_id=getattr(form.cleaned_data["license"], "pk", None),
                series_id=getattr(form.cleaned_data["series"], "pk", None),
                counter_ids=form.cleaned_data["counters"],
                blind=form.cleaned_data["blind"],
                zones=form.selected_zones(),
                actor=request.user,
            )
        except (PawnPhysicalVerificationError, ValidationError, ValueError) as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, "Physical-verification scope frozen.")
            return redirect(
                "workspace_loans:pawn_physical_verification_detail",
                workspace_slug=request.loans_workspace.slug,
                pk=session.pk,
            )
    sessions = (
        PawnPhysicalVerificationSession.objects.filter(
            workspace=request.loans_workspace
        )
        .select_related(
            "scope_location",
            "scope_series",
            "scope_license",
            "scope_location__parent",
            "scope_location__parent__parent",
            "scope_location__parent__parent__parent",
            "scope_location__parent__parent__parent__parent",
            "started_by",
            "completed_by",
        )
        .defer("signed_report", "count_events", "count_policy")
        .annotate(expected_item_count=Count("expectations"))
        .order_by(
            "-started_at",
            "-pk",
        )
    )
    session_filter = PawnPhysicalVerificationSessionFilter(
        request.GET,
        queryset=sessions,
        workspace=request.loans_workspace,
    )
    active = sessions.filter(status="OPEN").first()
    filtered = session_filter.qs
    if request.GET.get("sort") == "oldest":
        filtered = filtered.order_by("started_at", "pk")
    page_obj = Paginator(filtered, 50).get_page(request.GET.get("page"))
    return render(
        request,
        "loans/verification/session_list.html",
        {
            "form": form,
            "session_filter": session_filter,
            "session_orders": {"": "Newest first", "oldest": "Oldest first"},
            "sessions": page_obj.object_list,
            "page_obj": page_obj,
            "active": active,
            "progress": _packet_progress(active) if active else {},
        },
    )


def _packet_progress(session, rows=None):
    counts = packet_counts(session, rows)
    counts["checked"] = counts.get("expected", 0) - counts.get("pending", 0)
    return counts


def _scan_packets(request, rows, code=None):
    from urllib.parse import urlsplit
    from django.urls import Resolver404, resolve

    if code is None:
        code = request.POST.get("scan", "").strip()
    items = PawnCollateralItem.objects.filter(
        workspace=request.loans_workspace, custody_state="IN_VAULT"
    ).select_related("loan__license", "loan__series", "current_storage_location")
    if rows is not None:
        items = items.filter(pk__in=rows.values("collateral_item_id"))
    if code.startswith(("/", "https://", "http://")):
        url = urlsplit(code)
        if url.netloc and url.netloc != request.get_host():
            raise ValueError("Use a label from this site.")
        try:
            match = resolve(url.path)
        except Resolver404:
            raise ValueError("Unrecognized label.") from None
        if match.kwargs.get("workspace_slug") != request.loans_workspace.slug:
            raise ValueError("Use a label for this workspace.")
        if match.url_name == "pawn_collateral_scan":
            items = items.filter(public_id=match.kwargs["public_id"])
        elif match.url_name == "pawn_loan_detail":
            items = items.filter(loan_id=match.kwargs["pk"])
        else:
            raise ValueError("Scan a loan or article label.")
    else:
        if not code or len(code) > 96:
            raise ValueError("Enter an exact ticket.")
        items = items.filter(loan__loan_number__iexact=code)
    choices = list(
        items.order_by("loan_id", "packet_number", "pk").distinct(
            "loan_id", "packet_number"
        )[:51]
    )
    if not choices or len(choices) > 50:
        raise ValueError("Check the ticket and register. No unique stock match.")
    return choices


def _count_report(request, session):
    from hashlib import sha256
    from django.core.signing import BadSignature
    from ..services.verification_report import verified_count

    if session.status != "COMPLETED" or not session.signed_report:
        raise PermissionDenied
    try:
        report = verified_count(session)
    except BadSignature:
        return HttpResponse("Report signature could not be verified.", status=409)
    if request.GET["report"] == "download":
        response = HttpResponse(session.signed_report, content_type="text/plain")
        response["Content-Disposition"] = content_disposition_header(
            True, f"vault-count-{session.public_id}.signed.txt"
        )
        return response
    return render(
        request,
        "loans/verification/report.html",
        {
            "report": report,
            "restored": bool(session.count_policy.get("restore")),
            "fingerprint": sha256(session.signed_report.encode("ascii")).hexdigest(),
        },
    )


def _count_tasks(session, actor):
    pending = {
        pk: event
        for pk, event in session.recounts.items()
        if event["kind"] == "assign" and event["reviewer"] == actor.pk
    }
    return session.observations.filter(pk__in=pending).select_related(
        "collateral_item__loan"
    )


@never_cache
@loans_workspace_required
def pawn_physical_verification_detail(request, pk):
    access = request.loans_workspace_access
    owner = access.can(LOANS_OWNER_ACTION)
    sessions = PawnPhysicalVerificationSession.objects.select_related(
        "scope_location"
    ).filter(workspace=request.loans_workspace)
    if owner:
        session = get_object_or_404(sessions, pk=pk)
    else:
        # Missing and unassigned counts must look identical to a counter.
        session = sessions.filter(pk=pk).first()
        if session is None:
            raise PermissionDenied
    from ..selectors.physical_verification import count_contributions
    from ..services.physical_verification import (
        assigned_expectations,
        can_count,
        count_action,
        observe_packet,
        recount_candidates,
    )

    if not can_count(session, access):
        raise PermissionDenied
    rows = None if owner else assigned_expectations(session, access)
    blind = session.blind_active and not owner
    if request.method == "GET" and "report" in request.GET:
        if not owner:
            raise PermissionDenied
        return _count_report(request, session)
    if request.method == "POST" and "count_action" in request.POST:
        try:
            count_action(
                pk,
                actor=request.user,
                action=request.POST["count_action"],
                observation_id=int(request.POST.get("observation") or 0),
                reviewer=int(request.POST.get("reviewer") or 0),
                result=request.POST.get("result"),
                notes=request.POST.get("notes", ""),
                location_id=int(request.POST.get("location") or 0) or None,
            )
        except ValueError as exc:
            messages.error(request, str(exc))
        else:
            messages.success(request, "Count updated.")
        return redirect(request.path)
    if request.method == "GET" and request.GET.get("progress") == "1":
        if blind:
            return JsonResponse({"status": "BLIND"})
        return JsonResponse(
            {
                "status": session.status,
                "pending": (session.expectations if owner else rows)
                .filter(observation__isnull=True)
                .count(),
                "contributions": count_contributions(session, rows),
            }
        )

    packet_context = {}
    if not blind and session.status == "OPEN":
        search = request.GET.get("lookup", "").strip()[:500]
        expected = session.expectations.all() if owner else rows
        if search.startswith(("/", "https://", "http://")):
            try:
                matches = _scan_packets(request, rows, search)
            except ValueError:
                matches = []
            if matches:
                matched = Q()
                for match in matches:
                    matched |= Q(
                        collateral_item__loan_id=match.loan_id,
                        packet_number=match.packet_number,
                    )
                expected = expected.filter(matched)
            else:
                expected = expected.none()
        elif search:
            expected = expected.filter(loan_number_snapshot__icontains=search)
        mode = request.GET.get("show", "pending")
        if mode not in ("pending", "found", "issues"):
            mode = "pending"
        packet_context = {
            "packets": packet_page(expected, mode, request.GET.get("packets")),
            "mode": mode,
            "lookup": search,
        }
        if (
            request.method == "GET"
            and request.headers.get("HX-Target") == "packet-list"
        ):
            packet_context["locations"] = PawnStorageLocation.objects.filter(
                workspace=request.loans_workspace,
                is_active=True,
                level__in=["BOX", "SLOT"],
            ).order_by("code")
            return render(request, "loans/verification/_packets.html", packet_context)

    choices = []
    scanning = request.method == "POST" and "scan" in request.POST
    if scanning:
        try:
            choices = _scan_packets(request, rows)
            selected = request.POST.get("choose")
            item = next((item for item in choices if str(item.pk) == selected), None)
            if not selected and len(choices) == 1:
                item = choices[0]
            if item is not None:
                location = request.POST.get("actual_location")
                if blind and not location:
                    raise ValueError("Choose the physical location.")
                if blind and location == "unassigned":
                    location = None
                if (
                    location
                    and not PawnStorageLocation.objects.filter(
                        pk=int(location),
                        workspace=request.loans_workspace,
                        is_active=True,
                        level__in=["BOX", "SLOT"],
                    ).exists()
                ):
                    raise ValueError("Choose an active location.")
                observe_packet(
                    session.pk,
                    actor=request.user,
                    item_id=item.pk,
                    classification=(
                        "PRESENT" if blind else request.POST.get("result", "FOUND")
                    ),
                    observed_location_id=int(location) if location else None,
                )
                messages.success(
                    request,
                    f"{item.loan.loan_number or 'No ticket'} packet {item.packet_number} recorded. Contents not inspected.",
                )
                return redirect(request.path)
            messages.info(request, "Choose the correct licence, register and packet.")
        except (
            ValueError,
            ValidationError,
            PawnCollateralItem.DoesNotExist,
            PawnStorageLocation.DoesNotExist,
        ) as exc:
            messages.error(request, str(exc))
    zone = (
        None
        if owner
        else session.count_policy.get("zones", {}).get(str(access.membership.pk))
    )
    if blind:
        return render(
            request,
            "loans/verification/blind.html",
            {
                "session": session,
                "choices": choices,
                "zone": zone,
                "locations": PawnStorageLocation.objects.filter(
                    workspace=request.loans_workspace,
                    is_active=True,
                    level__in=["BOX", "SLOT"],
                ).order_by("code"),
            },
        )
    initial = {}
    if request.method == "GET":
        if request.GET.get("item"):
            initial["collateral_item"] = request.GET["item"]
        if request.GET.get("location"):
            initial["observed_location"] = request.GET["location"]
        if request.GET.get("classification") in dict(
            PawnPhysicalVerificationObservation.Classification.choices
        ):
            initial["classification"] = request.GET["classification"]
    form = PawnPhysicalVerificationObservationForm(
        None if scanning else request.POST or None,
        workspace=request.loans_workspace,
        initial=initial,
        ticket=request.GET.get("ticket", "").strip(),
        counter_rows=rows,
    )
    if request.method == "POST" and form.is_valid():
        try:
            record_physical_verification_observation(
                session.pk,
                collateral_item_id=form.cleaned_data["collateral_item"].pk,
                classification=form.cleaned_data["classification"],
                observed_location_id=(
                    form.cleaned_data["observed_location"].pk
                    if form.cleaned_data.get("observed_location")
                    else None
                ),
                notes=form.cleaned_data.get("notes", ""),
                actor=request.user,
            )
        except (PawnPhysicalVerificationError, ValidationError, ValueError) as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, "Immutable verification observation recorded.")
            return redirect(
                "workspace_loans:pawn_physical_verification_detail",
                workspace_slug=request.loans_workspace.slug,
                pk=session.pk,
            )
    detail = get_physical_verification_detail(
        session,
        page=request.GET.get("page"),
        results=request.GET.get("results"),
        pending=request.GET.get("pending") == "1",
        discrepancies=request.GET.get("issues") == "1",
        rows=rows,
    )
    recounts = session.recounts
    reviewers = (
        recount_candidates(session)
        if owner and session.status == "OPEN" and session.counter_membership_ids
        else {}
    )
    for row in detail.observation_rows:
        row.observation.can_waive = bool(
            recounts.get(row.observation.pk, {}).get("kind") == "assign"
            and owner
            and not (set(reviewers) - {row.observation.recorded_by_id})
        )
        row.observation.recount = recounts.get(row.observation.pk)
    return render(
        request,
        "loans/verification/session_detail.html",
        {
            "session": session,
            "detail": detail,
            "form": form,
            "is_count_owner": owner,
            "zone": zone,
            "tasks": _count_tasks(session, request.user),
            "reviewers": reviewers.items(),
            "needs_recount": any(
                event["kind"] == "assign" for event in recounts.values()
            ),
            "contributions": (
                count_contributions(session, rows)
                if session.counter_membership_ids
                else []
            ),
            "count_link": request.build_absolute_uri(request.path),
            **packet_context,
            "packet_counts": _packet_progress(session, rows),
            "choices": choices,
            "locations": form.fields["observed_location"].queryset,
        },
    )
