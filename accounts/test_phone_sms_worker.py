import uuid
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TransactionTestCase, override_settings

from accounts.models import AccountPhoneChallenge
from accounts.phone_verification import request_account_sms
from apps.orgs.models import Company, Membership, Role
from apps.tenancy.context import workspace_context
from apps.tenancy.testing import start_workspace_trial
from apps.tenant_apps.party.models import Party, PartyContactMethod, PartyPhoneChallenge
from apps.tenant_apps.party.services.phone_verification import request_phone_check
from helpers.phone_sms_worker import run_phone_sms


@override_settings(
    PHONE_SMS_ENABLED=True,
    PHONE_SMS_MSG91_AUTH_KEY="fictional-key",
    PHONE_SMS_MSG91_TEMPLATE_ID="fictional-template",
    PHONE_SMS_REGISTRATION_REFERENCE="fictional-approved",
    PHONE_SMS_WORKER_DAILY_LIMIT=1,
)
class PhoneSMSWorkerTests(TransactionTestCase):
    def setUp(self):
        suffix = uuid.uuid4().hex
        self.operator = get_user_model().objects.create_superuser(
            username="phone-op-" + suffix,
            email="phone-op@example.invalid",
            password="fictional",
        )
        self.user = get_user_model().objects.create_user(
            username="phone-owner-" + suffix
        )
        self.role_sql = connection.ops.quote_name("phone_runtime_" + suffix)
        with connection.cursor() as cursor:
            cursor.execute(
                f"CREATE ROLE {self.role_sql} NOLOGIN NOSUPERUSER NOBYPASSRLS"
            )
            cursor.execute(f"GRANT USAGE ON SCHEMA public TO {self.role_sql}")
            cursor.execute(
                f"GRANT SELECT,INSERT,UPDATE,DELETE ON ALL TABLES IN SCHEMA public TO {self.role_sql}"
            )
            cursor.execute(
                f"GRANT USAGE,SELECT ON ALL SEQUENCES IN SCHEMA public TO {self.role_sql}"
            )
        self.addCleanup(self.drop_role)

    def drop_role(self):
        with connection.cursor() as cursor:
            cursor.execute("RESET ROLE")
            cursor.execute(f"DROP OWNED BY {self.role_sql}")
            cursor.execute(f"DROP ROLE {self.role_sql}")

    def assume_role(self):
        with connection.cursor() as cursor:
            cursor.execute(f"SET ROLE {self.role_sql}")

    @patch("helpers.phone_sms_worker.send_sms_code")
    def test_account_claim_is_committed_before_io_and_never_retried(self, send):
        challenge = request_account_sms(
            actor=self.user, phone="9876543210", acknowledged=True
        )

        def provider(phone, code):
            self.assertFalse(connection.in_atomic_block)
            challenge.refresh_from_db()
            self.assertEqual(challenge.delivery_state, "claimed")
            self.assertIsNotNone(challenge.claimed_at)
            return "unknown", ""

        send.side_effect = provider
        self.assume_role()
        result = run_phone_sms(operator_id=self.operator.pk, account_id=self.user.pk)
        self.assertEqual(result["unknown"], 1)
        self.assertEqual(
            run_phone_sms(operator_id=self.operator.pk, account_id=self.user.pk)[
                "claimed"
            ],
            0,
        )
        send.assert_called_once()

    @patch(
        "helpers.phone_sms_worker.send_sms_code",
        return_value=("accepted", "fictional-id"),
    )
    def test_global_account_daily_cap_includes_other_accounts(self, send):
        request_account_sms(actor=self.user, phone="9876543210", acknowledged=True)
        other = get_user_model().objects.create_user(username="other-phone-user")
        request_account_sms(actor=other, phone="9876543211", acknowledged=True)
        self.assume_role()
        self.assertEqual(
            run_phone_sms(operator_id=self.operator.pk, account_id=self.user.pk)[
                "accepted"
            ],
            1,
        )
        self.assertEqual(
            run_phone_sms(operator_id=self.operator.pk, account_id=other.pk)["claimed"],
            0,
        )
        self.assertEqual(
            AccountPhoneChallenge.objects.filter(delivery_state="queued").count(), 1
        )
        send.assert_called_once()

    @patch(
        "helpers.phone_sms_worker.send_sms_code",
        return_value=("accepted", "fictional-id"),
    )
    def test_customer_worker_uses_explicit_workspace_and_restricted_role(self, send):
        workspace = Company.objects.create(
            name="Fictional phone shop",
            schema_name="fictional-phone-shop",
            owner=self.user,
            creator=self.user,
        )
        Membership.objects.create(
            company=workspace,
            user=self.user,
            role=Role.objects.get_or_create(name="Owner")[0],
        )
        start_workspace_trial(workspace)
        with workspace_context(workspace.pk):
            party = Party.objects.create(display_name="Fictional SMS customer")
            contact = PartyContactMethod.objects.create(
                party=party, contact_type="MOBILE", value="+919876543210"
            )
            request_phone_check(
                workspace_id=workspace.pk,
                party_id=party.pk,
                contact_id=contact.pk,
                actor=self.user,
                channel="SMS",
                relationship="self",
                acknowledged=True,
                expected_revision=1,
            )
        self.assume_role()
        self.assertEqual(
            run_phone_sms(operator_id=self.operator.pk, workspace_id=workspace.pk)[
                "accepted"
            ],
            1,
        )
        with workspace_context(workspace.pk):
            self.assertEqual(
                PartyPhoneChallenge.objects.get().delivery_state, "accepted"
            )
            self.assertIsNone(PartyPhoneChallenge.objects.get().verified_at)
        self.assertEqual(
            run_phone_sms(operator_id=self.operator.pk, workspace_id=workspace.pk)[
                "claimed"
            ],
            0,
        )
        send.assert_called_once()

    @patch("helpers.phone_sms_worker.send_sms_code")
    def test_disabled_worker_and_invalid_scope_never_send(self, send):
        with override_settings(PHONE_SMS_ENABLED=False):
            self.assertTrue(
                run_phone_sms(operator_id=self.operator.pk, account_id=self.user.pk)[
                    "disabled"
                ]
            )
        with self.assertRaises(ValueError):
            run_phone_sms(
                operator_id=self.operator.pk, account_id=self.user.pk, workspace_id=123
            )
        send.assert_not_called()
