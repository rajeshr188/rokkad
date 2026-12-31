"""Compact current reports and bounded reads preserve the permanent book path."""

from copy import deepcopy
from tempfile import TemporaryDirectory
from dataclasses import replace
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

import fitz
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.orgs.models import Membership, Role
from apps.tenant_apps.loans import models as m
from apps.tenant_apps.loans.documents.pledge_book_compact import (
    render_compact_pledge_book,
    _ranges,
)
from apps.tenant_apps.loans.forms_pledge_book import BookForm
from apps.tenant_apps.loans.selectors.pledge_book import (
    pledge_book_report,
    check_working_report_unchanged,
)
from . import test_pledge_book as fixtures


class CompactPledgeBookTests(fixtures.PledgeBookFixture):
    def test_render_failure_removes_temporary_files_and_returns_no_partial_pdf(self):
        report = self.report()
        row = report.entries[0]

        def broken():
            yield row
            raise ValueError("Fictional later source failure")

        report.entries = broken()
        directories = []

        def temporary(**kwargs):
            directory = TemporaryDirectory(**kwargs)
            directories.append(directory.name)
            return directory

        with patch(
            "apps.tenant_apps.loans.documents.pledge_book_compact.TemporaryDirectory",
            side_effect=temporary,
        ):
            with self.assertRaisesMessage(ValueError, "later source failure"):
                render_compact_pledge_book(report)
        from pathlib import Path

        self.assertTrue(directories)
        self.assertTrue(all(not Path(path).exists() for path in directories))

    def test_compact_limit_is_explicit_and_never_silently_truncates(self):
        self.add_native_loans(1)
        with patch(
            "apps.tenant_apps.loans.selectors.pledge_book.MAX_WORKING_ENTRIES", 1
        ):
            with self.assertRaisesMessage(ValueError, "up to 1 entries"):
                pledge_book_report(**self.report_options())

    def report_options(self, **changes):
        return dict(
            workspace=self.tenant,
            actor=self.actor,
            license_id=self.license.pk,
            series_id=self.series.pk,
            start=self.day,
            end=self.today,
            cutoff=self.today,
            working=True,
            **changes,
        )

    def add_native_loans(self, count):
        """Minimal frozen fictional native records, no external files or customers."""
        first = m.PawnLoan.objects.count() + 1
        loans = m.PawnLoan.objects.bulk_create(
            [
                m.PawnLoan(
                    workspace=self.tenant,
                    license=self.license,
                    series=self.series,
                    product_version=self.loan.product_version,
                    borrower=self.borrower,
                    loan_number=f"{index:05d}",
                    state="ACTIVE",
                    principal_amount=10000,
                    monthly_interest_rate=2,
                    loan_date=self.day,
                    tenure_months=12,
                    created_by=self.actor,
                    updated_by=self.actor,
                )
                for index in range(first, first + count)
            ],
            batch_size=250,
        )
        approvals = m.PawnLoanApprovalSnapshot.objects.bulk_create(
            [
                m.PawnLoanApprovalSnapshot(
                    workspace=self.tenant,
                    loan=loan,
                    version=1,
                    approved_by=self.actor,
                    fingerprint="a" * 64,
                    payload={
                        **deepcopy(self.approval.payload),
                        "loan_number": loan.loan_number,
                    },
                )
                for loan in loans
            ],
            batch_size=250,
        )
        events = m.PawnLoanEvent.objects.bulk_create(
            [
                m.PawnLoanEvent(
                    workspace=self.tenant,
                    loan=loan,
                    event_kind="DISBURSAL",
                    effective_date=self.day,
                    payload={
                        "values": {
                            "principal": "10000",
                            "net_cash": "9800",
                            "advance_interest": "200",
                            "fees": "0",
                        }
                    },
                    payload_fingerprint="b" * 64,
                    idempotency_key=uuid4().hex,
                    created_by=self.actor,
                )
                for loan in loans
            ],
            batch_size=250,
        )
        policies = m.LoanPolicySnapshot.objects.bulk_create(
            [
                m.LoanPolicySnapshot(
                    workspace=self.tenant,
                    loan=loan,
                    interest_method="SIMPLE",
                    partial_month_method="FULL_MONTH",
                    valuation_method="LATEST_APPRAISAL",
                    rounding_method="PER_ACCRUAL_PERIOD",
                )
                for loan in loans
            ],
            batch_size=250,
        )
        m.PawnLoanDisbursalSnapshot.objects.bulk_create(
            [
                m.PawnLoanDisbursalSnapshot(
                    workspace=self.tenant,
                    loan=loan,
                    approval_snapshot=approval,
                    policy_snapshot=policy,
                    loan_event=event,
                    gross_principal=10000,
                    monthly_interest=200,
                    advance_interest=200,
                    deducted_fees=0,
                    net_disbursed=9800,
                    evidence={"fixture": "fictional"},
                    created_by=self.actor,
                )
                for loan, approval, policy, event in zip(
                    loans, approvals, policies, events, strict=True
                )
            ],
            batch_size=250,
        )
        return loans

    def pdf(self, report, layout="compact_a4"):
        with render_compact_pledge_book(report, layout) as stream:
            data = stream.read()
        return fitz.open(stream=data, filetype="pdf")

    def test_compact_fits_more_than_five_complete_rows_and_keeps_all_columns(self):
        self.ticket()
        report = self.report()
        report.entries = [
            dict(report.entries[0], loan_id=i, number=f"AA{i:05d}")
            for i in range(1, 31)
        ]
        report.pending_count = 30
        for layout in ("compact_a4", "compact_a3"):
            with self.pdf(report, layout) as document:
                page = document[0].get_text()
                self.assertGreaterEqual(page.count("AA0"), 10)
                for heading in (
                    "Pledge no.",
                    "Principal",
                    "Interest charged",
                    "Every payment",
                    "Redeemer",
                ):
                    self.assertIn(heading, page)
                text = "\n".join(page.get_text() for page in document)
                self.assertIn("AA00030", text)
                self.assertIn("Source references", text)
                self.assertNotIn("PRESERVED PRINT BATCH", text)

    def test_long_tamil_particulars_continue_without_losing_end_or_loan_reference(self):
        report = self.report()
        report.entries[0].update(
            borrower="கற்பனை வாடிக்கையாளர்",
            address="12 மாதிரி தெரு, சென்னை",
            descriptions="\n".join(
                f"{i}. தங்க சங்கிலி - sample article {i}" for i in range(1, 90)
            )
            + "\nEND-OF-ARTICLES",
        )
        with self.pdf(report) as document:
            text = "\n".join(page.get_text() for page in document)
            self.assertIn("END-OF-ARTICLES", text)
            self.assertIn("Continuation of pledge", text)
            self.assertGreater(len(document), 2)
            for page in document:
                if (
                    "Evidence notes" not in page.get_text()
                    and "Source references" not in page.get_text()
                ):
                    self.assertIn("Pledge no.", page.get_text())

    def test_grouped_reads_do_not_add_one_correction_query_for_each_loan(self):
        self.add_native_loans(24)
        with CaptureQueriesContext(connection) as queries:
            rows = list(pledge_book_report(**self.report_options()).entries)
        self.assertEqual(len(rows), 25)
        histories = [
            row
            for row in queries
            if row["sql"].startswith('SELECT "loans_loanchangelog"."id",')
            and "\"event_kind\" = 'COLLATERAL_CORRECTED'" in row["sql"]
        ]
        self.assertEqual(len(histories), 1)
        self.assertLess(len(queries), 25)
        self.assertFalse(
            any(
                row["sql"].lstrip().startswith(("INSERT", "UPDATE", "DELETE"))
                for row in queries
            )
        )

    def test_more_than_100_is_complete_for_download_and_bounded_for_screen(self):
        self.add_native_loans(101)
        with self.assertRaisesMessage(ValueError, "100 entries"):
            self.report()
        preview = pledge_book_report(**self.report_options(preview=True))
        self.assertEqual(len(preview.entries), 100)
        second = pledge_book_report(**self.report_options(preview=True), page=2)
        self.assertEqual(len(second.entries), 2)
        self.assertEqual(second.entries[-1]["number"], "00102")
        self.assertEqual(preview.pending_count, 102)
        with CaptureQueriesContext(connection) as queries:
            report = pledge_book_report(**self.report_options())
            rows = list(report.entries)
        self.assertEqual(len(rows), 102)
        self.assertEqual(rows[-1]["number"], "00102")
        self.assertEqual(len({row["loan_id"] for row in rows}), 102)
        histories = [
            row
            for row in queries
            if row["sql"].startswith('SELECT "loans_loanchangelog"."id",')
            and "\"event_kind\" = 'COLLATERAL_CORRECTED'" in row["sql"]
        ]
        self.assertEqual(len(histories), 2)

    def test_current_report_does_not_open_or_allocate_a_physical_book(self):
        # A restored loan can already carry a timestamp ahead of this host.
        m.PawnLoan.objects.filter(pk=self.loan.pk).update(
            updated_at=timezone.now() + timedelta(days=1)
        )
        self.client = self.make_workspace_client()
        self.client.force_login(self.actor)
        url = reverse("workspace_loans:pledge_book_preview", args=[self.tenant.slug])
        page = self.client.get(url, {"form_e": "1"})
        self.assertContains(page, "Download PDF")
        self.assertContains(page, 'value="compact_a4" selected')
        self.assertNotContains(page, "Permanent physical books")
        params = dict(
            license=self.license.pk,
            series=self.series.pk,
            start=self.day,
            end=self.today,
            cutoff=self.today,
            layout="compact_a4",
            format="pdf",
        )
        response = self.client.get(url, params)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.streaming)
        self.assertIn("attachment;", response["Content-Disposition"])
        self.assertIn("private", response["Cache-Control"])
        data = b"".join(response.streaming_content)
        self.assertTrue(response.closed)
        with fitz.open(stream=data, filetype="pdf") as pdf:
            self.assertIn("00001", pdf[0].get_text())
        for model in (
            m.PledgeBook,
            m.PledgeBookBatch,
            m.PledgeBookEntry,
            m.PledgeBookReview,
        ):
            self.assertFalse(model.objects.exists())
        self.assertEqual(m.PawnLoanEvent.objects.count(), 1)
        self.assertNotIn(
            "compact_a4", dict(BookForm(workspace=self.tenant).fields["layout"].choices)
        )

    def test_late_payment_during_generation_requires_retry_instead_of_mixed_pdf(self):
        report = pledge_book_report(**self.report_options())
        list(report.entries)
        check_working_report_unchanged(report, workspace=self.tenant)
        self.event(
            "REPAYMENT", self.today, {"principal": "0", "interest": "100", "fees": "0"}
        )
        with self.assertRaisesMessage(ValueError, "changed while"):
            check_working_report_unchanged(report, workspace=self.tenant)

    def test_missing_export_authority_and_foreign_context_are_denied(self):
        viewer = get_user_model().objects.create_user(username="compact-viewer")
        role, _ = Role.objects.get_or_create(name="Viewer")
        Membership.objects.create(company=self.tenant, user=viewer, role=role)
        options = self.report_options(exporting=True)
        options["actor"] = viewer
        with self.assertRaises(PermissionDenied):
            pledge_book_report(**options)
        options = self.report_options()
        options["workspace"] = SimpleNamespace(pk=self.tenant.pk + 100000)
        with self.assertRaises(PermissionDenied):
            pledge_book_report(**options)

    def test_a_financial_closure_does_not_invent_a_recorded_recipient(self):
        self.event(
            "RELEASE_RECEIPT",
            self.today,
            {"principal": "10000", "interest": "100", "fees": "0"},
            payload={
                "release": {"paper_closure": {"closure_basis": "PAPER_SETTLEMENT"}}
            },
        )
        report = self.report()
        with self.pdf(report) as document:
            text = "\n".join(page.get_text() for page in document)
        self.assertIn("handover unconfirmed", " ".join(text.split()))
        self.assertNotIn("Current mutable name", text)

    def test_reference_ranges_do_not_hide_gaps_or_mix_number_formats(self):
        self.assertEqual(
            _ranges(["AA00001", "AA00002", "AA00004", "BB1", "BB2"]),
            "AA00001 to AA00002, AA00004, BB1 to BB2",
        )
