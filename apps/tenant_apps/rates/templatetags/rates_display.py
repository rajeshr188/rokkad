from django import template
from django.utils import timezone

from apps.tenancy.context import current_workspace_id
from apps.tenant_apps.rates.facade import get_current_workspace_quotes
from apps.tenant_apps.rates.models import Rate

register = template.Library()


@register.simple_tag(takes_context=True)
def buying_price_rows(context):
    workspace = getattr(context.get("request"), "workspace", None)
    if workspace is None or workspace.pk != current_workspace_id():
        return ()
    quotes = context.get("workspace_buying_quotes")
    if quotes is None:
        quotes = get_current_workspace_quotes()
    today = timezone.localdate()
    return [
        {
            "metal": metal,
            "label": label,
            "quote": quote,
            "is_today": quote is not None
            and timezone.localdate(quote.effective_at) == today,
        }
        for metal, label in Rate.Metal.choices
        if (quote := quotes.get(metal)) is not None or metal != Rate.Metal.BRONZE
    ]
