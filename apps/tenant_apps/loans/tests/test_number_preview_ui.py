from datetime import date
from types import SimpleNamespace
from unittest.mock import patch

from django import forms
from django.test import SimpleTestCase

from apps.tenant_apps.loans.domain.series_numbering import TicketRegister
from apps.tenant_apps.loans.web.pawn_draft_actions import _pawn_number_preview_context


class SelectedNumberPreviewTests(SimpleTestCase):
    def form(self, data=None, initial=None):
        form = forms.Form(data=data, initial=initial)
        field = forms.ChoiceField(choices=[("1", "A"), ("2", "B")])
        field.queryset = [SimpleNamespace(pk=1), SimpleNamespace(pk=2)]
        form.fields["series"] = field
        return form

    def preview(self, series, kind, *, current_state=False):
        return {"value": "A-00001"} if series.pk == 1 else {"error": "Series exhausted"}

    @patch("apps.tenant_apps.loans.web.pawn_draft_actions._safe_preview")
    def test_initial_bound_empty_and_invalid_selection(self, preview):
        preview.side_effect = self.preview
        cases = [
            (self.form(initial={"series": "1"}), {"value": "A-00001"}),
            (
                self.form(data={"series": "2"}, initial={"series": "1"}),
                {"error": "Series exhausted"},
            ),
            (self.form(data={"series": ""}), None),
            (self.form(data={"series": "999"}), None),
        ]
        for form, expected in cases:
            with self.subTest(selected=form["series"].value()):
                context = _pawn_number_preview_context(form)
                self.assertEqual(context["selected_number_preview"], expected)
                self.assertEqual(set(context["number_previews"]), {"1", "2"})

    @patch("apps.tenant_apps.loans.web.pawn_draft_actions._safe_preview")
    @patch(
        "apps.tenant_apps.loans.services.chronological_issuance.read_ticket_register"
    )
    def test_selected_chronological_register_reads_only_its_ticket_inventory(
        self, read_register, preview
    ):
        today = date(2026, 11, 27)
        read_register.return_value = TicketRegister(
            [(1, today)], minimum=1, maximum=10, today=today
        )
        form = self.form(initial={"series": "1", "loan_date": today})
        form.fields["sequence_number"] = forms.IntegerField(required=False)
        form.fields["loan_date"] = forms.DateField()
        selected = form.fields["series"].queryset[0]
        selected.workspace_id = 4
        selected.pawn_ticket_sequence = SimpleNamespace(
            chronological=True, prefix="A-", width=5
        )

        context = _pawn_number_preview_context(form, current_state=True)

        self.assertEqual(context["chronological_preview"]["value"], "A-00002")
        self.assertEqual(context["suggested_sequence_number"], "2")
        self.assertEqual(form.initial["sequence_number"], 2)
        self.assertEqual(context["number_previews"], {})
        preview.assert_not_called()
        read_register.assert_called_once_with(
            workspace_id=4, series_id=1, sequence=selected.pawn_ticket_sequence
        )
