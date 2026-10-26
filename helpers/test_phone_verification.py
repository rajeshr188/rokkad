from unittest.mock import Mock, patch

import requests
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, override_settings

from helpers.phone_verification import normalize_phone, send_sms_code


@override_settings(
    PHONE_SMS_ENABLED=True,
    PHONE_SMS_MSG91_AUTH_KEY="fictional-key",
    PHONE_SMS_MSG91_TEMPLATE_ID="fictional-template",
    PHONE_SMS_REGISTRATION_REFERENCE="fictional-approved",
    PHONE_SMS_WORKER_DAILY_LIMIT=4,
)
class PhoneSMSAdapterTests(SimpleTestCase):
    def test_strict_normalization(self):
        self.assertEqual(normalize_phone("98765 43210"), "+919876543210")
        self.assertEqual(normalize_phone("0416 222 1234"), "+914162221234")
        for value in (
            "number 9876543210",
            "9876543210 / 9876543211",
            "123",
            "9876543210 ext 1",
        ):
            with self.assertRaises(ValidationError):
                normalize_phone(value)

    @patch("helpers.phone_verification.requests.post")
    def test_disabled_adapter_never_calls_provider(self, post):
        with override_settings(PHONE_SMS_ENABLED=False):
            self.assertEqual(send_sms_code("+919876543210", "123456"), ("failed", ""))
        post.assert_not_called()

    @patch("helpers.phone_verification.requests.post")
    def test_one_post_acceptance_is_not_phone_proof(self, post):
        post.return_value = Mock(status_code=200)
        post.return_value.json.return_value = {
            "type": "success",
            "message": "opaque-id",
        }
        self.assertEqual(
            send_sms_code("+919876543210", "123456"), ("accepted", "opaque-id")
        )
        post.assert_called_once()
        self.assertNotIn("123456", post.call_args.args[0])
        self.assertNotIn("fictional-key", post.call_args.args[0])
        self.assertEqual(
            post.call_args.kwargs["json"]["recipients"],
            [{"mobiles": "919876543210", "OTP": "123456"}],
        )
        self.assertFalse(post.call_args.kwargs["allow_redirects"])

    @patch("helpers.phone_verification.requests.post")
    def test_timeout_is_unknown_without_retry_or_exception_text(self, post):
        post.side_effect = requests.Timeout("potentially sensitive provider details")
        self.assertEqual(send_sms_code("+919876543210", "123456"), ("unknown", ""))
        post.assert_called_once()

    @patch("helpers.phone_verification.requests.post")
    def test_http_200_error_and_bad_body_are_not_success(self, post):
        post.return_value = Mock(status_code=200)
        post.return_value.json.return_value = {
            "type": "error",
            "message": "sensitive error body",
        }
        self.assertEqual(send_sms_code("+919876543210", "123456"), ("failed", ""))
        post.return_value.json.return_value = ["unexpected"]
        self.assertEqual(send_sms_code("+919876543210", "123456"), ("unknown", ""))
