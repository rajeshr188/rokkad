"""List selection prepares closing and atomically prints ordinary audited labels."""

from urllib.parse import parse_qs, urlsplit
from unittest.mock import patch
from uuid import uuid4

import fitz
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db import connection
from django.urls import reverse

from apps.orgs.models import Company, Membership, Role
from apps.tenancy.context import without_workspace_context, workspace_context
from apps.tenant_apps.loans import models as m
from apps.tenant_apps.loans.services.collateral_media import PawnCollateralMediaError
from apps.tenant_apps.loans.services.directory_actions import (
    render_selected_labels,
    selected_loans,
)
from apps.tenant_apps.loans.services.loan_collateral_label import (
    render_loan_collateral_label,
)
from apps.tenant_apps.loans.services.release_batches import complete_release_batch
from apps.tenant_apps.loans.services import approve_pawn_loan
from apps.tenant_apps.loans.tests.factories import ensure_test_product_version
from apps.tenant_apps.party.models import PartyAddress
from . import test_release_batches as fixtures


class DirectoryActionTests(fixtures.ReleaseBatchFixture):
    def test_sort_orders_the_filtered_register_before_pagination(self):
        url = reverse("loans:pawn_loan_list")
        response = self.client.get(url, {"sort": "oldest", "state": "ACTIVE"})
        self.assertEqual(response.status_code, 200)
        dates = [row["loan"].loan_date for row in response.context["directory_rows"]]
        self.assertEqual(dates, sorted(dates))
        self.assertContains(response, "sort=oldest")

    def test_active_metric_orders_and_export(self):
        from io import BytesIO
        from openpyxl import load_workbook

        url = reverse("loans:pawn_loan_list")
        for metric in ("outstanding", "interest", "ltv"):
            for suffix in ("", "_desc"):
                query = {"sort": metric + suffix}
                response = self.client.get(url, query)
                rows = response.context["directory_rows"]
                self.assertEqual(len(rows), 2)
                if metric == "outstanding":
                    self.assertEqual(
                        [r["metric"] for r in rows],
                        [r["loan"].principal_amount for r in rows],
                    )
                book = load_workbook(
                    BytesIO(self.client.get(url, {**query, "export": "xlsx"}).content)
                )
                self.assertEqual(
                    [r[1] for r in list(book["Loans"].values)[1:]],
                    [r["loan"].display_reference for r in rows],
                )

    def test_directory_sort_choices(self):
        url = reverse("loans:pawn_loan_list")
        for sort in (
            "number",
            "number_desc",
            "borrower",
            "borrower_desc",
            "added",
            "principal",
            "principal_desc",
        ):
            with self.subTest(sort=sort):
                response = self.client.get(url, {"sort": sort, "state": ""})
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'id="id_sort"', count=1)
                rows = [r["loan"].pk for r in response.context["directory_rows"]]
                ascending = sort in ("number", "borrower")
                self.assertEqual(
                    rows,
                    [l.pk for l in (self.loans if ascending else reversed(self.loans))],
                )

    def test_default_list_is_active_and_skips_historical_admission_checks(self):
        draft = self.draft()
        url = reverse("loans:pawn_loan_list")
        with patch(
            "apps.tenant_apps.loans.selectors.directory.unadmitted_historical_records",
            side_effect=AssertionError("Active list must not scan historical records"),
        ):
            for headers in (
                {},
                {"HTTP_HX_REQUEST": "true", "HTTP_HX_TARGET": "loan-results"},
            ):
                response = self.client.get(url, **headers)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(
                    {r["loan"].pk for r in response.context["directory_rows"]},
                    {loan.pk for loan in self.loans},
                )
                self.assertNotContains(response, f'data-loan-capabilities="{draft.pk}"')
                self.assertEqual(
                    response.context["loan_filter"].form.cleaned_data["state"], "ACTIVE"
                )
                self.assertEqual(
                    [
                        v["value"]
                        for v in response.context["quick_views"]
                        if v["active"]
                    ],
                    ["ACTIVE"],
                )
                self.assertContains(response, 'href="?state="')

    def test_all_statuses_and_removing_status_filter_do_not_restore_default(self):
        draft = self.draft()
        url = reverse("loans:pawn_loan_list")
        page = self.client.get(url)
        status_chip = next(
            c
            for c in page.context["applied_scope_filters"]
            if c["label"].startswith("Loan status:")
        )
        self.assertEqual(
            parse_qs(urlsplit(status_chip["url"]).query, keep_blank_values=True),
            {"state": [""]},
        )
        response = self.client.get(status_chip["url"])
        self.assertEqual(response.context["loan_filter"].form.cleaned_data["state"], "")
        self.assertIn(
            draft.pk, {r["loan"].pk for r in response.context["directory_rows"]}
        )
        self.assertEqual(
            [v["value"] for v in response.context["quick_views"] if v["active"]], [""]
        )
        explicit = self.client.get(url, {"state": "DRAFT"})
        self.assertEqual(
            [r["loan"].pk for r in explicit.context["directory_rows"]], [draft.pk]
        )

    def test_default_export_uses_the_same_active_scope(self):
        with patch(
            "apps.tenant_apps.loans.services.directory_export.export_loan_directory",
            return_value=b"xlsx",
        ) as export:
            response = self.client.get(
                reverse("loans:pawn_loan_list"), {"export": "xlsx"}
            )
        self.assertEqual(response.status_code, 200)
        filtered = export.call_args.kwargs["loan_filter"]
        self.assertEqual(filtered.form.cleaned_data["state"], "ACTIVE")
        self.assertEqual(
            set(filtered.qs.values_list("pk", flat=True)),
            {loan.pk for loan in self.loans},
        )

    def test_directory_eligibility_and_status_wording_use_current_loan_facts(self):
        approved = self.draft()
        approve_pawn_loan(approved.pk, actor=self.owner)
        draft = self.draft()
        events = m.PawnLoanEvent.objects.count()
        response = self.client.get(
            reverse("loans:pawn_loan_list"), {"amounts": "0", "state": ""}
        )
        self.assertEqual(response.status_code, 200)
        rows = {r["loan"].pk: r for r in response.context["directory_rows"]}
        self.assertTrue(rows[self.loans[0].pk]["select_close"])
        self.assertTrue(rows[self.loans[0].pk]["select_labels"])
        label = reverse(
            "workspace_loans:loan_collateral_label",
            args=[self.tenant.slug, self.loans[0].pk],
        )
        self.assertContains(response, f'href="{label}?action=PRINT"')
        self.assertContains(response, "Print collateral label</a>")
        self.assertFalse(rows[approved.pk]["select_close"])
        self.assertTrue(rows[approved.pk]["select_labels"])
        self.assertFalse(rows[draft.pk]["selectable"])
        self.assertNotContains(response, f'name="loans" value="{draft.pk}"')
        self.assertContains(response, "Awaiting payout")
        self.assertEqual(
            sum(
                value == ""
                for value, _ in response.context["loan_filter"]
                .form.fields["state"]
                .choices
            ),
            1,
        )
        self.assertContains(response, 'form="loan-search-form" type="checkbox"')
        self.assertNotContains(response, 'id="loan-more-filters"')
        self.assertNotContains(response, "Open to review the draft.")
        self.assertEqual(m.PawnLoanEvent.objects.count(), events)
        self.assertEqual(m.PawnCollateralLabelIssue.objects.count(), 0)
        response = self.client.get(
            reverse("loans:pawn_loan_list"), {"state": "APPROVED"}
        )
        current = [v for v in response.context["quick_views"] if v["active"]]
        self.assertEqual(
            [(v["value"], str(v["label"])) for v in current],
            [("APPROVED", "Awaiting payout")],
        )
        self.assertContains(response, 'aria-current="page"', count=1)
        self.assertContains(response, "Loan status: Awaiting payout")

    def test_removable_filters_keep_remaining_scope_and_reset_pagination(self):
        loan = self.loans[0]
        query = dict(
            q="Borrower",
            state="ACTIVE",
            borrower=loan.borrower_id,
            license=loan.license_id,
            series=loan.series_id,
            amounts="1",
            page="9",
        )
        response = self.client.get(reverse("loans:pawn_loan_list"), query)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["filters_open"])
        chips = {
            item["label"].split(":", 1)[0]: parse_qs(urlsplit(item["url"]).query)
            for item in response.context["applied_scope_filters"]
        }
        for values in chips.values():
            self.assertNotIn("page", values)
            self.assertEqual(values["amounts"], ["1"])
        self.assertNotIn("license", chips["License"])
        self.assertNotIn("series", chips["License"])
        self.assertEqual(chips["License"]["q"], ["Borrower"])
        self.assertNotIn("borrower", chips["Borrower"])
        self.assertEqual(chips["Borrower"]["state"], ["ACTIVE"])
        self.assertContains(response, "Remove Loan status: Active")

    def test_restricted_runtime_can_issue_audited_labels_in_matching_workspace(self):
        role = connection.ops.quote_name("selected_labels_" + uuid4().hex)
        with connection.cursor() as cursor:
            cursor.execute(f"CREATE ROLE {role} NOLOGIN NOSUPERUSER NOBYPASSRLS")
            cursor.execute(f"GRANT USAGE ON SCHEMA public TO {role}")
            cursor.execute(
                f"GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO {role}"
            )
            cursor.execute(
                f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {role}"
            )
        try:
            with connection.cursor() as cursor:
                cursor.execute(f"SET LOCAL ROLE {role}")
            response = self.action("labels")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(m.PawnCollateralLabelIssue.objects.count(), 2)
        finally:
            with connection.cursor() as cursor:
                cursor.execute("RESET ROLE")
                cursor.execute(f"DROP OWNED BY {role}")
                cursor.execute(f"DROP ROLE {role}")

    def action(self, action="close", ids=None, **extra):
        return self.client.post(
            reverse("loans:pawn_loan_selected_action"),
            {
                "action": action,
                "loans": ids if ids is not None else [loan.pk for loan in self.loans],
                **extra,
            },
        )

    def draft(self):
        license = self.loans[0].license
        response = self.client.post(
            reverse("loans:pawn_loan_create"),
            self._payload(license, self.loans[0].series),
        )
        self.assertEqual(response.status_code, 302)
        return m.PawnLoan.objects.latest("pk")

    def test_list_handoff_preserves_filtered_origin_and_requires_explicit_closing_mode(
        self,
    ):
        origin = (
            reverse("workspace_loans:pawn_loan_list", args=[self.tenant.slug])
            + "?q=Borrower&state=ACTIVE&page=2"
        )
        events = m.PawnLoanEvent.objects.count()
        response = self.action(return_to=origin)
        self.assertEqual(response.status_code, 302)
        target = urlsplit(response.url)
        self.assertEqual(
            target.path,
            reverse("workspace_loans:loan_closing_create", args=[self.tenant.slug]),
        )
        values = parse_qs(target.query)
        self.assertEqual(set(values["loans"]), {str(loan.pk) for loan in self.loans})
        self.assertEqual(values["return_to"], [origin])
        self.assertNotIn("purpose", values)
        screen = self.client.get(response.url)
        self.assertContains(screen, "Choose a closing mode")
        self.assertEqual(len(screen.context["closing_selected_loans"]), 2)
        for mode in ("CURRENT", "PAPER"):
            self.assertEqual(
                self.client.get(response.url + "&purpose=" + mode).status_code, 200
            )
        self.assertEqual(m.PawnLoanEvent.objects.count(), events)
        self.assertFalse(m.PawnLoanRelease.objects.exists())
        self.assertFalse(m.PawnCollateralLabelIssue.objects.exists())

    def test_print_combines_complete_fixed_size_pages_and_audits_each_original_label(
        self,
    ):
        events = m.PawnLoanEvent.objects.count()
        response = self.action("labels")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertIn("no-store", response["Cache-Control"])
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        with fitz.open(stream=response.content, filetype="pdf") as pdf:
            self.assertEqual(len(pdf), 2)
            for page, loan in zip(
                pdf, sorted(self.loans, key=lambda row: row.pk), strict=True
            ):
                self.assertIn(loan.loan_number, page.get_text())
                self.assertIn("Gold chain", page.get_text())
                self.assertAlmostEqual(page.rect.width, 100 * 72 / 25.4, places=3)
                self.assertAlmostEqual(page.rect.height, 60 * 72 / 25.4, places=3)
        self.assertEqual(m.PawnCollateralLabelIssue.objects.count(), 2)
        for issue in m.PawnCollateralLabelIssue.objects.all():
            self.assertEqual(issue.action, "PRINT")
            self.assertEqual(issue.issued_by, self.owner)
            self.assertIn(f"/w/{self.tenant.slug}/", issue.qr_target)
            self.assertTrue(issue.qr_target.endswith("#collateral-gallery"))
        self.assertEqual(m.PawnLoanEvent.objects.count(), events)

    def test_invalid_selections_are_not_silently_truncated_or_deduplicated(self):
        for ids in (
            [],
            [0],
            ["bad"],
            [self.loans[0].pk] * 2,
            list(range(1, 22)),
            [999999999],
        ):
            for action in ("labels", "close"):
                with self.subTest(ids=ids, action=action):
                    response = self.action(action, ids)
                    self.assertEqual(response.status_code, 400)
        self.assertEqual(self.action("unknown").status_code, 400)
        self.assertFalse(m.PawnCollateralLabelIssue.objects.exists())

    def test_mixed_draft_selection_names_blocker_without_printing_or_closing_any(self):
        draft = self.draft()
        for action in ("labels", "close"):
            response = self.action(action, [self.loans[0].pk, draft.pk])
            self.assertContains(response, draft.display_reference, status_code=400)
        self.assertFalse(m.PawnCollateralLabelIssue.objects.exists())
        self.assertFalse(m.PawnLoanRelease.objects.exists())

    def test_stale_closed_selection_is_rechecked_before_handoff(self):
        complete_release_batch(**self.command())
        response = self.action()
        self.assertContains(response, self.loans[0].loan_number, status_code=400)
        self.assertContains(response, "outstanding collateral", status_code=400)
        self.assertContains(
            self.action("second_reminder"),
            "collateral still held",
            status_code=400,
        )

    def test_second_reminder_uses_licence_and_recipient_without_recording_an_issue(
        self,
    ):
        loan = self.loans[0]
        loan.license.business_name = "Licensed Branch A"
        loan.license.business_address = "Branch A, Vellore"
        loan.license.save(update_fields=["business_name", "business_address"])
        PartyAddress.objects.create(
            party=loan.borrower,
            line1="4 Sample Street",
            city="Vellore",
            address_type=PartyAddress.AddressType.HOME,
            is_default=True,
        )
        events = m.PawnLoanEvent.objects.count()
        directory = self.client.get(reverse("loans:pawn_loan_list"))
        self.assertContains(directory, "Print second reminders")
        self.assertContains(directory, 'value="second_reminder"', count=3)
        response = self.action("second_reminder")
        self.assertContains(response, "Licensed Branch A")
        self.assertContains(response, "Branch A, Vellore")
        self.assertContains(response, "4 Sample Street", count=1)
        self.assertContains(response, "No unambiguous mailing address", count=1)
        self.assertContains(response, 'class="sheet"', count=2)
        self.assertContains(response, "<h1>இரண்டாவது நினைவூட்டல்</h1>", count=2)
        self.assertContains(response, "அசல் ரூபாய்", count=2)
        self.assertContains(response, "வட்டி + அசல் நிலுவை", count=2)
        self.assertContains(response, "ரசீதை இத்துடன் கொண்டு வரவும்.", count=2)
        self.assertNotContains(response, "Original principal")
        self.assertNotContains(response, "இறுதி ஏல அறிவிப்பு")
        self.assertContains(response, "Gold chain", count=2)
        self.assertNotContains(response, "Data only on preprinted stationery")
        self.assertIn("no-store", response["Cache-Control"])
        self.assertEqual(m.PawnLoanEvent.objects.count(), events)

    def test_late_render_failure_rolls_back_all_label_audit_records(self):
        calls = []

        def render(*args, **kwargs):
            calls.append(args[0])
            if len(calls) == 2:
                raise PawnCollateralMediaError("Complete details do not fit the label.")
            return render_loan_collateral_label(*args, **kwargs)

        with patch(
            "apps.tenant_apps.loans.services.directory_actions.render_loan_collateral_label",
            side_effect=render,
        ):
            response = self.action("labels")
        self.assertContains(response, "do not fit", status_code=400)
        self.assertFalse(m.PawnCollateralLabelIssue.objects.exists())

    def test_action_permissions_are_independent_and_revoked_membership_blocks_services(
        self,
    ):
        viewer = get_user_model().objects.create_user(username="selection-viewer")
        role, _ = Role.objects.get_or_create(name="Viewer")
        membership = Membership.objects.create(
            user=viewer, company=self.tenant, role=role
        )
        self.client.force_login(viewer)
        page = self.client.get(reverse("loans:pawn_loan_list"))
        self.assertNotContains(page, 'value="close"')
        self.assertNotContains(page, 'id="workspaceQuickActions"')
        self.assertNotContains(page, "Record payment for")
        self.assertNotContains(page, "Close / release loan")
        self.assertContains(page, "Quick actions for loan")
        self.assertContains(page, "Print collateral labels")
        self.assertEqual(self.action().status_code, 403)
        self.assertEqual(self.action("labels").status_code, 200)
        membership.delete()
        for action in ("close", "labels"):
            with self.assertRaises(PermissionDenied):
                selected_loans(
                    workspace=self.tenant,
                    actor=viewer,
                    loan_ids=[self.loans[0].pk],
                    action=action,
                )
        with self.assertRaises(PermissionDenied):
            render_selected_labels(
                workspace=self.tenant,
                actor=None,
                loan_ids=[self.loans[0].pk],
                qr_target=lambda loan: "https://example.test/",
            )

    def test_foreign_ids_are_rejected_without_disclosing_their_identity(self):
        other = Company.objects.create(
            name="Other selection workspace",
            schema_name="selection-other",
            owner=self.owner,
            creator=self.owner,
        )
        with without_workspace_context(), workspace_context(other.pk):
            borrower = type(self.party).objects.create(
                display_name="Foreign secret borrower"
            )
            license = m.LoanLicense.objects.create(
                workspace=other,
                name="Other",
                license_number="OTHER",
                issuing_authority="Authority",
                issued_on="2026-01-01",
                expires_on="2027-01-01",
            )
            series = m.LoanSeries.objects.create(
                license=license, code="OTHER", name="Other"
            )
            loan = m.PawnLoan.objects.create(
                workspace=other,
                borrower=borrower,
                license=license,
                series=series,
                product_version=ensure_test_product_version(other),
                loan_number="FOREIGN-SECRET",
                principal_amount=1000,
                monthly_interest_rate=2,
                loan_date="2026-07-18",
                tenure_months=3,
            )
        for action in ("close", "labels", "second_reminder"):
            response = self.action(action, [self.loans[0].pk, loan.pk])
            self.assertContains(
                response, "unavailable in this workspace", status_code=400
            )
            self.assertNotContains(response, "FOREIGN-SECRET", status_code=400)
        with self.assertRaises(PermissionDenied):
            selected_loans(
                workspace=other, actor=self.owner, loan_ids=[loan.pk], action="labels"
            )

    def test_actions_require_post_csrf_and_cannot_redirect_outside_workspace(self):
        self.assertEqual(
            self.client.get(reverse("loans:pawn_loan_selected_action")).status_code, 405
        )
        response = self.action(return_to="https://example.test/")
        self.assertEqual(
            parse_qs(urlsplit(response.url).query)["return_to"],
            [reverse("workspace_loans:pawn_loan_list", args=[self.tenant.slug])],
        )
        self.client.handler.enforce_csrf_checks = True
        self.assertEqual(self.action("labels").status_code, 403)

    def test_results_and_fragments_have_same_user_scoped_selection_and_pagination_identity(
        self,
    ):
        url = reverse("loans:pawn_loan_list")
        first = self.client.get(url, {"state": "ACTIVE"})
        next_page = self.client.get(
            url,
            {"state": "ACTIVE", "page": "2", "amounts": "1"},
            HTTP_HX_REQUEST="true",
            HTTP_HX_TARGET="loan-results",
        )
        changed = self.client.get(url, {"state": "DRAFT"})
        self.assertContains(first, "data-loan-select", count=2)
        self.assertContains(next_page, 'id="loan-selection-form"')
        self.assertEqual(
            first.context["selection_scope"], next_page.context["selection_scope"]
        )
        self.assertNotEqual(
            first.context["selection_scope"], changed.context["selection_scope"]
        )
        self.assertIn(str(self.owner.pk), first.context["selection_storage_key"])
        self.assertEqual(first.context["max_selected_loans"], 20)
