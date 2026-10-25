import io
import json
from unittest.mock import MagicMock, patch

import requests
from django.core.management import call_command
from django.test import SimpleTestCase

from apps.tenant_apps.party.services.surepass_sandbox import (
    SurepassSandboxClient,
    SurepassSandboxError,
)


class SurepassSandboxTests(SimpleTestCase):
    def setUp(self):
        self.client = SurepassSandboxClient("fictional-bearer")
        self.data = {
            "client_id": "digilocker_Fictional123",
            "expiry_seconds": 600.0,
            "url": "https://digilocker-sdk.notbot.in/?gateway=sandbox&type=digilocker&token=fictional",
        }

    def response(self, data=None, *, status=200, raw=None):
        transport = MagicMock()
        response = (
            transport.__enter__.return_value.request.return_value.__enter__.return_value
        )
        response.status_code = status
        response.iter_content.return_value = [
            (
                raw
                if raw is not None
                else json.dumps(
                    {"success": True, "status_code": 200, "data": data or self.data}
                ).encode()
            )
        ]
        return transport

    def test_initialization_is_sandbox_only_and_sends_no_customer_fields(self):
        transport = self.response()
        with patch("requests.Session", return_value=transport):
            session = self.client.initialize()
        call = transport.__enter__.return_value.request.call_args
        self.assertEqual(
            call.args,
            ("POST", "https://sandbox.surepass.app/api/v1/digilocker/initialize"),
        )
        self.assertFalse(call.kwargs["allow_redirects"])
        self.assertEqual(call.kwargs["timeout"], (5, 20))
        self.assertFalse(transport.__enter__.return_value.trust_env)
        payload = call.kwargs["json"]["data"]
        self.assertEqual(
            set(payload),
            {
                "expiry_minutes",
                "send_sms",
                "send_email",
                "verify_phone",
                "verify_email",
                "redirect_url",
                "skip_main_screen",
                "signup_flow",
            },
        )
        self.assertFalse(payload["send_sms"])
        self.assertFalse(payload["send_email"])
        self.assertNotIn("token=", repr(session))
        self.assertEqual(session.expires_in, 600)

    def test_rejects_redirects_and_http_errors_without_leaking_body(self):
        for status in (301, 302, 401, 403, 429, 500):
            with (
                self.subTest(status=status),
                patch("requests.Session", return_value=self.response(status=status)),
            ):
                with self.assertRaisesRegex(SurepassSandboxError, "not successful"):
                    self.client.initialize()

    def test_rejects_bad_envelopes_and_oversized_responses(self):
        for raw in (
            b"[]",
            b"not json",
            b'{"success": "true", "status_code": 200, "data": {}}',
            b"x" * (self.client.MAX_RESPONSE_BYTES + 1),
        ):
            with (
                self.subTest(raw_length=len(raw)),
                patch("requests.Session", return_value=self.response(raw=raw)),
            ):
                with self.assertRaises(SurepassSandboxError):
                    self.client.initialize()

    def test_timeout_is_safe_and_not_retried(self):
        transport = self.response()
        request = transport.__enter__.return_value.request
        request.side_effect = requests.Timeout("fictional-bearer secret response")
        with patch("requests.Session", return_value=transport):
            with self.assertRaises(SurepassSandboxError) as raised:
                self.client.initialize()
        self.assertNotIn("fictional-bearer", str(raised.exception))
        self.assertEqual(request.call_count, 1)

    def test_rejects_unsafe_links_expiry_and_client_references(self):
        variations = [
            ("client_id", "../../other"),
            ("expiry_seconds", True),
            ("expiry_seconds", 601),
            ("expiry_seconds", float("nan")),
            ("url", self.data["url"].replace("sandbox", "production")),
            ("url", self.data["url"].replace("notbot.in", "notbot.in.evil.invalid")),
            ("url", self.data["url"].replace("https", "http")),
            ("url", self.data["url"] + "&gateway=production"),
        ]
        for key, value in variations:
            with (
                self.subTest(key=key, value=value),
                patch(
                    "requests.Session",
                    return_value=self.response({**self.data, key: value}),
                ),
            ):
                with self.assertRaises(SurepassSandboxError):
                    self.client.initialize()

    def test_status_is_session_progress_not_identity_verification(self):
        for status, complete, failed, linked, expected in [
            ("pending", False, False, False, "pending"),
            ("failed", False, True, False, "failed"),
            ("completed", True, False, True, "completed_aadhaar_linked"),
            ("completed", True, False, False, "completed_without_aadhaar"),
        ]:
            data = dict(
                status=status, completed=complete, failed=failed, aadhaar_linked=linked
            )
            with (
                self.subTest(status=status, linked=linked),
                patch("requests.Session", return_value=self.response(data)),
            ):
                self.assertEqual(
                    self.client.status("digilocker_Fictional123"), expected
                )

    def test_unknown_or_contradictory_status_fails_closed(self):
        for data in [
            dict(status="completed", completed=True, failed=True, aadhaar_linked=True),
            dict(
                status="completed", completed="true", failed=False, aadhaar_linked=True
            ),
            dict(
                status="new_status", completed=False, failed=False, aadhaar_linked=False
            ),
        ]:
            with (
                self.subTest(data=data),
                patch("requests.Session", return_value=self.response(data)),
            ):
                with self.assertRaises(SurepassSandboxError):
                    self.client.status("digilocker_Fictional123")

    def test_invalid_client_id_does_not_make_request(self):
        with patch("requests.Session") as transport:
            with self.assertRaises(SurepassSandboxError):
                self.client.status("../different-request")
            transport.assert_not_called()

    def test_probe_never_prints_credentials_or_session_url(self):
        out = io.StringIO()
        with (
            patch("getpass.getpass", return_value="fictional-bearer"),
            patch.object(
                SurepassSandboxClient,
                "_request",
                side_effect=[
                    self.data,
                    dict(
                        status="pending",
                        completed=False,
                        failed=False,
                        aadhaar_linked=False,
                    ),
                ],
            ),
        ):
            call_command("probe_surepass_sandbox", stdout=out)
        self.assertIn("status: pending", out.getvalue())
        self.assertNotIn("fictional", out.getvalue().lower())
        self.assertNotIn("https://", out.getvalue())

    def test_address_download_allows_only_name_and_address(self):
        data = {
            "client_id": "digilocker_Fictional123",
            "aadhaar_xml_data": {
                "full_name": "Fictional Name",
                "full_address": "1 Fictional Street",
                "zip": "000000",
                "address": {"country": "India", "vtc": "Test Town"},
                "profile_image": "private-photo",
                "masked_aadhaar": "private-id",
                "dob": "private-dob",
            },
            "digilocker_metadata": {"mobile_number": "private-phone"},
            "xml_url": "https://untrusted.invalid/private-document",
        }
        transport = self.response(data)
        with patch("requests.Session", return_value=transport):
            preview = self.client.address_preview("digilocker_Fictional123")
        self.assertEqual(preview.full_name, "Fictional Name")
        self.assertEqual(preview.city, "Test Town")
        self.assertNotIn("private-", str(vars(preview)))
        self.assertNotIn("Fictional Name", repr(preview))
        transport.__enter__.return_value.request.assert_called_once()

    def test_address_download_rejects_mismatched_reference_and_malformed_fields(self):
        for data in (
            {"client_id": "digilocker_Other"},
            {"client_id": "digilocker_Fictional123", "aadhaar_xml_data": []},
            {
                "client_id": "digilocker_Fictional123",
                "aadhaar_xml_data": {
                    "full_name": [],
                    "full_address": "test",
                    "address": {},
                },
            },
        ):
            with (
                self.subTest(data=data),
                patch("requests.Session", return_value=self.response(data)),
            ):
                with self.assertRaises(SurepassSandboxError):
                    self.client.address_preview("digilocker_Fictional123")
