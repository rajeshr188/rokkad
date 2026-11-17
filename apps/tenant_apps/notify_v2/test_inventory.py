from contextlib import nullcontext
from io import StringIO
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from django.core.management.base import CommandError, OutputWrapper
from django.test import SimpleTestCase
from django.contrib.auth import get_user_model

from apps.tenant_apps.notify_v2.inventory import notify_v2_inventory
from apps.tenant_apps.notify_v2.models import (
    NotificationArtifact,
    NotificationAttemptLog,
    NotificationBatch,
    NotificationEvent,
    NotificationEventType,
    NotificationJob,
    NotificationPolicy,
    NotificationRecipient,
    NotificationTemplate,
)
from apps.tenancy.testing import WorkspaceTestCase


class NotifyInventoryContractTests(SimpleTestCase):
    def test_report_shape_excludes_identity_content_and_raw_evidence(self):
        queryset = MagicMock()
        queryset.values.return_value.annotate.return_value.order_by.return_value = []
        aggregate = {
            "count": 0,
            "active_count": 0,
            "latest_created": None,
            "latest_modified": None,
        }
        queryset.aggregate.return_value = aggregate

        manager_targets = (
            "NotificationEventType",
            "NotificationEvent",
            "NotificationPolicy",
            "NotificationTemplate",
            "NotificationRecipient",
            "NotificationBatch",
            "NotificationJob",
            "NotificationAttemptLog",
            "NotificationArtifact",
            "WhatsAppCloudIntegration",
            "WhatsAppAcceptanceRun",
            "WhatsAppAcceptanceResult",
            "WhatsAppCloudWebhookReceipt",
        )
        patches = [
            patch(
                f"apps.tenant_apps.notify_v2.inventory.{name}.objects",
                queryset,
            )
            for name in manager_targets
        ]
        for context in patches:
            context.start()
            self.addCleanup(context.stop)

        report = notify_v2_inventory()
        self.assertEqual(report["contract"], "notify-v2-aggregate-inventory/1")
        self.assertEqual(
            set(report),
            {
                "contract",
                "event_types",
                "events",
                "policies",
                "templates",
                "recipients",
                "batches",
                "jobs",
                "attempts",
                "artifacts",
                "whatsapp",
            },
        )
        serialized_keys = " ".join(_all_keys(report)).lower()
        for forbidden in (
            "name_snapshot",
            "email",
            "phone",
            "address",
            "message",
            "payload",
            "file",
            "provider_message_id",
            "source_pk",
        ):
            self.assertNotIn(forbidden, serialized_keys)

    def test_operator_command_enforces_read_only_scoped_snapshot(self):
        from apps.tenant_apps.notify_v2.management.commands.check_notify_v2_inventory import (
            Command,
        )

        cursor = MagicMock()
        cursor.__enter__.return_value = cursor
        connection = SimpleNamespace(
            vendor="postgresql",
            in_atomic_block=False,
            cursor=MagicMock(return_value=cursor),
        )
        workspace = SimpleNamespace(pk=7)
        companies = MagicMock()
        companies.exclude.return_value.get.return_value = workspace
        output = StringIO()
        command = Command()
        command.stdout = OutputWrapper(output)
        report = {"contract": "notify-v2-aggregate-inventory/1", "jobs": []}

        with (
            patch(
                "apps.tenant_apps.notify_v2.management.commands.check_notify_v2_inventory.connection",
                connection,
            ),
            patch(
                "apps.tenant_apps.notify_v2.management.commands.check_notify_v2_inventory.transaction.atomic",
                return_value=nullcontext(),
            ),
            patch(
                "apps.tenant_apps.notify_v2.management.commands.check_notify_v2_inventory.Company.all_objects",
                companies,
            ),
            patch(
                "apps.tenant_apps.notify_v2.management.commands.check_notify_v2_inventory.current_workspace_id",
                return_value=None,
            ),
            patch(
                "apps.tenant_apps.notify_v2.management.commands.check_notify_v2_inventory.workspace_context",
                return_value=nullcontext(),
            ) as scope,
            patch(
                "apps.tenant_apps.notify_v2.management.commands.check_notify_v2_inventory.notify_v2_inventory",
                return_value=report,
            ),
        ):
            command.handle(workspace_id=7)

        cursor.execute.assert_called_once_with(
            "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"
        )
        scope.assert_called_once_with(7)
        self.assertEqual(companies.exclude.call_args.kwargs, {"schema_name": "public"})
        self.assertEqual(companies.exclude.return_value.get.call_args.kwargs, {"pk": 7})
        self.assertIn('"contract": "notify-v2-aggregate-inventory/1"', output.getvalue())

    def test_operator_command_rejects_invalid_workspace_before_database_access(self):
        from apps.tenant_apps.notify_v2.management.commands.check_notify_v2_inventory import (
            Command,
        )

        with self.assertRaisesMessage(CommandError, "positive integer"):
            Command().handle(workspace_id=0)


def _all_keys(value):
    if isinstance(value, dict):
        for key, nested in value.items():
            yield str(key)
            yield from _all_keys(nested)
    elif isinstance(value, (list, tuple)):
        for nested in value:
            yield from _all_keys(nested)


class NotifyInventoryQueryTests(WorkspaceTestCase):
    @classmethod
    def get_test_schema_name(cls):
        return "notify-inventory"

    @classmethod
    def setup_tenant(cls, tenant):
        cls.owner = get_user_model().objects.create_user(username="notify-inventory-owner")
        tenant.owner = tenant.creator = cls.owner
        tenant.name = "Notify inventory"

    def test_groups_current_workspace_records_without_identity_or_content(self):
        event_type = NotificationEventType.objects.create(
            key="pawn.notice",
            name="Pawn notice",
            domain=NotificationEventType.Domain.LOAN,
        )
        recipient = NotificationRecipient.objects.create(
            name_snapshot="Private borrower",
            email="private@example.test",
            phone="+919999999999",
        )
        template = NotificationTemplate.objects.create(
            event_type=event_type,
            channel="EMAIL",
            renderer_type="DJANGO",
            name="Private template",
            subject_template="Private subject",
            body_template="Private message",
        )
        NotificationPolicy.objects.create(
            event_type=event_type,
            channel="EMAIL",
        )
        batch = NotificationBatch.objects.create(
            event_type=event_type,
            name="Private batch",
        )
        event = NotificationEvent.objects.create(
            event_type=event_type,
            recipient=recipient,
            batch=batch,
            payload={"private": "payload"},
            source_pk="private-source-id",
        )
        job = NotificationJob.objects.create(
            event=event,
            batch=batch,
            channel="EMAIL",
            template=template,
        )
        NotificationArtifact.objects.create(
            job=job,
            artifact_type="TEXT",
            rendered_text="Private rendered message",
        )
        NotificationAttemptLog.objects.create(
            job=job,
            status_after="FAILED",
            message="Private failure detail",
            provider_payload={"private": "provider evidence"},
        )

        report = notify_v2_inventory()

        self.assertEqual(report["event_types"][0]["domain"], "LOAN")
        self.assertEqual(report["events"][0]["count"], 1)
        self.assertEqual(report["policies"][0]["channel"], "EMAIL")
        self.assertEqual(report["templates"][0]["renderer_type"], "DJANGO")
        self.assertEqual(report["batches"][0]["status"], "DRAFT")
        self.assertEqual(report["jobs"][0]["status"], "QUEUED")
        self.assertEqual(report["attempts"][0]["status_after"], "FAILED")
        self.assertEqual(report["artifacts"][0]["artifact_type"], "TEXT")
        self.assertEqual(report["recipients"]["count"], 1)
        output = repr(report)
        for private_value in (
            "Private borrower",
            "private@example.test",
            "+919999999999",
            "Private template",
            "Private subject",
            "Private message",
            "Private batch",
            "private-source-id",
            "Private rendered message",
            "Private failure detail",
            "provider evidence",
        ):
            self.assertNotIn(private_value, output)
