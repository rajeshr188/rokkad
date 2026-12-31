from types import SimpleNamespace
from unittest.mock import patch

from django import forms
from django.core.exceptions import ObjectDoesNotExist, PermissionDenied, ValidationError
from django.test import SimpleTestCase

from apps.tenant_apps.loans.web import pawn_read_helpers
from apps.tenant_apps.loans.web.form_styles import set_default_form_style, style_form


class PawnPresentationTests(SimpleTestCase):
    def test_default_styling_preserves_custom_classes_until_explicitly_restyled(self):
        class ExampleForm(forms.Form):
            amount = forms.DecimalField(
                widget=forms.NumberInput(attrs={"class": "cash"})
            )
            confirmed = forms.BooleanField()
            choice = forms.ChoiceField()

        form = ExampleForm()
        self.assertIs(set_default_form_style(form), form)
        self.assertEqual(form["amount"].field.widget.attrs["class"], "cash")
        self.assertEqual(
            form["confirmed"].field.widget.attrs["class"], "form-check-input"
        )
        self.assertEqual(form["choice"].field.widget.attrs["class"], "form-select")
        style_form(form)
        self.assertEqual(form["amount"].field.widget.attrs["class"], "form-control")

    def test_unavailable_balance_is_not_zero_and_access_denials_propagate(self):
        loan = SimpleNamespace(pk=7)
        with patch.object(pawn_read_helpers, "get_pawn_loan_balance") as read:
            for error in (
                ObjectDoesNotExist(),
                ValidationError("Missing"),
                ValueError(),
            ):
                with self.subTest(error=type(error).__name__):
                    read.side_effect = error
                    self.assertIsNone(pawn_read_helpers.balance_for_display(loan))
            read.side_effect = PermissionDenied
            with self.assertRaises(PermissionDenied):
                pawn_read_helpers.balance_for_display(loan)
