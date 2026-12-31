"""Bootstrap classes for loan form widgets."""

from django import forms


def _widget_class(widget):
    if isinstance(widget, forms.CheckboxInput):
        return "form-check-input"
    if isinstance(widget, forms.Select):
        return "form-select"
    return "form-control"


def style_form(form):
    for field in form.fields.values():
        field.widget.attrs["class"] = _widget_class(field.widget)


def set_default_form_style(form):
    for field in form.fields.values():
        field.widget.attrs.setdefault("class", _widget_class(field.widget))
    return form
