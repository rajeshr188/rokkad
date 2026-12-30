"""Temporary report lifecycle, command authority, HTTP and restricted-role isolation."""

from contextlib import contextmanager
from datetime import timedelta
import hashlib
from io import BytesIO
from openpyxl import load_workbook
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.core.files.base import ContentFile
from django.db import connection, DatabaseError, transaction
from django.test import SimpleTestCase, TransactionTestCase, override_settings
from django.core.management import call_command, CommandError
from django.urls import reverse
from django.utils import timezone

from apps.orgs.models import Company, Domain, Membership, Role
from apps.tenancy.context import workspace_context
from apps.tenancy.testing import WorkspaceClient, expire_workspace_trial
from apps.tenant_apps.loans import models as m
from apps.tenant_apps.loans.services.pledge_book_reports import (
    LOCK_NAMESPACE,
    request_report,
    process_report_pass,
)
from . import test_pledge_book_compact as fixtures


class ReportWorkerCase(TransactionTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.role = "report_test_" + uuid4().hex
        role = connection.ops.quote_name(cls.role)
        with connection.cursor() as cursor:
            cursor.execute(f"CREATE ROLE {role} NOLOGIN NOSUPERUSER NOBYPASSRLS")
            cursor.execute(f"GRANT USAGE ON SCHEMA public TO {role}")
            cursor.execute(
                f"GRANT SELECT,INSERT,UPDATE,DELETE ON ALL TABLES IN SCHEMA public TO {role}"
            )
            cursor.execute(
                f"GRANT USAGE,SELECT ON ALL SEQUENCES IN SCHEMA public TO {role}"
            )

    @classmethod
    def tearDownClass(cls):
        with connection.cursor() as cursor:
            cursor.execute("RESET ROLE")
            role = connection.ops.quote_name(cls.role)
            cursor.execute(f"DROP OWNED BY {role}")
            cursor.execute(f"DROP ROLE {role}")
        super().tearDownClass()

    def setUp(self):
        super().setUp()
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.configuration = override_settings(
            MEDIA_ROOT=self.directory.name,
            ALLOWED_HOSTS=[*settings.ALLOWED_HOSTS, "report.test.com"],
        )
        self.configuration.enable()
        self.addCleanup(self.configuration.disable)
        self.workspace = Company(schema_name="report-workspace")
        fixtures.CompactPledgeBookTests.setup_tenant(self.workspace)
        self.workspace.save()
        Domain.objects.create(
            tenant=self.workspace, domain="report.test.com", is_primary=True
        )
        self.fixture = fixtures.CompactPledgeBookTests()
        self.fixture.tenant = self.workspace
        with workspace_context(self.workspace.pk):
            self.fixture.setUp()
        self.actor = self.workspace.owner
        self.client = WorkspaceClient(self.workspace)
        self.client.force_login(self.actor)

    @contextmanager
    def restricted(self):
        with connection.cursor() as cursor:
            cursor.execute("SET ROLE " + connection.ops.quote_name(self.role))
        try:
            yield
        finally:
            with connection.cursor() as cursor:
                cursor.execute("RESET ROLE")


class PledgeBookReportTests(ReportWorkerCase):
    def setUp(self):
        super().setUp()
        self.parameters = dict(
            license_id=self.fixture.license.pk,
            series_id=self.fixture.series.pk,
            start=str(self.fixture.day),
            end=str(self.fixture.today),
            cutoff=str(self.fixture.today),
            layout="compact_a4",
        )

    def request(self, key=None, actor=None, parameters=None):
        with workspace_context(self.workspace.pk):
            return request_report(
                workspace=self.workspace,
                actor=actor or self.actor,
                parameters=parameters or self.parameters,
                request_key=key or uuid4(),
            )

    def process(self):
        with self.restricted():
            return process_report_pass(workspace_id=self.workspace.pk)

    def refresh(self, job):
        with workspace_context(self.workspace.pk):
            job.refresh_from_db()
        return job

    def url(self, job, download=False):
        return reverse(
            (
                "workspace_loans:pledge_book_report_download"
                if download
                else "workspace_loans:pledge_book_report_status"
            ),
            args=[self.workspace.slug, job.public_id],
        )

    def test_restricted_worker_prepares_complete_private_artifact_without_book_or_financial_writes(
        self,
    ):
        job = self.request()
        self.assertTrue(self.process())
        self.refresh(job)
        self.assertEqual(job.status, "READY")
        with job.artifact.open("rb") as file:
            self.assertEqual(
                hashlib.file_digest(file, "sha256").hexdigest(), job.artifact_sha256
            )
        response = self.client.get(self.url(job, True))
        self.assertEqual(response.status_code, 200)
        self.assertIn("private", response["Cache-Control"])
        self.assertIn("attachment", response["Content-Disposition"])
        data = b"".join(response.streaming_content)
        import fitz

        with fitz.open(stream=data, filetype="pdf") as document:
            self.assertIn("00001", document[0].get_text())
        with workspace_context(self.workspace.pk):
            self.assertEqual(m.PawnLoanEvent.objects.count(), 1)
            self.assertFalse(m.PledgeBook.objects.exists())
            self.assertFalse(m.PledgeBookBatch.objects.exists())
            self.assertFalse(m.PledgeBookEntry.objects.exists())

    def test_repeated_request_is_idempotent_and_other_pending_scope_is_bounded(self):
        key = uuid4()
        first = self.request(key)
        self.assertEqual(self.request(key).pk, first.pk)
        with self.assertRaisesMessage(ValueError, "different report"):
            self.request(key, parameters=dict(self.parameters, layout="compact_a3"))
        with self.assertRaisesMessage(ValueError, "Another pledge-book"):
            self.request()

    def test_get_large_pdf_never_queues_and_csrf_post_creates_report(self):
        url = reverse("workspace_loans:pledge_book_preview", args=[self.workspace.slug])
        prepare_url = reverse(
            "workspace_loans:pledge_book_prepare", args=[self.workspace.slug]
        )
        parameters = dict(
            license=self.fixture.license.pk,
            series=self.fixture.series.pk,
            start=self.parameters["start"],
            end=self.parameters["end"],
            cutoff=self.parameters["cutoff"],
            layout="compact_a4",
            format="pdf",
        )
        with patch("apps.tenant_apps.loans.web.pledge_book.IMMEDIATE_REPORT_LIMIT", 0):
            page = self.client.get(url, parameters)
            self.assertContains(page, "prepared in the background")
            with workspace_context(self.workspace.pk):
                self.assertFalse(m.PledgeBookReportJob.objects.exists())
            client = WorkspaceClient(self.workspace, enforce_csrf_checks=True)
            client.force_login(self.actor)
            client.get(url, {"form_e": "1"})
            denied = client.post(
                prepare_url, dict(parameters, request_key=str(uuid4()))
            )
            self.assertEqual(denied.status_code, 403)
            response = client.post(
                prepare_url,
                dict(
                    parameters,
                    request_key=str(uuid4()),
                    csrfmiddlewaretoken=client.cookies["csrftoken"].value,
                ),
            )
            self.assertEqual(response.status_code, 302)

    def test_filtered_excel_offloads_only_above_limit_and_keeps_the_selection(self):
        prepare = reverse(
            "workspace_loans:pledge_book_prepare", args=[self.workspace.slug]
        )
        preview = reverse(
            "workspace_loans:pledge_book_preview", args=[self.workspace.slug]
        )
        data = dict(
            license=self.fixture.license.pk,
            series=self.fixture.series.pk,
            start=self.parameters["start"],
            end=self.parameters["end"],
            cutoff=self.parameters["cutoff"],
            format="xlsx",
            request_key=str(uuid4()),
        )
        with patch("apps.tenant_apps.loans.web.pledge_book.IMMEDIATE_EXCEL_LIMIT", 1):
            immediate = self.client.post(prepare, data)
            self.assertIn("spreadsheetml", immediate["Content-Type"])
            with workspace_context(self.workspace.pk):
                self.fixture.add_native_loans(1)
            small = self.client.post(prepare, dict(data, start=data["cutoff"]))
            self.assertIn("spreadsheetml", small["Content-Type"])
            confirmation = self.client.get(preview, data)
            self.assertContains(confirmation, "Prepare Form E Excel")
            with workspace_context(self.workspace.pk):
                self.assertFalse(m.PledgeBookReportJob.objects.exists())
            response = self.client.post(prepare, data)
            self.assertEqual(response.status_code, 302)
            self.assertEqual(self.client.post(prepare, data).url, response.url)
        with workspace_context(self.workspace.pk):
            job = m.PledgeBookReportJob.objects.get()
        self.assertEqual(job.parameters["series_id"], self.fixture.series.pk)
        self.assertEqual(job.parameters["start"], data["start"])
        self.assertEqual(self.url(job), response.url)
        with self.assertRaisesMessage(ValueError, "Another pledge-book"):
            self.request()
        self.assertTrue(self.process())
        self.assertEqual(self.refresh(job).status, "READY")
        self.assertTrue(job.storage_key.endswith(".xlsx"))
        self.assertContains(self.client.get(self.url(job)), "Download Excel")
        response = self.client.get(self.url(job, True))
        self.assertIn("spreadsheetml", response["Content-Type"])
        self.assertIn(".xlsx", response["Content-Disposition"])
        self.assertIn("private", response["Cache-Control"])
        content = b"".join(response.streaming_content)
        self.assertEqual(hashlib.sha256(content).hexdigest(), job.artifact_sha256)
        workbook = load_workbook(BytesIO(content), read_only=True)
        try:
            rows = list(workbook.active.values)
            ix = rows[1].index("Pledge number")
            self.assertEqual([r[ix] for r in rows[2:]], ["00001", "00002"])
            self.assertEqual(
                list(workbook["Form E scope"].values)[1],
                (data["start"], data["end"], data["cutoff"]),
            )
        finally:
            workbook.close()

    def test_all_licences_excel_requires_explicit_csrf_post_and_preserves_cutoff(self):
        expire_workspace_trial(self.workspace)
        get_url = reverse(
            "workspace_loans:pledge_book_snapshot_download", args=[self.workspace.slug]
        )
        prepare = reverse(
            "workspace_loans:pledge_book_prepare", args=[self.workspace.slug]
        )
        client = WorkspaceClient(self.workspace, enforce_csrf_checks=True)
        client.force_login(self.actor)
        with patch("apps.tenant_apps.loans.web.pledge_book.IMMEDIATE_EXCEL_LIMIT", 0):
            page = client.get(get_url, {"format": "xlsx"})
        self.assertContains(page, "All licences and registers")
        self.assertIn("no-store", page["Cache-Control"])
        data = dict(
            format="xlsx_all",
            cutoff=self.parameters["cutoff"],
            request_key=str(uuid4()),
        )
        self.assertEqual(client.post(prepare, data).status_code, 403)
        data["csrfmiddlewaretoken"] = client.cookies["csrftoken"].value
        self.assertEqual(
            client.post(prepare, dict(data, series=self.fixture.series.pk)).status_code,
            400,
        )
        self.assertEqual(
            client.post(
                prepare, dict(data, cutoff=self.parameters["start"])
            ).status_code,
            400,
        )
        with workspace_context(self.workspace.pk):
            self.assertFalse(m.PledgeBookReportJob.objects.exists())
        self.assertEqual(client.post(prepare, data).status_code, 302)
        with workspace_context(self.workspace.pk):
            job = m.PledgeBookReportJob.objects.get()
        self.assertTrue(job.parameters["all_licences"])
        self.assertTrue(self.process())
        self.assertEqual(self.refresh(job).status, "READY")
        response = client.get(self.url(job, True))
        workbook = load_workbook(
            BytesIO(b"".join(response.streaming_content)), read_only=True
        )
        try:
            self.assertEqual(
                list(workbook["Form E scope"].values)[1][-1], data["cutoff"]
            )
            self.assertEqual(len(list(workbook.active.values)), 3)
        finally:
            workbook.close()

    def test_excel_rechecks_access_and_source_after_storage(self):
        params = dict(
            format="xlsx", all_licences=True, cutoff=self.parameters["cutoff"]
        )
        job = self.request(parameters=params)
        with patch(
            "apps.tenant_apps.loans.services.pledge_book_reports.require_workspace_action",
            side_effect=PermissionDenied,
        ):
            self.process()
        self.assertEqual(self.refresh(job).status, "FAILED")
        job = self.request(parameters=params)
        with patch(
            "apps.tenant_apps.loans.services.pledge_book_reports.check_working_report_unchanged",
            side_effect=[None, ValueError("Changed")],
        ) as check:
            self.process()
        self.assertEqual(check.call_count, 2)
        self.assertEqual(self.refresh(job).status, "FAILED")
        self.assertFalse(job.artifact.storage.exists(job.storage_key))
        self.assertEqual(self.client.get(self.url(job, True)).status_code, 409)

    def test_permission_is_rechecked_when_worker_runs(self):
        job = self.request()
        with patch(
            "apps.tenant_apps.loans.services.pledge_book_reports.require_workspace_action",
            side_effect=PermissionDenied,
        ):
            self.process()
        self.refresh(job)
        self.assertEqual(job.status, "FAILED")
        self.assertFalse(job.artifact)
        self.assertIsNotNone(job.cleaned_at)

    def test_inactive_requester_and_suspended_workspace_fail_before_generation(self):
        for inactive_actor in (True, False):
            job = self.request()
            if inactive_actor:
                get_user_model().objects.filter(pk=self.actor.pk).update(
                    is_active=False
                )
            else:
                Company.all_objects.filter(pk=self.workspace.pk).update(
                    lifecycle_state="SUSPENDED"
                )
            self.process()
            self.assertEqual(self.refresh(job).status, "FAILED")
            get_user_model().objects.filter(pk=self.actor.pk).update(is_active=True)
            Company.all_objects.filter(pk=self.workspace.pk).update(
                lifecycle_state="ACTIVE"
            )

    def test_foreign_storage_pointer_is_never_written_read_or_deleted(self):
        job = self.request()
        storage = job.artifact.storage
        storage.save("important-preserved.pdf", ContentFile(b"keep"))
        with workspace_context(self.workspace.pk):
            m.PledgeBookReportJob.objects.filter(pk=job.pk).update(
                storage_key="important-preserved.pdf"
            )
        self.process()
        self.refresh(job)
        self.assertEqual(job.status, "FAILED")
        with storage.open("important-preserved.pdf") as file:
            self.assertEqual(file.read(), b"keep")
        self.assertIsNotNone(job.cleaned_at)

    def test_read_only_subscription_retains_only_the_reviewed_export_routes(self):
        expire_workspace_trial(self.workspace)
        preview = reverse(
            "workspace_loans:pledge_book_preview", args=[self.workspace.slug]
        )
        prepare = reverse(
            "workspace_loans:pledge_book_prepare", args=[self.workspace.slug]
        )
        self.assertEqual(self.client.get(preview).status_code, 200)
        parameters = dict(
            license=self.fixture.license.pk,
            series=self.fixture.series.pk,
            start=self.parameters["start"],
            end=self.parameters["end"],
            cutoff=self.parameters["cutoff"],
            layout="compact_a4",
            format="pdf",
            request_key=str(uuid4()),
        )
        with patch("apps.tenant_apps.loans.web.pledge_book.IMMEDIATE_REPORT_LIMIT", 0):
            response = self.client.post(prepare, parameters)
        self.assertEqual(response.status_code, 302)
        self.process()
        with workspace_context(self.workspace.pk):
            job = m.PledgeBookReportJob.objects.get(requested_by=self.actor)
        self.assertEqual(self.client.get(self.url(job)).status_code, 200)
        response = self.client.get(self.url(job, True))
        self.assertEqual(response.status_code, 200)
        response.close()
        from apps.subscriptions.route_policy import read_route_allowed

        self.assertFalse(
            read_route_allowed("workspace_loans:pledge_book_review", "POST")
        )

    def test_partial_render_failure_never_publishes_a_pdf(self):
        job = self.request()
        with patch(
            "apps.tenant_apps.loans.services.pledge_book_reports.render_compact_pledge_book",
            side_effect=ValueError("Fictional source failure"),
        ):
            self.process()
        self.refresh(job)
        self.assertEqual(job.status, "FAILED")
        self.assertEqual(self.client.get(self.url(job, True)).status_code, 409)

    def test_changes_during_preparation_require_a_new_report(self):
        job = self.request()
        with patch(
            "apps.tenant_apps.loans.services.pledge_book_reports.check_working_report_unchanged",
            side_effect=ValueError("Source changed"),
        ):
            self.process()
        self.refresh(job)
        self.assertEqual(job.status, "FAILED")
        self.assertFalse(job.artifact)

    def test_interrupted_claim_is_failed_and_its_staging_object_cleaned(self):
        job = self.request()
        job.artifact.storage.save(job.storage_key, ContentFile(b"interrupted"))
        with workspace_context(self.workspace.pk):
            m.PledgeBookReportJob.objects.filter(pk=job.pk).update(status="RUNNING")
        self.process()
        self.refresh(job)
        self.assertEqual(job.status, "FAILED")
        self.assertFalse(job.artifact.storage.exists(job.storage_key))

    def test_another_worker_skips_a_live_claim(self):
        import psycopg2

        job = self.request()
        other = psycopg2.connect(**connection.get_connection_params())
        try:
            with other.cursor() as cursor:
                cursor.execute(
                    "SELECT pg_advisory_lock(%s,%s)", [LOCK_NAMESPACE, job.pk]
                )
            self.assertFalse(self.process())
            self.assertEqual(self.refresh(job).status, "QUEUED")
        finally:
            other.close()

    def test_expiry_blocks_download_and_cleanup_removes_only_the_job_object(self):
        job = self.request()
        self.process()
        self.refresh(job)
        job.artifact.storage.save("unrelated-preserved.pdf", ContentFile(b"keep"))
        with workspace_context(self.workspace.pk):
            m.PledgeBookReportJob.objects.filter(pk=job.pk).update(
                expires_at=timezone.now() - timedelta(hours=2)
            )
        self.assertEqual(self.client.get(self.url(job, True)).status_code, 409)
        self.process()
        self.refresh(job)
        self.assertEqual(job.status, "EXPIRED")
        self.assertFalse(job.artifact.storage.exists(job.storage_key))
        self.assertTrue(job.artifact.storage.exists("unrelated-preserved.pdf"))

    def test_corrupt_artifact_and_other_actor_are_denied(self):
        job = self.request()
        self.process()
        self.refresh(job)
        with job.artifact.storage.open(job.storage_key, "wb") as file:
            file.write(b"altered")
        self.assertEqual(self.client.get(self.url(job, True)).status_code, 409)
        viewer = get_user_model().objects.create_user(username="report-viewer")
        role, _ = Role.objects.get_or_create(name="Viewer")
        Membership.objects.create(company=self.workspace, user=viewer, role=role)
        self.client.force_login(viewer)
        self.assertEqual(self.client.get(self.url(job)).status_code, 403)

    def test_runtime_rls_hides_jobs_without_context_and_rejects_foreign_dml(self):
        job = self.request()
        other = Company(
            schema_name="other-report",
            name="Other report workspace",
            owner=self.actor,
            creator=self.actor,
        )
        other.save()
        with self.restricted():
            self.assertFalse(m.PledgeBookReportJob.objects.exists())
            with workspace_context(other.pk):
                self.assertFalse(
                    m.PledgeBookReportJob.objects.filter(pk=job.pk).exists()
                )
                with self.assertRaises(DatabaseError), transaction.atomic():
                    m.PledgeBookReportJob.objects.bulk_create(
                        [
                            m.PledgeBookReportJob(
                                workspace=self.workspace,
                                requested_by=self.actor,
                                request_key=uuid4(),
                                parameters=self.parameters,
                                storage_key="foreign",
                                expires_at=timezone.now(),
                            )
                        ]
                    )
            with workspace_context(self.workspace.pk):
                with self.assertRaises(DatabaseError), transaction.atomic():
                    m.PledgeBookReportJob.objects.filter(pk=job.pk).update(
                        workspace=other
                    )

    def test_worker_rejects_owner_and_nested_request_context(self):
        with self.assertRaises(PermissionDenied):
            process_report_pass(workspace_id=self.workspace.pk)
        with (
            workspace_context(self.workspace.pk),
            self.assertRaisesMessage(ValueError, "surrounding"),
        ):
            process_report_pass(workspace_id=self.workspace.pk)

    def test_retained_reports_block_migration_downgrade(self):
        from importlib import import_module

        self.request()
        migration = import_module(
            "apps.tenant_apps.loans.migrations.0097_pledge_book_report_job"
        )
        guard = migration.Migration.operations[-1].reverse_sql
        with self.restricted(), workspace_context(self.workspace.pk):
            with (
                self.assertRaisesMessage(DatabaseError, "Retained temporary reports"),
                transaction.atomic(),
            ):
                with connection.cursor() as cursor:
                    cursor.execute(guard)


class PledgeBookReportCommandTests(SimpleTestCase):
    def test_idle_polling_is_bounded_and_any_queue_resets_the_delay(self):
        from apps.tenant_apps.loans.management.commands import (
            prepare_pledge_book_reports as worker,
        )

        waits = []

        def wait(seconds):
            waits.append(seconds)
            if len(waits) == 8:
                raise KeyboardInterrupt

        with (
            patch.object(worker.time, "sleep", side_effect=wait),
            patch.object(worker, "close_old_connections"),
            patch.object(worker, "process_report_pass", return_value=False),
            patch.object(worker, "process_summary_pass", return_value=False),
            patch.object(
                worker,
                "process_workbook_pass",
                side_effect=[False] * 5 + [True, False, False],
            ),
        ):
            call_command(
                "prepare_pledge_book_reports", workspace_id=[1], repeat_seconds=5
            )
        self.assertEqual(waits, [5, 10, 20, 30, 30, 5, 5, 10])

    def test_termination_wakes_idle_wait_and_finishes_only_the_active_queue(self):
        from apps.tenant_apps.loans.management.commands import (
            prepare_pledge_book_reports as worker,
        )

        for idle in (False, True):
            with (
                self.subTest(idle=idle),
                patch.object(worker.signal, "signal") as register,
                patch.object(worker.time, "sleep") as sleep,
                patch.object(worker, "close_old_connections") as close,
                patch.object(worker, "process_report_pass") as report,
                patch.object(
                    worker, "process_summary_pass", return_value=False
                ) as summary,
                patch.object(
                    worker, "process_workbook_pass", return_value=False
                ) as book,
            ):

                def terminate(*args, **kwargs):
                    handler = register.call_args.args[1]
                    handler(worker.signal.SIGTERM, None)
                    return True

                sleep.side_effect = (
                    terminate if idle else AssertionError("slept after stop")
                )
                report.side_effect = [False, False] if idle else terminate
                call_command(
                    "prepare_pledge_book_reports", workspace_id=[1, 2], repeat_seconds=5
                )
                self.assertEqual(register.call_count, 2)
                register.assert_called_with(
                    worker.signal.SIGTERM, register.return_value
                )
                if idle:
                    sleep.assert_called_once_with(5)
                    self.assertEqual(report.call_count, 2)
                else:
                    report.assert_called_once_with(workspace_id=1)
                    summary.assert_not_called()
                    book.assert_not_called()
                    self.assertEqual(close.call_count, 2)

    def test_scope_is_explicit_and_invalid_worker_bounds_are_rejected(self):
        for arguments in (
            (),
            ("--workspace-id", "0"),
            ("--workspace-id", "1", "--repeat-seconds", "1"),
            ("--all-workspaces", "--workspace-id", "1"),
        ):
            with self.subTest(arguments=arguments), self.assertRaises(CommandError):
                call_command("prepare_pledge_book_reports", *arguments)
