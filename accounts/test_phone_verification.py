from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import DatabaseError, transaction
from django.test import RequestFactory, TestCase, override_settings
from django.utils import timezone

from accounts.models import AccountPhoneChallenge, UserProfile
from accounts.phone_verification import (
    account_phone_state,
    confirm_account_sms,
    request_account_sms,
)
from accounts.phone_views import personal_phone
from helpers.phone_verification import challenge_code


@override_settings(
    PHONE_SMS_ENABLED=True,
    PHONE_SMS_MSG91_AUTH_KEY="fictional-key",
    PHONE_SMS_MSG91_TEMPLATE_ID="fictional-template",
    PHONE_SMS_REGISTRATION_REFERENCE="fictional-approved",
    PHONE_SMS_WORKER_DAILY_LIMIT=4,
)
class AccountPhoneVerificationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="phone-user")
        self.other = get_user_model().objects.create_user(username="phone-other")

    def issue(self):
        return request_account_sms(
            actor=self.user, phone="9876543210", acknowledged=True
        )

    def confirm(self, challenge, **changes):
        args = {
            "actor": self.user,
            "challenge_id": challenge.pk,
            "code": challenge_code(challenge, purpose="account-phone"),
        }
        args.update(changes)
        return confirm_account_sms(**args)

    def claimed(self, challenge):
        challenge.claimed_at = timezone.now()
        challenge.delivery_state = "claimed"
        challenge.save(update_fields=["delivery_state", "claimed_at"])

    def test_personal_proof_changes_no_access_and_is_self_only(self):
        challenge = self.issue()
        self.claimed(challenge)
        with self.assertRaises(AccountPhoneChallenge.DoesNotExist):
            self.confirm(challenge, actor=self.other)
        self.confirm(challenge)
        self.assertIsNotNone(account_phone_state(self.user)["sms_verified_at"])
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_staff)
        self.assertEqual(self.user.memberships.count(), 0)
        with self.assertRaises(ValidationError):
            self.confirm(challenge)

    def test_number_change_and_return_invalidates_old_proof(self):
        challenge = self.issue()
        self.claimed(challenge)
        self.confirm(challenge)
        UserProfile.objects.filter(user=self.user).update(phone_number="+919876543211")
        UserProfile.objects.filter(user=self.user).update(phone_number="+919876543210")
        self.assertIsNone(account_phone_state(self.user)["sms_verified_at"])

    def test_guesses_expiry_cooldown_and_disabled_provider(self):
        challenge = self.issue()
        self.claimed(challenge)
        with self.assertRaises(ValidationError):
            self.issue()
        for _ in range(5):
            with self.assertRaises(ValidationError):
                self.confirm(challenge, code="not-a-code")
        challenge.refresh_from_db()
        self.assertEqual(challenge.guesses, 5)
        with self.assertRaises(ValidationError):
            self.confirm(challenge)
        with (
            override_settings(PHONE_SMS_ENABLED=False),
            self.assertRaises(ValidationError),
        ):
            request_account_sms(actor=self.other, phone="9876543211", acknowledged=True)

    def test_expired_code_is_not_proof(self):
        challenge = self.issue()
        self.claimed(challenge)
        with patch(
            "accounts.phone_verification.timezone.now",
            return_value=challenge.expires_at + timedelta(seconds=1),
        ):
            with self.assertRaises(ValidationError):
                self.confirm(challenge)

    def test_source_digest_and_claim_cannot_be_reset(self):
        challenge = self.issue()
        self.claimed(challenge)
        for changes in (
            {"phone": "+919876543219"},
            {"delivery_state": "queued"},
            {"code_digest": "bad"},
        ):
            with self.assertRaises(DatabaseError), transaction.atomic():
                AccountPhoneChallenge.objects.filter(pk=challenge.pk).update(**changes)

    def test_get_is_read_only(self):
        request = RequestFactory().get("/profile/phone/")
        request.user = self.user
        response = personal_phone(request)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(AccountPhoneChallenge.objects.count(), 0)
