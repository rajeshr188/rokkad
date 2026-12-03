import uuid
from datetime import date, timedelta
from decimal import Decimal
from io import StringIO
from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.contrib.auth import get_user_model
from django.db import DatabaseError, connection, transaction
from django.core.management import call_command
from django.utils import timezone
from django.test import override_settings
from apps.tenancy.testing import WorkspaceTestCase

from apps.orgs.models import Membership, Role
from apps.tenant_apps.loans.domain import (
    PawnLoanNoticeChannel,
    PawnLoanNoticeKind,
    PawnLoanNoticeStatus,
    PawnLoanState,
    TransactionKind,
)
from apps.tenant_apps.loans.integrations import PawnNoticeDeliveryReceipt
from apps.tenant_apps.loans.models import (
    LoanLicense,
    LoanSeries,
    PawnLoan,
    PawnLoanCurrentBalance,
    PawnLoanEvent,
    PawnLoanNotice,
    PawnCollateralItem,
    LoanOperationalNotice,
)
from apps.tenant_apps.loans.selectors import get_pawn_loan_notice_rows
from apps.tenant_apps.loans.services import (
    PawnLoanNoticeError,
    create_pawn_loan_notice,
    dispatch_due_pawn_loan_notices,
    dispatch_pawn_loan_notice,
    create_license_expiry_notice,
    create_verification_discrepancy_notice,
    create_storage_location,
    place_or_transfer_collateral,
    start_physical_verification,
    record_physical_verification_observation,
    complete_physical_verification,
)
from apps.tenant_apps.notify_v2.models import NotificationEvent, NotificationJob
from apps.tenant_apps.party.models import Party
from apps.tenant_apps.loans.tests.factories import ensure_test_product_version


class PawnLoanNoticeTests(WorkspaceTestCase):
    test_schema_name = f"loans_notices_{uuid.uuid4().hex[:8]}"
    test_domain = f"loans-notices-{uuid.uuid4().hex[:8]}.test.com"

    @classmethod
    def get_test_schema_name(cls):
        return cls.test_schema_name

    @classmethod
    def get_test_tenant_domain(cls):
        return cls.test_domain

    @classmethod
    def setup_tenant(cls, tenant):
        owner, _ = get_user_model().objects.get_or_create(
            username="loans-notice-owner",
            defaults={"email": "loans-notice-owner@example.com"},
        )
        tenant.name = f"Loans Notices {uuid.uuid4().hex[:8]}"
        tenant.owner = owner
        tenant.creator = owner

    def setUp(self):
        super().setUp()
        owner_role, _ = Role.objects.get_or_create(name="Owner")
        Membership.objects.get_or_create(
            user=self.tenant.owner,
            company=self.tenant,
            defaults={"role": owner_role},
        )
        self.actor = get_user_model().objects.create_user(
            username=f"notice-{uuid.uuid4().hex[:8]}",
            email=f"notice-{uuid.uuid4().hex[:8]}@example.com",
        )
        member_role, _ = Role.objects.get_or_create(name="Member")
        Membership.objects.create(
            user=self.actor, company=self.tenant, role=member_role
        )
        borrower = Party.objects.create(
            display_name="Notice Borrower",
            primary_email="borrower@example.com",
            primary_phone="+919999999999",
        )
        license = LoanLicense.objects.create(
            workspace=self.tenant,
            name="Notice License",
            license_number=f"NOTICE-{uuid.uuid4().hex[:8]}",
            issued_on=date(2026, 1, 1),
            expires_on=date(2027, 1, 1),
        )
        series = LoanSeries.objects.create(license=license, name="Main", code="N")
        self.loan = PawnLoan.objects.create(
            workspace=self.tenant,
            license=license,
            series=series,
            product_version=ensure_test_product_version(self.tenant),
            borrower=borrower,
            loan_number=f"PL-N-{uuid.uuid4().hex[:6]}",
            state=PawnLoanState.ACTIVE.value,
            principal_amount=Decimal("50000.00"),
            monthly_interest_rate=Decimal("2.000000"),
            loan_date=timezone.localdate() - timedelta(days=10),
            tenure_months=3,
            created_by=self.actor,
            updated_by=self.actor,
        )
        PawnLoanEvent.objects.create(
            loan=self.loan,
            event_kind=TransactionKind.DISBURSAL.value,
            effective_date=self.loan.loan_date,
            payload={"values": {"principal": "50000", "interest": "0", "fees": "0"}},
            payload_fingerprint="d" * 64,
            idempotency_key=f"notice-disbursal-{uuid.uuid4().hex}",
            created_by=self.actor,
        )

    def test_notice_creation_and_manual_retry_recheck_actor_permissions(self):
        from django.core.exceptions import PermissionDenied
        from unittest.mock import patch
        from apps.tenant_apps.loans.services import retry_pawn_loan_notice

        notice = self._create_notice(request_key="permission-replay")
        with patch(
            "apps.tenant_apps.loans.services.pawn_notices.dispatch_pawn_loan_notice"
        ) as dispatch:
            retry_pawn_loan_notice(notice.pk, actor=self.actor)
            dispatch.assert_called_once_with(notice.pk)
        viewer, _ = Role.objects.get_or_create(name="Viewer")
        Membership.objects.filter(user=self.actor, company=self.tenant).update(
            role=viewer
        )
        for actor in (self.actor, None):
            with self.assertRaises(PermissionDenied):
                create_pawn_loan_notice(
                    self.loan.pk,
                    notice_kind=notice.notice_kind,
                    channel=notice.channel,
                    request_key="permission-replay",
                    actor=actor,
                    dispatch_due=False,
                )
            with patch(
                "apps.tenant_apps.loans.services.pawn_notices.dispatch_pawn_loan_notice"
            ) as dispatch:
                with self.assertRaises(PermissionDenied):
                    retry_pawn_loan_notice(notice.pk, actor=actor)
                dispatch.assert_not_called()
        self.assertEqual(PawnLoanNotice.objects.count(), 1)
        self.assertEqual(NotificationJob.objects.count(), 1)

    def test_notice_intent_creates_notify_job_without_duplicating_delivery_state(self):
        notice = self._create_notice()

        self.assertTrue(
            NotificationEvent.objects.filter(pk=notice.notification_event_id).exists()
        )
        job = NotificationJob.objects.get(pk=notice.notification_job_id)
        self.assertEqual(job.status, NotificationJob.Status.QUEUED)
        self.assertEqual(job.event.source_app, "loans")
        self.assertEqual(job.event.source_model, "PawnLoan")
        self.assertEqual(job.event.source_pk, str(self.loan.pk))
        self.assertEqual(notice.payload_snapshot["loans"][0]["total_due"], "50000.00")
        model_fields = {field.name for field in PawnLoanNotice._meta.fields}
        self.assertFalse(
            {"status", "sent_at", "failure_reason", "external_reference"} & model_fields
        )

    def test_request_key_is_idempotent_and_conflicting_reuse_fails(self):
        first = self._create_notice(request_key="same-request")
        repeat = self._create_notice(request_key="same-request")

        self.assertEqual(repeat.pk, first.pk)
        self.assertEqual(PawnLoanNotice.objects.count(), 1)
        self.assertEqual(NotificationJob.objects.count(), 1)
        with self.assertRaises(PawnLoanNoticeError):
            self._create_notice(
                request_key="same-request",
                channel=PawnLoanNoticeChannel.SMS,
            )
        with self.assertRaisesRegex(PawnLoanNoticeError, "different schedule"):
            self._create_notice(
                request_key="same-request",
                scheduled_for=timezone.now() + timedelta(days=1),
            )

    def test_auction_and_ineligible_overdue_notice_fail_closed(self):
        with self.assertRaisesRegex(PawnLoanNoticeError, "source auction"):
            self._create_notice(notice_kind=PawnLoanNoticeKind.AUCTION_NOTICE)
        with self.assertRaisesRegex(PawnLoanNoticeError, "not overdue"):
            self._create_notice(notice_kind=PawnLoanNoticeKind.OVERDUE_NOTICE)

        self.assertFalse(PawnLoanNotice.objects.exists())
        self.assertFalse(NotificationJob.objects.exists())

    def test_dispatch_result_and_detail_row_derive_status_from_notify(self):
        notice = self._create_notice()
        sent_at = timezone.now()
        result = dispatch_pawn_loan_notice(
            notice.pk,
            delivery_handler=lambda _job_id: PawnNoticeDeliveryReceipt(
                status=PawnLoanNoticeStatus.SENT.value,
                external_reference="mock-123",
                sent_at=sent_at,
            ),
        )

        self.assertEqual(result.notice.pk, notice.pk)
        self.assertEqual(result.delivery.external_reference, "mock-123")
        job = NotificationJob.objects.get(pk=notice.notification_job_id)
        job.provider_message_id = "notify-456"
        job.status = NotificationJob.Status.SENT
        job.sent_at = sent_at
        job.attempt_count = 2
        job.last_attempt_at = sent_at
        job.save(
            update_fields=[
                "provider_message_id",
                "status",
                "sent_at",
                "attempt_count",
                "last_attempt_at",
                "modified",
            ]
        )
        row = get_pawn_loan_notice_rows(self.loan)[0]
        self.assertEqual(row.status, PawnLoanNoticeStatus.SENT.value)
        self.assertEqual(row.external_reference, "notify-456")
        self.assertEqual(row.attempt_count, 2)
        self.assertEqual(row.last_attempt_at, sent_at)
        duplicate_handler = Mock()
        repeated = dispatch_pawn_loan_notice(
            notice.pk,
            delivery_handler=duplicate_handler,
        )
        self.assertEqual(repeated.delivery.status, PawnLoanNoticeStatus.SENT.value)
        duplicate_handler.assert_not_called()

    def test_scheduler_uses_as_of_and_only_dispatches_notify_queued_jobs(self):
        future = timezone.now() + timedelta(days=2)
        notice = self._create_notice(scheduled_for=future)

        with patch(
            "apps.tenant_apps.loans.services.pawn_notices.deliver_pawn_notice_job",
            return_value=PawnNoticeDeliveryReceipt(
                status=PawnLoanNoticeStatus.SENT.value,
                external_reference="scheduled-1",
                sent_at=future,
            ),
        ) as delivery:
            summary = dispatch_due_pawn_loan_notices(as_of=future, limit=10)

        self.assertEqual(summary.due_count, 1)
        self.assertEqual(summary.sent_count, 1)
        self.assertEqual(summary.failed_count, 0)
        delivery.assert_called_once_with(notice.notification_job_id)

    def test_dispatch_command_reports_tenant_scheduler_summary(self):
        output = StringIO()
        with patch(
            "apps.tenant_apps.loans.management.commands.dispatch_pawn_loan_notices.dispatch_due_pawn_loan_notices",
            return_value=SimpleNamespace(due_count=2, sent_count=1, failed_count=1),
        ) as scheduler:
            call_command(
                "dispatch_pawn_loan_notices",
                workspace_id=self.tenant.pk,
                as_of="2026-08-06T10:00:00+05:30",
                limit=25,
                stdout=output,
            )

        self.assertIn("due=2, sent=1, failed=1", output.getvalue())
        scheduler.assert_called_once()
        self.assertEqual(scheduler.call_args.kwargs["limit"], 25)

    @override_settings(
        STORAGES={
            "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
            "staticfiles": {
                "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
            },
        }
    )
    def test_direct_notice_register_and_operational_retry_routes(self):
        from django.urls import reverse, resolve
        from django.contrib.staticfiles.storage import (
            StaticFilesStorage,
            staticfiles_storage,
        )
        from apps.tenant_apps.loans.services.operational_notices import (
            LoanOperationalNoticeError,
        )

        staticfiles_storage._wrapped = StaticFilesStorage()
        self.start_active_trial()
        client = self.make_workspace_client()
        client.force_login(self.tenant.owner)
        customer_notice = self._create_notice(request_key="register-http")
        NotificationJob.objects.filter(pk=customer_notice.notification_job_id).update(
            status=NotificationJob.Status.FAILED
        )
        listing = reverse(
            "workspace_loans:pawn_loan_notice_list",
            kwargs={"workspace_slug": self.tenant.slug},
        )
        customer_retry = reverse(
            "workspace_loans:pawn_loan_notice_retry",
            args=[self.tenant.slug, self.loan.pk, customer_notice.pk],
        )
        self.assertEqual(resolve(listing).namespace, "workspace_loans")
        page = client.get(listing)
        self.assertContains(page, f'action="{listing}"')
        self.assertContains(page, customer_notice.loan.loan_number)
        self.assertContains(page, f'action="{customer_retry}"')
        self.assertNotContains(page, 'href="/loans/')
        self.assertNotContains(
            client.get(listing, {"q": "no-matching-notice"}),
            customer_notice.loan.loan_number,
        )
        PawnLoanCurrentBalance.objects.create(
            workspace=self.tenant,
            loan=self.loan,
            principal_outstanding=self.loan.principal_amount,
            interest_outstanding=0,
            fees_outstanding=0,
            position_date=timezone.localdate(),
            source=PawnLoanCurrentBalance.Source.CURRENT_STATE,
            source_fingerprint="notice-register-test",
        )
        page = client.get(listing)
        self.assertContains(page, customer_notice.loan.loan_number)
        self.assertNotContains(page, f'action="{customer_retry}"')
        self.assertEqual(client.post(customer_retry).status_code, 404)
        self.loan.license.expires_on = timezone.localdate() + timedelta(days=10)
        self.loan.license.save(update_fields=["expires_on", "updated_at"])
        notice = create_license_expiry_notice(
            self.loan.license_id,
            request_key="retry-http",
            actor=self.tenant.owner,
            dispatch_due=False,
        )
        retry = reverse(
            "workspace_loans:operational_notice_retry",
            kwargs={
                "workspace_slug": self.tenant.slug,
                "notice_pk": notice.pk,
            },
        )
        destination = reverse(
            "workspace_slug_loans_dispatch",
            kwargs={
                "workspace_slug": self.tenant.slug,
                "loans_path": f"setup/licenses/{self.loan.license_id}/",
            },
        )
        self.assertEqual(client.get(retry).status_code, 405)
        client.handler.enforce_csrf_checks = True
        self.assertEqual(client.post(retry).status_code, 403)
        client.handler.enforce_csrf_checks = False
        with patch(
            "apps.tenant_apps.loans.services.operational_notices.dispatch_operational_notice",
            return_value=SimpleNamespace(delivery=SimpleNamespace(status="SENT")),
        ) as dispatch:
            self.assertRedirects(
                client.post(retry), destination, fetch_redirect_response=False
            )
            dispatch.assert_called_once_with(notice.pk)
        with patch(
            "apps.tenant_apps.loans.web.operational_notice_actions.retry_operational_notice",
            side_effect=LoanOperationalNoticeError("Scheduled for later"),
        ):
            self.assertRedirects(
                client.post(retry), destination, fetch_redirect_response=False
            )
        missing = reverse(
            "workspace_loans:operational_notice_retry",
            kwargs={
                "workspace_slug": self.tenant.slug,
                "notice_pk": notice.pk + 100000,
            },
        )
        self.assertEqual(client.post(missing).status_code, 404)
        viewer, _ = Role.objects.get_or_create(name="Viewer")
        Membership.objects.filter(user=self.actor, company=self.tenant).update(
            role=viewer
        )
        client.force_login(self.actor)
        with patch(
            "apps.tenant_apps.loans.web.operational_notice_actions.retry_operational_notice"
        ) as retry_service:
            self.assertEqual(client.get(listing).status_code, 403)
            self.assertEqual(client.post(retry).status_code, 403)
            retry_service.assert_not_called()

    @override_settings(
        STORAGES={
            "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
            "staticfiles": {
                "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
            },
        }
    )
    def test_direct_customer_notice_creation_and_retry(self):
        from django.urls import reverse, resolve
        from django.contrib.staticfiles.storage import (
            StaticFilesStorage,
            staticfiles_storage,
        )

        staticfiles_storage._wrapped = StaticFilesStorage()
        self.start_active_trial()
        client = self.make_workspace_client()
        client.force_login(self.actor)
        create = reverse(
            "workspace_loans:pawn_loan_notice_create",
            kwargs={
                "workspace_slug": self.tenant.slug,
                "pk": self.loan.pk,
            },
        )
        detail = reverse(
            "workspace_slug_loan_detail",
            kwargs={
                "workspace_slug": self.tenant.slug,
                "pk": self.loan.pk,
            },
        )
        page = client.get(create, {"kind": "REPAYMENT_REMINDER"})
        self.assertEqual(resolve(create).namespace, "workspace_loans")
        self.assertContains(page, f'action="{create}"')
        self.assertNotContains(page, 'href="/loans/')
        self.assertEqual(
            page.context["form"]["notice_kind"].value(), "REPAYMENT_REMINDER"
        )
        payload = {
            "notice_kind": "REPAYMENT_REMINDER",
            "channel": "EMAIL",
            "request_key": "http-customer",
            "scheduled_for": (timezone.now() + timedelta(days=1)).isoformat(),
        }
        invalid = client.post(create, payload)
        self.assertIn("confirm_notice_snapshot", invalid.context["form"].errors)
        self.assertFalse(
            PawnLoanNotice.objects.filter(request_key="http-customer").exists()
        )
        payload["confirm_notice_snapshot"] = "on"
        self.assertRedirects(
            client.post(create, payload), detail, fetch_redirect_response=False
        )
        self.assertRedirects(
            client.post(create, payload), detail, fetch_redirect_response=False
        )
        notice = PawnLoanNotice.objects.get(request_key="http-customer")
        retry = reverse(
            "workspace_loans:pawn_loan_notice_retry",
            kwargs={
                "workspace_slug": self.tenant.slug,
                "pk": self.loan.pk,
                "notice_pk": notice.pk,
            },
        )
        self.assertEqual(client.get(retry).status_code, 405)
        client.handler.enforce_csrf_checks = True
        self.assertEqual(client.post(retry).status_code, 403)
        self.assertEqual(client.post(create, payload).status_code, 403)
        client.handler.enforce_csrf_checks = False
        with patch(
            "apps.tenant_apps.loans.services.pawn_notices.dispatch_pawn_loan_notice",
            return_value=SimpleNamespace(delivery=SimpleNamespace(status="SENT")),
        ) as delivery:
            self.assertRedirects(
                client.post(retry), detail, fetch_redirect_response=False
            )
            delivery.assert_called_once_with(notice.pk)
        with patch(
            "apps.tenant_apps.loans.web.pawn_notice_actions.retry_pawn_loan_notice",
            side_effect=PawnLoanNoticeError("Scheduled for later"),
        ):
            self.assertRedirects(
                client.post(retry), detail, fetch_redirect_response=False
            )
        viewer, _ = Role.objects.get_or_create(name="Viewer")
        Membership.objects.filter(user=self.actor, company=self.tenant).update(
            role=viewer
        )
        self.assertEqual(client.get(create).status_code, 403)
        self.assertEqual(client.post(create, payload).status_code, 403)
        self.assertEqual(client.post(retry).status_code, 403)

    def test_license_expiry_alert_is_owner_addressed_and_notify_backed(self):
        self.loan.license.expires_on = timezone.localdate() + timedelta(days=10)
        self.loan.license.save(update_fields=["expires_on", "updated_at"])
        notice = create_license_expiry_notice(
            self.loan.license_id,
            request_key="license-expiry-1",
            actor=self.tenant.owner,
            dispatch_due=False,
        )
        self.assertEqual(notice.recipient_email, self.tenant.owner.email)
        self.assertEqual(notice.payload_snapshot["license"]["days_remaining"], 10)
        job = NotificationJob.objects.get(pk=notice.notification_job_id)
        self.assertEqual(job.event.event_type.key, "loans.license_expiry")
        self.assertEqual(job.event.source_model, "LoanLicense")
        repeated = create_license_expiry_notice(
            self.loan.license_id,
            request_key="license-expiry-1",
            actor=self.tenant.owner,
            dispatch_due=False,
        )
        self.assertEqual(repeated.pk, notice.pk)
        with self.assertRaises(DatabaseError), transaction.atomic():
            LoanOperationalNotice.objects.filter(pk=notice.pk).update(
                recipient_email="changed@example.com"
            )

    def test_completed_verification_discrepancy_alert_snapshots_operational_truth(self):
        item = PawnCollateralItem.objects.create(
            loan=self.loan,
            description="Notice ring",
            metal="GOLD",
            gross_weight=Decimal("2.1000"),
            net_weight=Decimal("2.0000"),
            purity_percentage=Decimal("91.6000"),
        )
        owner = self.tenant.owner
        branch = create_storage_location(
            workspace=self.tenant,
            level="BRANCH",
            code="N-BR",
            name="Branch",
            actor=owner,
        )
        vault = create_storage_location(
            workspace=self.tenant,
            parent=branch,
            level="VAULT",
            code="N-V",
            name="Vault",
            actor=owner,
        )
        cabinet = create_storage_location(
            workspace=self.tenant,
            parent=vault,
            level="CABINET",
            code="N-C",
            name="Cabinet",
            actor=owner,
        )
        box = create_storage_location(
            workspace=self.tenant,
            parent=cabinet,
            level="BOX",
            code="N-BOX",
            name="Box",
            actor=owner,
        )
        place_or_transfer_collateral(
            item.pk, destination_id=box.pk, reason="", actor=owner
        )
        session = start_physical_verification(scope_location_id=vault.pk, actor=owner)
        observation = record_physical_verification_observation(
            session.pk,
            collateral_item_id=item.pk,
            classification="MISSING",
            notes="Not found during count",
            actor=owner,
        )
        complete_physical_verification(session.pk, actor=owner)
        notice = create_verification_discrepancy_notice(
            observation.pk,
            request_key="verification-alert-1",
            actor=self.tenant.owner,
            dispatch_due=False,
        )
        self.assertEqual(
            notice.payload_snapshot["verification"]["classification"], "MISSING"
        )
        self.assertEqual(
            notice.payload_snapshot["collateral"]["loan_number"], self.loan.loan_number
        )
        job = NotificationJob.objects.get(pk=notice.notification_job_id)
        self.assertEqual(job.event.event_type.key, "loans.verification_discrepancy")
        self.assertEqual(job.event.source_model, "PawnPhysicalVerificationObservation")

    def test_operational_alert_commands_deny_before_queue_or_delivery(self):
        from django.core.exceptions import PermissionDenied
        from apps.tenant_apps.loans.services import retry_operational_notice
        from functools import partial

        commands = (
            partial(
                create_license_expiry_notice, self.loan.license_id, request_key="denied"
            ),
            partial(
                create_verification_discrepancy_notice, 999999, request_key="denied"
            ),
            partial(retry_operational_notice, 999999),
        )
        with patch(
            "apps.tenant_apps.loans.services.operational_notices.create_operational_notice_job"
        ) as queue:
            with patch(
                "apps.tenant_apps.loans.services.operational_notices.dispatch_operational_notice"
            ) as dispatch:
                for actor in (None, self.actor):
                    for command in commands:
                        with self.assertRaises(PermissionDenied):
                            command(actor=actor)
                queue.assert_not_called()
                dispatch.assert_not_called()
        self.assertEqual(LoanOperationalNotice.objects.count(), 0)

    def test_operational_alert_replay_revalidates_admin_and_keeps_worker_delivery(self):
        from django.core.exceptions import PermissionDenied
        from apps.tenant_apps.loans.services import retry_operational_notice
        from apps.tenant_apps.loans.services.operational_notices import (
            dispatch_operational_notice,
        )

        role, _ = Role.objects.get_or_create(name="Admin")
        Membership.objects.filter(user=self.actor, company=self.tenant).update(
            role=role
        )
        self.loan.license.expires_on = timezone.localdate() + timedelta(days=10)
        self.loan.license.save(update_fields=["expires_on", "updated_at"])
        notice = create_license_expiry_notice(
            self.loan.license_id,
            request_key="replay",
            actor=self.actor,
            dispatch_due=False,
        )
        with patch(
            "apps.tenant_apps.loans.services.operational_notices.dispatch_operational_notice"
        ) as dispatch:
            retry_operational_notice(notice.pk, actor=self.actor)
            dispatch.assert_called_once_with(notice.pk)
        # Verification creation retains its stricter Owner policy.
        with self.assertRaises(PermissionDenied):
            create_verification_discrepancy_notice(
                999999, request_key="owner-only", actor=self.actor
            )
        Membership.objects.filter(user=self.actor, company=self.tenant).delete()
        with self.assertRaises(PermissionDenied):
            create_license_expiry_notice(
                self.loan.license_id, request_key="replay", actor=self.actor
            )
        with self.assertRaises(PermissionDenied):
            retry_operational_notice(notice.pk, actor=self.actor)
        with patch(
            "apps.tenant_apps.loans.services.operational_notices.dispatch_linked_notice"
        ) as deliver:
            dispatch_operational_notice(notice.pk)
            deliver.assert_called_once()

    def _create_notice(
        self,
        *,
        request_key=None,
        notice_kind=PawnLoanNoticeKind.REPAYMENT_REMINDER,
        channel=PawnLoanNoticeChannel.EMAIL,
        scheduled_for=None,
    ):
        return create_pawn_loan_notice(
            self.loan.pk,
            notice_kind=notice_kind,
            channel=channel,
            request_key=request_key or uuid.uuid4().hex,
            scheduled_for=scheduled_for,
            actor=self.actor,
            dispatch_due=False,
        )
