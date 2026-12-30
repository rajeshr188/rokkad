from django import template
from apps.orgs.templatetags.orgs_tags import navigation_actions
from apps.subscriptions.entitlements import enabled
from apps.tenancy.context import current_workspace_id
from ..reports import display

register = template.Library()
register.filter("jvalue", display)


@register.simple_tag(takes_context=True)
def jewellery_enabled(context, w):
    workspace_id = current_workspace_id()
    if workspace_id is None or getattr(w, "pk", None) != workspace_id:
        return False
    request = context.get("request")
    if getattr(request, "workspace", None) != w:
        return False
    if "data.view" not in navigation_actions(context):
        return False
    # Mobile and desktop menus and the shared directory render in one request.
    if not hasattr(request, "_jewellery_nav"):
        request._jewellery_nav = enabled(w, "jewellery.core")
    return request._jewellery_nav
