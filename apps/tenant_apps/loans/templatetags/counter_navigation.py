from django import template
from django.urls import reverse

from apps.tenant_apps.loans.web.counter_navigation import (
    counter_return,
    with_counter_return,
)

register = template.Library()


@register.simple_tag(takes_context=True)
def counter_url(context, view_name, *args, from_page=False, **kwargs):
    return with_counter_return(
        reverse(view_name, args=args, kwargs=kwargs or None),
        context["request"],
        from_page=from_page,
    )


@register.simple_tag(takes_context=True)
def counter_link(context, url, *, from_page=False):
    return with_counter_return(url, context["request"], from_page=from_page)


@register.simple_tag(takes_context=True)
def counter_back(context):
    request = context["request"]
    return counter_return(request) or reverse(
        "workspace_loans:pawn_loan_list", args=[request.workspace.slug]
    )


@register.simple_tag(takes_context=True)
def counter_loan_list(context):
    request = context["request"]
    origin, separator, query = counter_return(request).partition("?")
    canonical = reverse("workspace_slug_loan_list", args=[request.workspace.slug])
    if origin in {
        canonical,
        reverse("workspace_loans:pawn_loan_list", args=[request.workspace.slug]),
    }:
        return canonical + separator + query
    return ""
