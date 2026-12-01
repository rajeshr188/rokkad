from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from django import template
from django.conf import settings

register = template.Library()


@register.simple_tag
def uses_single_loan_entry(workspace):
    from apps.tenant_apps.loans.current_state_rollout import (
        current_state_lending_enabled,
    )

    return current_state_lending_enabled(workspace)


@register.simple_tag
def uses_business_workbook(workspace):
    from apps.tenant_apps.loans.current_state_rollout import (
        workspace_uses_current_lending,
    )

    return settings.SIMPLE_BUSINESS_EXCHANGE_ENABLED and workspace_uses_current_lending(
        workspace
    )


@register.filter
def report_value(value):
    """Format numeric report cells without interpreting textual loan numbers."""
    return indian_money(value) if isinstance(value, Decimal) else value


@register.filter
def ratio_percent(value, places=4):
    """Format an already-resolved ratio, without selecting any lending policy."""
    if value is None or value == "":
        return ""
    try:
        percentage = Decimal(str(value)) * 100
        return compact_decimal(
            percentage.quantize(Decimal(1).scaleb(-int(places)), rounding=ROUND_HALF_UP)
        )
    except InvalidOperation, ValueError, TypeError:
        return ""


@register.filter
def compact_percent_text(value):
    """Display known percent/source text without changing its signed snapshot."""
    if not isinstance(value, str):
        return value
    number, separator, suffix = value.partition("%")
    if not separator or (suffix and not suffix.startswith(" monthly;")):
        return value
    try:
        number = Decimal(number)
    except InvalidOperation:
        return value
    if not number.is_finite():
        return value
    return f"{compact_decimal(number)}%{suffix}"


@register.filter
def actor_label(user):
    """Describe the recorded actor, never substitute the viewer or owner."""
    if user is None:
        return "Not recorded (legacy/import or system action)"
    name = user.get_full_name().strip()
    email = getattr(user, "email", "").strip()
    return (
        f"{name} ({email})" if name and email else name or email or user.get_username()
    )


@register.filter
def indian_money(value):
    """Display rupees using lakh/crore grouping, preserving any actual paise."""
    if value is None or value == "":
        return ""
    from apps.tenant_apps.loans.documents.display import display_money

    try:
        return display_money(value, grouping=True)
    except InvalidOperation, ValueError, TypeError:
        return value


@register.filter
def compact_decimal(value):
    if value is None:
        return ""
    try:
        number = Decimal(str(value))
        if not number.is_finite():
            return ""
        text = format(number, "f")
        return text.rstrip("0").rstrip(".") if "." in text else text
    except InvalidOperation, ValueError:
        return value
