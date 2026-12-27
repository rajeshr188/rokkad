from django import template
from apps.subscriptions.entitlements import enabled
from apps.tenancy.context import current_workspace_id
from ..reports import display

register = template.Library()
register.filter("jvalue", display)


@register.simple_tag
def jewellery_enabled(w):
    return w and current_workspace_id() == w.pk and enabled(w, "jewellery.core")
