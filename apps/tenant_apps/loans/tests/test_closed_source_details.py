"""Closed-loan reading preserves source meaning without current lending setup."""

from copy import deepcopy
from io import BytesIO, StringIO

from openpyxl import load_workbook
from unittest.mock import patch

from django.core.management import call_command
from django.test import override_settings
from django.urls import reverse

from apps.tenancy.testing import WorkspaceTestCase
from apps.tenant_apps.data_portability.tests.test_loan_archive import (
    document as archive_document,
)
from apps.tenant_apps.loans import models as m
from apps.tenant_apps.loans.services.archive import accept_evidence
from apps.tenant_apps.loans.services.closed_position_portability import (
    parse_closed_position_file,
)
from apps.tenant_apps.loans.services.history_contract import digest
from . import test_closed_position_admission as closed
from . import test_compact_closed_position as compact
from . import test_recorded_history as recorded
from . import test_recorded_origination as origin


@override_settings(ROOT_URLCONF="django_project.workspace_urls")
class ClosedSourceDetailTests(WorkspaceTestCase):
    setup_tenant = classmethod(origin.RecordedOriginationTests.setup_tenant.__func__)
    make_snapshot = origin.RecordedOriginationTests.make_snapshot
    prepare_history = recorded.RecordedHistoryTests.prepare_history
    prepare_position = closed.ClosedPositionAdmissionTests.prepare_position
    admit_position = closed.ClosedPositionAdmissionTests.admit_position
    restricted = compact.CompactClosedPositionTests.restricted
    admit_legacy = compact.CompactClosedPositionTests.admit_legacy

    @classmethod
    def get_test_schema_name(cls):
        return "closed-source-details"

    def setUp(self):
        super().setUp()
        self.prepare_position()
        self.client = self.make_workspace_client()
        self.client.force_login(self.actor)

    def retain_source(
        self,
        *,
        amount="26000",
        inline="Two old gold bangles",
        items=False,
        collateral=None,
    ):
        self.document["source"]["loan_id"] = "girvi_loan:10"
        source = archive_document()
        source["source"].update(self.document["source"])
        source["facts"].update(
            loan_number="P-0010",
            borrower_reference=self.document["loan"]["borrower_reference"],
            opened_on=None,
            closed_on=None,
            original_principal=None,
            reported_balance="0",
            collateral=collateral,
        )

        def row(table, pk, **facts):
            return dict(
                source=dict(
                    source_system=source["source"]["system"],
                    table=table,
                    id=pk,
                    external_id=f"{table}:{pk}",
                ),
                facts=facts,
            )

        source["source_records"] = [
            row(
                "girvi_loan",
                "10",
                loan_amount=amount,
                item_desc=inline,
                interest_type="SIMPLE",
                tenure=3,
                series_id="2",
                nested=dict(private_marker="Do not promote nested evidence"),
            ),
            row("girvi_release", "20", loan_id="10", release_id="OLD-RELEASE-20"),
            row("girvi_loanpayment", "30", loan_id="10", payment_amount="1200"),
            row("girvi_series", "2", license_id="3", name="Old register"),
            row("girvi_license", "3", license_number="OLD-LICENCE-3"),
        ]
        if items:
            source["source_records"].append(
                row(
                    "girvi_loanitem",
                    "40",
                    loan_id="10",
                    itemdesc="Separate source ring",
                    weight="7.250",
                    purity="75",
                    loanamount="5000",
                )
            )
        self.document["retained_evidence"] = source
        evidence = accept_evidence(
            workspace_id=self.tenant.pk,
            actor=self.actor,
            document=source,
            expected_sha256=digest(source),
            confirmed=True,
        )
        self.mapping["evidence_id"] = evidence.public_id
        return evidence

    def detail(self, loan):
        return self.client.get(
            reverse(
                "workspace_loans:pawn_loan_detail", args=[self.tenant.slug, loan.pk]
            )
        )

    def assert_surfaces(self, loan, amount, article):
        from apps.tenant_apps.loans.selectors.pledge_book import _load_entries

        url = reverse("workspace_loans:pawn_loan_list", args=[self.tenant.slug])
        for sort in ("principal", "principal_desc"):
            params = dict(state="CLOSED", sort=sort)
            response = self.client.get(url, params)
            self.assertContains(response, article)
            if amount:
                self.assertContains(response, "26,000")
            export = self.client.get(url, dict(params, export="xlsx"))
            self.assertEqual(export.status_code, 200)
            book = load_workbook(BytesIO(export.content), read_only=True)
            _, row = list(book["Loans"].values)
            self.assertEqual(row[10], amount or "Unavailable")
            self.assertEqual(row[11:15], (0, 0, 0, 0))
            self.assertIn(article, row[17])
            self.assertTrue(all(v == "Unavailable" for v in row[18:]))
            book.close()
        (entry,) = _load_entries(
            self.tenant,
            [loan.pk],
            start=loan.loan_date,
            end=self.today,
            cutoff=self.today,
        )
        self.assertEqual(entry["principal_amount"], amount)
        self.assertIn(article, entry["descriptions"])
        history = self.client.get(
            reverse(
                "workspace_slug_party_detail", args=[self.tenant.slug, loan.borrower_id]
            ),
            {"tab": "loans"},
        )
        self.assertContains(history, article)
        self.assertContains(history, "History incomplete")
        if amount:
            self.assertContains(history, "26,000")
        self.assertFalse(loan.collateral_items.exists())

    def test_owner_confirmed_principal_is_visible_without_rewriting_admission(self):
        self.retain_source()
        loan, _, _ = self.admit_position()
        event = loan.loan_events.get()
        options = dict(actor_email=self.actor.email, workbook_sha256="a" * 64)
        for apply in (False, True, True):
            with patch(
                "sys.stdin",
                StringIO("source_id,original_principal\ngirvi_loan:10,26000.00\n"),
            ):
                call_command(
                    "correct_closed_original_principal",
                    self.tenant.slug,
                    apply=apply,
                    **options,
                )
            self.assertEqual(
                loan.change_log.filter(
                    metadata__profile="legacy-closed-original-principal/1"
                ).count(),
                int(apply),
            )
            from apps.tenant_apps.loans.selectors.release_inventory import (
                loan_cohort_inventory,
            )

            census = loan_cohort_inventory()
            audit = census["closed_principal_audit"]
            self.assertEqual(audit["entries"], int(apply))
            self.assertEqual(audit["affected_loans"], int(apply))
            self.assertEqual(audit["workbook_digests"], int(apply))
            self.assertEqual(audit["outside_closed_unknown"], 0)
            self.assertNotIn("girvi_loan:10", str(census))
            self.assertNotIn("a" * 64, str(census))
        response = self.detail(loan)
        self.assertContains(
            response, 'Original principal</dt><dd class="col-sm-8">₹26,000'
        )
        loan.refresh_from_db()
        self.assertIsNone(loan.principal_amount)
        self.assertEqual(loan.state, "CLOSED")
        self.assertEqual(loan.loan_events.get().payload, event.payload)
        self.assert_surfaces(loan, 26000, "Two old gold bangles")
        review = self.client.get(
            reverse("workspace_loans:pawn_loan_list", args=[self.tenant.slug]),
            {"records": "review"},
        )
        self.assertEqual(review.context["page_obj"].paginator.count, 0)

    def test_review_combines_unknown_and_reversed_dates_without_duplicate_admission(
        self,
    ):
        evidence = self.retain_source(amount=None, inline=None)
        loan, _, _ = self.admit_position()
        source = archive_document()
        source["facts"].update(opened_on="1990-02-01", closed_on="1990-01-31")
        held = accept_evidence(
            workspace_id=self.tenant.pk,
            actor=self.actor,
            document=source,
            expected_sha256=digest(source),
            confirmed=True,
        )
        url = reverse("workspace_loans:pawn_loan_list", args=[self.tenant.slug])
        with self.restricted():
            response = self.client.get(url, {"records": "review"})
            from apps.tenant_apps.loans.selectors.release_inventory import (
                loan_identity_inventory,
            )

            inventory = loan_identity_inventory()
            self.assertEqual(inventory["unadmitted_date_conflicts"], 1)
            self.assertEqual(inventory["unadmitted_identities"], 1)
            self.assertEqual(response.context["page_obj"].paginator.count, 2)
            self.assertContains(response, "Closure before issue")
            self.assertContains(response, "Export review worksheet")
            self.assertNotContains(response, 'id="loan-selection-form"')
            fragment = self.client.get(
                url,
                {"records": "review", "q": loan.loan_number},
                HTTP_HX_REQUEST="true",
                HTTP_HX_TARGET="loan-results",
            )
            self.assertContains(fragment, "Keep closed. Check the original ticket")
            self.assertEqual(fragment.context["page_obj"].paginator.count, 1)
            self.assertNotContains(fragment, "Closure before issue")
            self.assertContains(
                self.detail(loan),
                reverse(
                    "workspace_portability:archive_detail",
                    args=[self.tenant.slug, evidence.public_id],
                ),
            )
            detail = self.client.get(
                reverse(
                    "workspace_portability:archive_detail",
                    args=[self.tenant.slug, held.public_id],
                )
            )
            self.assertContains(detail, "Closure before issue")
            self.assertContains(detail, "Back to source documents")
            origin = reverse("workspace_slug_loan_list", args=[self.tenant.slug])
            back = origin + "?records=review&sort=principal&page=1"
            source_url = reverse(
                "workspace_portability:archive_detail",
                args=[self.tenant.slug, held.public_id],
            )
            returned = self.client.get(source_url, {"return_to": back})
            self.assertContains(returned, "Back to results")
            self.assertContains(returned, back.replace("&", "&amp;"))
            rejected = self.client.get(
                source_url, {"return_to": "https://example.org/"}
            )
            self.assertNotContains(rejected, "Back to results")
            self.assertContains(rejected, "Back to source documents")
            self.assertNotContains(detail, "Review admission to ordinary Loans")
            export = self.client.get(url, {"records": "review", "export": "xlsx"})
            book = load_workbook(BytesIO(export.content), read_only=True)
            header, *rows = book["Loans"].values
            self.assertIn("Disposition", header)
            self.assertEqual(len(rows), 2)
            self.assertEqual(
                {r[-3] for r in rows},
                {"Original principal unknown", "Closure before issue"},
            )
            self.assertEqual(
                {r[-2] for r in rows}, {"Keep closed", "Keep separate from loans"}
            )
            book.close()
        self.assertEqual(loan.loan_events.count(), 1)
        self.assertFalse(loan.collateral_items.exists())

    def test_corrected_principal_sort_and_export_cross_page_boundary(self):
        self.retain_source()
        self.admit_position()
        with patch(
            "sys.stdin",
            StringIO("source_id,original_principal\ngirvi_loan:10,26000.00\n"),
        ):
            call_command(
                "correct_closed_original_principal",
                self.tenant.slug,
                apply=True,
                actor_email=self.actor.email,
                workbook_sha256="a" * 64,
            )
        self.document["retained_evidence"] = None
        self.mapping.pop("evidence_id")
        amounts = list(range(25000, 27400, 100))
        for i, amount in enumerate([*amounts, None], 11):
            self.document["source"]["loan_id"] = f"loan-{i}"
            self.document["loan"].update(
                number=f"P-{i:04}", original_principal=str(amount) if amount else None
            )
            self.admit_position()
        url = reverse("workspace_loans:pawn_loan_list", args=[self.tenant.slug])
        with self.restricted():
            for sort in ("principal", "principal_desc"):
                params = dict(state="CLOSED", sort=sort)
                rows = []
                for page in (1, 2):
                    response = self.client.get(url, dict(params, page=page))
                    self.assertEqual(response.status_code, 200)
                    rows.extend(response.context["directory_rows"])
                expected = sorted([*amounts, 26000], reverse=sort.endswith("_desc"))
                self.assertEqual(
                    [r["principal_at_entry"] for r in rows], expected + [None]
                )
                self.assertEqual(len({r["loan"].pk for r in rows}), 26)
                export = self.client.get(url, dict(params, export="xlsx"))
                book = load_workbook(BytesIO(export.content), read_only=True)
                data = list(book["Loans"].values)[1:]
                self.assertEqual([r[10] for r in data], expected + ["Unavailable"])
                self.assertEqual(
                    [r[1] for r in data], [r["loan"].display_reference for r in rows]
                )
                book.close()

    def test_missing_data_view_blocks_detail_and_versions(self):
        from apps.orgs.access import WorkspaceAccess

        evidence = self.retain_source()
        loan, _, _ = self.admit_position()
        original = WorkspaceAccess.can

        def without_archive(access, action):
            return action != "data.view" and original(access, action)

        with patch.object(WorkspaceAccess, "can", without_archive):
            response = self.detail(loan)
        self.assertEqual(response.status_code, 403)
        self.assertNotIn(str(evidence.public_id).encode(), response.content)
        self.assertNotIn(b"OLD-RELEASE-20", response.content)

    def test_shared_detail_and_identity_inventory_keep_revisions_together(self):
        from apps.tenant_apps.loans.selectors.release_inventory import (
            loan_identity_inventory,
        )

        evidence = self.retain_source()
        loan, _, _ = self.admit_position()
        revised = deepcopy(evidence.document)
        revised["facts"]["borrower_name"] = "Revised source name"
        other = accept_evidence(
            workspace_id=self.tenant.pk,
            actor=self.actor,
            document=revised,
            expected_sha256=digest(revised),
            confirmed=True,
        )
        with self.restricted():
            response = self.detail(loan)
            report = loan_identity_inventory()
        self.assertTemplateUsed(response, "loans/current_state/detail.html")
        self.assertContains(response, "?tab=loans")
        self.assertContains(response, "Source documents (2)")
        self.assertContains(response, "Used for admission", count=1)
        self.assertContains(response, str(other.public_id))
        self.assertNotContains(response, "Record payment")
        self.assertNotContains(response, "Print loan ticket")
        self.assertEqual(report["source_identities"], 1)
        self.assertEqual(report["identities_with_multiple_snapshots"], 1)
        self.assertEqual(report["unadmitted_identities"], 0)
        self.assertEqual(report["closed_positions"], 1)
        self.assertEqual(report["unknown_entry_principal"], 1)

    def test_inline_description_and_source_amount_are_visible_without_item_rows(self):
        evidence = self.retain_source()
        loan, _, _ = self.admit_position()
        before = deepcopy(evidence.document)
        events = list(loan.loan_events.values_list("pk", "payload_fingerprint"))
        with self.restricted():
            response = self.detail(loan)
        self.assertContains(response, "Stored loan amount (source)")
        self.assertContains(response, "26000")
        self.assertContains(response, "Two old gold bangles")
        self.assertContains(response, "not verified original principal")
        self.assertContains(
            response, 'Original principal</dt><dd class="col-sm-8">Unknown'
        )
        for value in ("OLD-RELEASE-20", "1200", "OLD-LICENCE-3", "SIMPLE"):
            self.assertContains(response, value)
        self.assertNotContains(response, "Do not promote nested evidence")
        self.assertFalse(loan.collateral_items.exists())
        loan.refresh_from_db()
        evidence.refresh_from_db()
        self.assertIsNone(loan.principal_amount)
        self.assertEqual(evidence.document, before)
        self.assertEqual(
            list(loan.loan_events.values_list("pk", "payload_fingerprint")), events
        )
        exported = self.client.post(
            reverse(
                "workspace_portability:loan_export", args=[self.tenant.slug, loan.pk]
            )
        )
        self.assertEqual(exported.status_code, 200)
        self.assertEqual(parse_closed_position_file(exported.content)[0], self.document)

    def test_separate_source_items_do_not_hide_other_source_groups(self):
        self.retain_source(items=True)
        loan, _, _ = self.admit_position()
        response = self.detail(loan)
        for value in (
            "Separate source ring",
            "7.250",
            "26000",
            "Two old gold bangles",
            "OLD-RELEASE-20",
            "OLD-LICENCE-3",
        ):
            self.assertContains(response, value)

    def test_original_embedded_source_profile_displays_the_same_details(self):
        self.retain_source()
        loan, _, _ = self.admit_legacy()
        response = self.detail(loan)
        self.assertContains(response, "Stored loan amount (source)")
        self.assertContains(response, "26000")
        self.assertContains(response, "Two old gold bangles")
        self.assertContains(response, "OLD-RELEASE-20")
        self.assertIsNone(loan.principal_amount)

    def test_normalized_collateral_remains_readable_without_raw_item_rows(self):
        self.retain_source(
            inline=None,
            collateral=[
                dict(
                    description="Known source chain",
                    quantity=2,
                    gross_weight=None,
                    net_weight="8.50",
                )
            ],
        )
        loan, _, _ = self.admit_position()
        response = self.detail(loan)
        self.assertContains(response, "Known source chain")
        self.assert_surfaces(loan, None, "Known source chain; qty 2; net 8.50 g")
        self.assertContains(response, "<td>8.5</td>", html=True)
        self.assertEqual(
            response.context["source_details"]["collateral"][0]["net_weight"], "8.50"
        )
        self.assertContains(response, "Not established")

    def test_form_e_preserves_partial_source_without_inventing_weight_or_pieces(self):
        from apps.tenant_apps.loans.selectors.pledge_book import pledge_book_report

        self.document["loan"]["original_date"] = self.today.isoformat()
        self.retain_source(
            inline="Summary of the same articles",
            collateral=[
                dict(
                    description="Pledged bracelet",
                    quantity=None,
                    net_weight=None,
                    gross_weight=None,
                ),
                dict(
                    description="Pledged ring",
                    quantity=1,
                    net_weight="3.50",
                    gross_weight=None,
                ),
            ],
        )
        loan, _, _ = self.admit_position()
        with self.restricted():
            report = pledge_book_report(
                workspace=self.tenant,
                actor=self.actor,
                license_id=loan.license_id,
                start=self.today,
                end=self.today,
                cutoff=self.today,
            )
        row = next(entry for entry in report.entries if entry["loan_id"] == loan.pk)
        self.assertIsNone(row["principal_amount"])
        self.assertEqual(
            row["descriptions"].splitlines(),
            [
                "1. Pledged bracelet (retained source)",
                "2. Pledged ring; qty 1; net 3.50 g (retained source)",
            ],
        )

    def test_zero_source_amount_is_not_hidden_as_unknown(self):
        self.retain_source(amount="0")
        loan, _, _ = self.admit_position()
        response = self.detail(loan)
        self.assertContains(response, "Stored loan amount (source)")
        self.assertEqual(response.context["source_details"]["stored_amount"], "0")
        self.assertIsNone(loan.principal_amount)

    def test_missing_source_values_do_not_invent_amounts_or_collateral(self):
        self.retain_source(amount=None, inline=None)
        loan, _, _ = self.admit_position()
        response = self.detail(loan)
        self.assertNotContains(response, "Stored loan amount (source)")
        self.assertContains(response, "Collateral details are not established")
        self.assertIsNone(response.context["source_details"]["stored_amount"])
        self.assertIsNone(loan.principal_amount)

    def test_source_text_is_escaped(self):
        self.retain_source(inline='<script>alert("source")</script>')
        loan, _, _ = self.admit_position()
        response = self.detail(loan)
        self.assertContains(response, "&lt;script&gt;")
        self.assertNotContains(response, '<script>alert("source")</script>')

    def test_closed_position_without_retained_source_keeps_unknown_terms(self):
        loan, _, _ = self.admit_position()
        response = self.detail(loan)
        self.assertContains(response, "accepted zero-debt position")
        self.assertContains(response, "Earlier financial history unavailable")
        self.assertNotContains(response, "Stored loan amount (source)")
        self.assertNotContains(response, "Retained source records")
        self.assertEqual(loan.state, "CLOSED")
        self.assertFalse(m.LoanRiskSnapshot.objects.filter(loan=loan).exists())
