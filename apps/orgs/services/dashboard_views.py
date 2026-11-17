"""Dashboard presentation choices; never permission or calculation authority."""

from urllib.parse import urlencode

DASHBOARD_VIEWS = {
    "today": ("Today", "What needs attention today?", "queues"),
    "business": ("Business overview", "How is the business performing?", "overview"),
    "risk": ("Loan health", "Where does the portfolio need attention?", "health"),
}


def dashboard_presentation(query, *, role_name, can_view_business=True):
    section = query.get("section", "")
    if section not in ("", "queues", "overview", "health", "full"):
        raise ValueError("Unknown dashboard section.")
    explicit = query.get("view")
    if explicit is not None and explicit not in DASHBOARD_VIEWS:
        raise ValueError("Unknown dashboard view.")
    legacy_view = {"queues": "today", "overview": "business", "health": "risk"}.get(
        section
    )
    selected = explicit or legacy_view
    if not selected:
        selected = (
            "today"
            if query.get("queue")
            else (
                "business"
                if can_view_business and role_name in ("Owner", "Admin", "Superuser")
                else "today"
            )
        )
    if legacy_view and legacy_view != selected:
        raise ValueError("Dashboard section does not match the selected view.")
    label, description, fragment = DASHBOARD_VIEWS[selected]
    period = {key: query[key] for key in ("period", "start", "end") if key in query}
    period.setdefault("period", "month")
    params = {"view": selected, **period}
    if section == "full":
        params["section"] = "full"
    return {
        "dashboard_view": selected,
        "dashboard_view_label": label,
        "dashboard_description": description,
        "dashboard_fragment": fragment,
        "dashboard_full": section == "full",
        "dashboard_query": urlencode(params),
        "dashboard_tabs": tuple(
            {
                "key": key,
                "label": values[0],
                "query": urlencode({**params, "view": key}),
                "selected": key == selected,
            }
            for key, values in DASHBOARD_VIEWS.items()
            if key != "business" or can_view_business
        ),
    }
