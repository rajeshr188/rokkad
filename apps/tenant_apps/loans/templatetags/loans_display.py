from decimal import Decimal, InvalidOperation
from django import template

register = template.Library()


@register.filter
def report_value(value):
    """Format numeric report cells without interpreting textual loan numbers."""
    return indian_money(value) if isinstance(value, Decimal) else value


@register.filter
def ratio_percent(value):
    """Format an already-resolved ratio, without selecting any lending policy."""
    if value is None or value == "":
        return ""
    try:
        return compact_decimal(Decimal(str(value)) * 100)
    except InvalidOperation, ValueError:
        return ""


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
