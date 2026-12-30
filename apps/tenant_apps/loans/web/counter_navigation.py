"""Workspace-local navigation context; never an authority or financial input."""

from functools import wraps
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from django.urls import resolve, reverse, Resolver404

FILTERS = {
    "q",
    "sort",
    "borrower",
    "borrower_q",
    "state",
    "performance",
    "records",
    "license",
    "series",
    "ticket",
    "metal",
    "loan_date_from",
    "loan_date_to",
    "page",
    "queue",
    "period",
    "start",
    "end",
    "section",
    "amounts",
    "view",
    "work",
}
RELEASE_LIST_FILTERS = {"q", "kind", "status", "date_from", "date_to", "page", "sort"}


def counter_return(request, *, from_page=False):
    workspace = request.workspace
    candidate = (
        request.get_full_path()
        if from_page
        else (request.GET.get("return_to") or request.POST.get("return_to", ""))
    )
    if (
        not candidate
        or len(candidate) > 4096
        or any(ord(c) < 32 for c in candidate)
        or "\\" in candidate
    ):
        return ""
    # A directory page can have hundreds of links back to the same search.
    # Keep only the last validation on this request, scoped to its Workspace.
    key = workspace.slug, candidate
    previous = getattr(request, "_validated_counter_return", None)
    if previous is not None and previous[0] == key:
        return previous[1]
    result = _validated_return(workspace, candidate)
    request._validated_counter_return = (key, result)
    return result


def _validated_return(workspace, candidate):
    try:
        parts = urlsplit(candidate)
    except ValueError:
        return ""
    allowed = {
        reverse("workspace_slug_loan_list", args=[workspace.slug]),
        reverse("workspace_loans:pawn_loan_list", args=[workspace.slug]),
        reverse("workspace_loans:overdue_payments", args=[workspace.slug]),
        reverse("workspace_slug_dashboard", args=[workspace.slug]),
    }
    if parts.scheme or parts.netloc:
        return ""
    if parts.path == reverse(
        "workspace_loans:pawn_release_list", args=[workspace.slug]
    ):
        query = urlencode(
            [
                (key, value)
                for key, value in parse_qsl(parts.query)
                if key in RELEASE_LIST_FILTERS
            ]
        )
        return urlunsplit(("", "", parts.path, query, ""))
    if parts.path == reverse("workspace_loans:live_rate_impact", args=[workspace.slug]):
        fields = {"gold", "silver", "decline", "metal", "band", "above", "page"}
        query = urlencode([(k, v) for k, v in parse_qsl(parts.query) if k in fields])
        return urlunsplit(("", "", parts.path, query, ""))
    if parts.path not in allowed:
        return _register_review_return(parts, workspace.slug)
    query = urlencode(
        [
            (k, v)
            for k, v in parse_qsl(parts.query, keep_blank_values=True)
            if k in FILTERS and (v or k == "state") and (k != "section" or v == "full")
        ]
    )
    return parts.path + ("?" + query if query else "")


def _register_review_return(parts, workspace_slug):
    query = dict(parse_qsl(parts.query))
    if query.get("check_tickets") != "1":
        return ""
    try:
        match = resolve(parts.path)
    except Resolver404:
        return ""
    if (
        match.view_name != "workspace_loans:series_update"
        or match.kwargs.get("workspace_slug") != workspace_slug
    ):
        return ""
    page = query.get("ticket_issue_page", "")
    review_query = {"check_tickets": "1"}
    if page.isascii() and page.isdecimal() and len(page) <= 9:
        review_query["ticket_issue_page"] = page
    return urlunsplit(
        parts._replace(query=urlencode(review_query), fragment="ticket-review")
    )


def with_counter_return(url, request, *, from_page=False):
    origin = counter_return(request, from_page=from_page)
    if not origin:
        return url
    parts = urlsplit(url)
    query = [(k, v) for k, v in parse_qsl(parts.query) if k != "return_to"]
    return urlunsplit(parts._replace(query=urlencode([*query, ("return_to", origin)])))


def preserve_counter_return(view):
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        response = view(request, *args, **kwargs)
        if response.status_code == 302 and counter_return(request):
            destination = urlsplit(response["Location"])
            try:
                match = resolve(destination.path)
            except Resolver404:
                return response
            if (
                not destination.scheme
                and not destination.netloc
                and match.url_name
                in {
                    "pawn_loan_detail",
                    "current_state_detail",
                    "workspace_slug_loan_detail",
                    "pawn_loan_review_disburse",
                    "pawn_loan_record_completed_payout",
                    "pawn_loan_update",
                }
                and match.kwargs.get("workspace_slug") == request.workspace.slug
            ):
                response["Location"] = with_counter_return(
                    response["Location"], request
                )
        return response

    return wrapped
