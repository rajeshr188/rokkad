"""Prepared report access, source parity, retry, expiry and forced RLS boundaries."""

from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import patch
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import PermissionDenied
from django.db import connection, DatabaseError, transaction
from django.urls import reverse
from django.utils import timezone

from apps.orgs.models import Company, Membership, Role
from apps.tenancy.context import workspace_context
from apps.tenancy.testing import (
    WorkspaceClient,
    workspace_role_permissions,
    expire_workspace_trial,
)
from apps.tenant_apps.loans import models as m
from apps.tenant_apps.loans.selectors.owner_reports import get_owner_report
from apps.tenant_apps.loans.services import loan_report_jobs as jobs
from .test_pledge_book_reports import ReportWorkerCase


class LoanReportJobTests(ReportWorkerCase):
    def setUp(self):
        super().setUp()
        with workspace_context(self.workspace.pk):
            self.parameters = jobs.report_parameters(
                section="monthly_business", as_of_date=self.fixture.today
            )

    def test_large_coverage_pdf_is_private_and_rendered_once_in_worker(self):
        section = "collateral_exposure"
        screen = reverse(
            "workspace_loans:pawn_loan_reports", args=[self.workspace.slug]
        )
        direct = reverse(
            "workspace_loans:pawn_loan_report_export",
            args=[self.workspace.slug, section, "pdf"],
        )
        data = {"section": section, "as_of": str(self.fixture.today)}
        self.assertEqual(self.client.get(direct, data).status_code, 200)
        with (
            patch.object(jobs, "IMMEDIATE_COVERAGE_PDF_LIMIT", 0),
            patch("apps.tenant_apps.loans.web.reports.IMMEDIATE_COVERAGE_PDF_LIMIT", 0),
        ):
            with patch(
                "apps.tenant_apps.loans.web.reports.get_owner_report",
                side_effect=AssertionError("large synchronous export"),
            ):
                response = self.client.get(
                    direct, dict(data, page=3, section="summary")
                )
            self.assertEqual(response.status_code, 302)
            self.assertIn("section=collateral_exposure", response.url)
            self.assertNotIn("page=", response.url)
            page = self.client.get(screen, data)
            self.assertContains(page, "Prepare PDF")
            self.assertContains(page, "Download CSV")
            self.assertNotContains(page, "Download PDF")
            with workspace_context(self.workspace.pk):
                self.assertFalse(m.LoanReportJob.objects.exists())
            response = self.client.post(
                reverse(
                    "workspace_loans:loan_report_prepare", args=[self.workspace.slug]
                ),
                dict(data, request_key=str(page.context["report_request_key"])),
            )
        self.assertEqual(response.status_code, 302)
        with workspace_context(self.workspace.pk):
            job = m.LoanReportJob.objects.get()
        self.assertTrue(self.process())
        self.assertEqual(self.refresh(job).status, "READY")
        self.assertContains(self.client.get(self.url(job)), "Download PDF")
        self.assertEqual(self.client.get(self.url(job, "xlsx")).status_code, 404)
        with patch(
            "apps.tenant_apps.loans.web.loan_report_jobs.render_report_dataset",
            side_effect=AssertionError("must use prepared bytes"),
        ):
            response = self.client.get(self.url(job, "pdf"))
        self.assertEqual(response.content, jobs.read_result(job))
        self.assertTrue(response.content.startswith(b"%PDF"))
        self.assertIn("no-store", response.headers["Cache-Control"])
        with workspace_context(self.workspace.pk):
            m.LoanReportJob.objects.filter(pk=job.pk).update(result="tampered")
        self.assertEqual(self.client.get(self.url(job, "pdf")).status_code, 409)

    def test_pdf_permission_rechecked_before_publication(self):
        job = self.request(section="collateral_exposure")
        with patch.object(
            jobs,
            "_preparation_access",
            side_effect=[(self.workspace, self.actor), PermissionDenied("revoked")],
        ):
            self.process()
        self.assertEqual(self.refresh(job).status, "FAILED")
        self.assertEqual(job.result, "")

    def test_idle_report_round_needs_no_claim_or_write(self):
        from django.test.utils import CaptureQueriesContext
        from apps.tenant_apps.loans.services.pledge_book_reports import (
            process_report_pass,
        )
        from apps.tenant_apps.data_portability.simple_business_jobs import (
            process_workbook_pass,
        )

        with self.restricted(), CaptureQueriesContext(connection) as queries:
            for run in (
                process_report_pass,
                jobs.process_report_pass,
                process_workbook_pass,
            ):
                self.assertFalse(run(workspace_id=self.workspace.pk))
        for query in queries:
            self.assertNotIn("pg_try_advisory_lock", query["sql"])
            self.assertNotIn(query["sql"].split()[0], ("UPDATE", "INSERT", "DELETE"))
        self.assertLessEqual(len(queries), 30)

    def request(
        self, *, key=None, actor=None, section="monthly_business", parameters=None
    ):
        with workspace_context(self.workspace.pk):
            return jobs.request_report(
                workspace=self.workspace,
                actor=actor or self.actor,
                section=section,
                parameters=parameters or self.parameters,
                request_key=key or uuid4(),
            )

    def process(self):
        with self.restricted():
            return jobs.process_report_pass(workspace_id=self.workspace.pk)

    def refresh(self, job):
        with workspace_context(self.workspace.pk):
            job.refresh_from_db()
        return job

    def url(self, job, fmt=None):
        return reverse(
            (
                "workspace_loans:loan_report_download"
                if fmt
                else "workspace_loans:loan_report_status"
            ),
            args=(
                [self.workspace.slug, job.public_id, fmt]
                if fmt
                else [self.workspace.slug, job.public_id]
            ),
        )

    def test_monthly_result_matches_canonical_reader_and_downloads_preserve_numeric_amounts(
        self,
    ):
        with workspace_context(self.workspace.pk):
            before = tuple(
                m.PawnLoanEvent.objects.values_list("pk", "payload_fingerprint")
            )
            expected = get_owner_report(
                section="monthly_business", as_of_date=self.fixture.today
            )
        job = self.request()
        self.assertEqual(self.client.get(self.url(job, "csv")).status_code, 409)
        self.assertTrue(self.process())
        self.refresh(job)
        result = jobs.read_result(job)
        for key in ("rows", "details", "warnings", "columns"):
            # JSON arrays are lists; all amounts and missing values remain typed.
            import json

            self.assertEqual(
                json.dumps(result[key], default=jobs._encode),
                json.dumps(expected[key], default=jobs._encode),
            )
        self.assertTrue(
            any(
                isinstance(cell, Decimal)
                for row in result["rows"]
                for cell in row["cells"]
            )
        )
        screen = self.client.get(self.url(job))
        self.assertContains(screen, "Records at")
        self.assertContains(screen, "Download XLSX")
        for fmt in ("csv", "xlsx", "pdf"):
            response = self.client.get(self.url(job, fmt))
            self.assertEqual(response.status_code, 200)
            self.assertGreater(len(response.content), 20)
            self.assertIn("no-store", response.headers["Cache-Control"])
        with workspace_context(self.workspace.pk):
            self.assertEqual(
                before,
                tuple(m.PawnLoanEvent.objects.values_list("pk", "payload_fingerprint")),
            )
            self.assertFalse(m.PledgeBook.objects.exists())
        self.assertFalse(self.process())

    def test_summary_result_retains_all_summary_fields_and_has_no_monthly_download(
        self,
    ):
        job = self.request(section="summary")
        self.process()
        result = jobs.read_result(self.refresh(job))
        self.assertEqual(result["active_count"], 1)
        self.assertIsInstance(result["total_principal_outstanding"], Decimal)
        self.assertIsInstance(result["as_of_date"], date)
        self.assertContains(self.client.get(self.url(job)), "Principal outstanding")
        self.assertEqual(self.client.get(self.url(job, "csv")).status_code, 404)

    def test_get_never_enqueues_and_large_selection_never_calls_synchronous_reader(
        self,
    ):
        screen = reverse(
            "workspace_loans:pawn_loan_reports", args=[self.workspace.slug]
        )
        with (
            patch(
                "apps.tenant_apps.loans.web.reports.needs_preparation",
                return_value=True,
            ),
            patch(
                "apps.tenant_apps.loans.web.reports.get_owner_report",
                side_effect=AssertionError("synchronous full statement"),
            ),
            patch(
                "apps.tenant_apps.loans.web.reports.get_pawn_report_page",
                side_effect=AssertionError("synchronous portfolio summary"),
            ),
        ):
            for section in ("monthly_business", "summary"):
                with self.subTest(section=section):
                    response = self.client.get(screen, {"section": section})
                    self.assertContains(response, "Prepare report")
        with workspace_context(self.workspace.pk):
            self.assertFalse(m.LoanReportJob.objects.exists())
        prepare = reverse(
            "workspace_loans:loan_report_prepare", args=[self.workspace.slug]
        )
        self.assertEqual(self.client.get(prepare).status_code, 405)
        data = dict(
            section="monthly_business",
            as_of=str(self.fixture.today),
            request_key=str(uuid4()),
        )
        first = self.client.post(prepare, data)
        second = self.client.post(prepare, data)
        self.assertEqual(first.status_code, 302)
        self.assertEqual(first.url, second.url)
        with workspace_context(self.workspace.pk):
            self.assertEqual(m.LoanReportJob.objects.count(), 1)

    def test_retry_is_idempotent_and_different_pending_scope_is_rejected(self):
        key = uuid4()
        job = self.request(key=key)
        self.assertEqual(self.request(key=key).pk, job.pk)
        with self.assertRaisesMessage(ValueError, "different filters"):
            self.request(key=key, section="summary")
        with self.assertRaisesMessage(ValueError, "Another summary"):
            self.request()

    def test_worker_calculation_runs_in_read_only_repeatable_read_and_keeps_requested_cutoff(
        self,
    ):
        job = self.request()
        actual = jobs._generate
        observed = []

        def generate(job, workspace):
            with connection.cursor() as cursor:
                cursor.execute("SHOW transaction_read_only")
                self.assertEqual(cursor.fetchone()[0], "on")
                cursor.execute("SHOW transaction_isolation")
                self.assertEqual(cursor.fetchone()[0], "repeatable read")
            observed.append(job.parameters["cutoff"])
            return actual(job, workspace)

        with (
            patch.object(jobs, "_generate", side_effect=generate),
            patch(
                "apps.tenant_apps.loans.selectors.owner_reports.timezone.localdate",
                return_value=self.fixture.today + timedelta(days=1),
            ),
        ):
            self.process()
        result = jobs.read_result(self.refresh(job))
        self.assertEqual(observed, [str(self.fixture.today)])
        self.assertIn(str(self.fixture.today), result["columns"][1])

    def test_failed_and_interrupted_jobs_release_pending_slot_without_partial_result(
        self,
    ):
        job = self.request()
        with patch.object(
            jobs, "_generate", side_effect=ValueError("fictional missing evidence")
        ):
            self.process()
        self.assertEqual(self.refresh(job).status, "FAILED")
        self.assertEqual(job.result, "")
        job = self.request()
        with workspace_context(self.workspace.pk):
            m.LoanReportJob.objects.filter(pk=job.pk).update(status="RUNNING")
        self.process()
        self.assertEqual(self.refresh(job).status, "FAILED")
        self.assertIn("interrupted", job.message)
        self.request()

    def test_expired_or_corrupted_result_is_unavailable_and_cleanup_is_scoped(self):
        job = self.request()
        self.process()
        self.refresh(job)
        with workspace_context(self.workspace.pk):
            m.LoanReportJob.objects.filter(pk=job.pk).update(result="corrupt")
        self.assertEqual(self.client.get(self.url(job, "csv")).status_code, 409)
        self.assertContains(self.client.get(self.url(job)), "could not be verified")
        with workspace_context(self.workspace.pk):
            m.LoanReportJob.objects.filter(pk=job.pk).update(
                expires_at=timezone.now() - timedelta(seconds=1)
            )
        self.assertEqual(self.client.get(self.url(job, "csv")).status_code, 409)
        from django.test.utils import CaptureQueriesContext

        with CaptureQueriesContext(connection) as queries:
            self.process()
        self.assertFalse(
            any(
                '."result"' in q["sql"]
                for q in queries
                if q["sql"].startswith("SELECT")
            )
        )
        self.refresh(job)
        self.assertEqual((job.status, job.result), ("EXPIRED", ""))

    def test_other_actor_cannot_read_result_even_with_workspace_access(self):
        job = self.request()
        self.process()
        user = get_user_model().objects.create_user(username=uuid4().hex)
        role, _ = Role.objects.get_or_create(name="Admin")
        Membership.objects.create(company=self.workspace, user=user, role=role)
        self.client.force_login(user)
        self.assertEqual(self.client.get(self.url(job)).status_code, 404)

    def test_view_only_actor_can_prepare_and_view_but_not_download(self):
        user = get_user_model().objects.create_user(username=uuid4().hex)
        role, _ = Role.objects.get_or_create(name="Member")
        Membership.objects.create(company=self.workspace, user=user, role=role)
        ct = ContentType.objects.get_for_model(Company)
        permission, _ = Permission.objects.get_or_create(
            content_type=ct, codename="data_view", defaults={"name": "View data"}
        )
        workspace_role_permissions(role, self.workspace).set([permission])
        with self.assertRaises(PermissionDenied):
            self.request(actor=user, section="collateral_exposure")
        job = self.request(actor=user)
        self.process()
        self.client.force_login(user)
        self.assertContains(
            self.client.get(self.url(job)), "Monthly business statement"
        )
        self.assertEqual(self.client.get(self.url(job, "csv")).status_code, 403)
        Membership.objects.filter(company=self.workspace, user=user).delete()
        response = self.client.get(self.url(job))
        self.assertEqual(response.status_code, 302)
        self.assertNotIn("prepared", response.url)

    def test_read_only_subscription_can_prepare_and_read_without_business_write_access(
        self,
    ):
        expire_workspace_trial(self.workspace)
        prepare = reverse(
            "workspace_loans:loan_report_prepare", args=[self.workspace.slug]
        )
        response = self.client.post(
            prepare,
            dict(
                section="monthly_business",
                as_of=str(self.fixture.today),
                request_key=str(uuid4()),
            ),
        )
        self.assertEqual(response.status_code, 302)
        self.process()
        self.assertContains(self.client.get(response.url), "Records at")

    def test_preparation_requires_csrf_and_rejects_invalid_filters(self):
        secure_client = WorkspaceClient(self.workspace, enforce_csrf_checks=True)
        secure_client.force_login(self.actor)
        prepare = reverse(
            "workspace_loans:loan_report_prepare", args=[self.workspace.slug]
        )
        data = dict(
            section="monthly_business",
            as_of=str(self.fixture.today),
            request_key=str(uuid4()),
        )
        self.assertEqual(secure_client.post(prepare, data).status_code, 403)
        for changes in (
            {"license": "99999999"},
            {"as_of": "9999-01-01"},
            {"request_key": "invalid"},
        ):
            with self.subTest(changes=changes):
                self.assertEqual(
                    self.client.post(prepare, {**data, **changes}).status_code, 400
                )
        with workspace_context(self.workspace.pk):
            self.assertFalse(m.LoanReportJob.objects.exists())

    def test_revoked_access_during_generation_prevents_publication(self):
        job = self.request()
        actual = jobs.require_report_access
        calls = []

        def check(workspace, actor):
            calls.append(1)
            if len(calls) == 2:
                raise PermissionDenied("fictional revoked membership")
            return actual(workspace, actor)

        with patch.object(jobs, "require_report_access", side_effect=check):
            self.process()
        self.assertEqual(self.refresh(job).status, "FAILED")
        self.assertEqual(job.result, "")

    def test_inactive_actor_and_blocked_workspace_are_rechecked(self):
        job = self.request()
        get_user_model().objects.filter(pk=self.actor.pk).update(is_active=False)
        self.process()
        self.assertEqual(self.refresh(job).status, "FAILED")
        get_user_model().objects.filter(pk=self.actor.pk).update(is_active=True)
        Company.objects.filter(pk=self.workspace.pk).update(lifecycle_state="SUSPENDED")
        with self.assertRaises(PermissionDenied):
            self.request()

    def test_live_session_claim_is_skipped(self):
        import psycopg2

        job = self.request()
        other = psycopg2.connect(**connection.get_connection_params())
        try:
            with other.cursor() as cursor:
                cursor.execute(
                    "SELECT pg_advisory_lock(%s,%s)", [jobs.LOCK_NAMESPACE, job.pk]
                )
            self.assertFalse(self.process())
            self.assertEqual(self.refresh(job).status, "QUEUED")
        finally:
            other.close()

    def test_runtime_rls_hides_foreign_reads_and_rejects_foreign_writes(self):
        job = self.request()
        other = Company(
            schema_name="other-summary",
            name="Other summary",
            owner=self.actor,
            creator=self.actor,
        )
        other.save()
        with self.restricted():
            self.assertFalse(m.LoanReportJob.objects.exists())
            with workspace_context(other.pk):
                self.assertFalse(m.LoanReportJob.objects.filter(pk=job.pk).exists())
                with self.assertRaises(DatabaseError), transaction.atomic():
                    m.LoanReportJob.objects.bulk_create(
                        [
                            m.LoanReportJob(
                                workspace=self.workspace,
                                requested_by=self.actor,
                                request_key=uuid4(),
                                section="summary",
                                parameters=self.parameters,
                                expires_at=timezone.now(),
                            )
                        ]
                    )
            with workspace_context(self.workspace.pk):
                with self.assertRaises(DatabaseError), transaction.atomic():
                    m.LoanReportJob.objects.filter(pk=job.pk).update(workspace=other)

    def test_worker_requires_restricted_role_and_no_enclosing_context(self):
        with self.assertRaises(PermissionDenied):
            jobs.process_report_pass(workspace_id=self.workspace.pk)
        with (
            workspace_context(self.workspace.pk),
            self.assertRaisesMessage(ValueError, "surrounding"),
        ):
            jobs.process_report_pass(workspace_id=self.workspace.pk)

    def test_retained_request_blocks_schema_reversal(self):
        from importlib import import_module

        self.request()
        migration = import_module(
            "apps.tenant_apps.loans.migrations.0100_loan_report_job"
        )
        with (
            self.restricted(),
            workspace_context(self.workspace.pk),
            self.assertRaisesMessage(DatabaseError, "Retained temporary reports"),
            transaction.atomic(),
        ):
            with connection.cursor() as cursor:
                cursor.execute(migration.Migration.operations[-1].reverse_sql)
