"""Bounded Surepass development probe; never writes Party verification evidence.

Contract: Surepass console DigiLocker initialize/status docs, reviewed 2026-10-24.
Retrieval exposes only a transient name/address preview. No verification writes,
XML downloads, messaging or production host are supported.
"""

from dataclasses import dataclass, field
import math
import re
from urllib.parse import parse_qs, urlsplit

import requests
from django.views.decorators.debug import sensitive_variables


class SurepassSandboxError(Exception):
    """Safe fixed error text; never include responses, URLs or credentials."""


@dataclass(frozen=True)
class SandboxSession:
    client_id: str
    expires_in: int
    url: str = field(repr=False)


@dataclass(frozen=True, repr=False)
class SandboxAddressPreview:
    full_name: str
    full_address: str
    postal_code: str
    country: str
    state: str
    district: str
    city: str


class SurepassSandboxClient:
    """Explicit sandbox host, no production switch and no automatic retries."""

    BASE_URL = "https://sandbox.surepass.app"
    RETURN_URL = "https://console.surepass.app/product/console/api/digilocker"
    # The provider includes a base64 photograph even though we discard it.
    MAX_RESPONSE_BYTES = 2 * 1024 * 1024

    def __init__(self, token):
        if not isinstance(token, str) or not token or any(c.isspace() for c in token):
            raise SurepassSandboxError("A nonempty sandbox bearer token is required.")
        self._token = token

    @sensitive_variables()
    def _request(self, method, path, payload=None):
        try:
            # Disable environment proxies/netrc credential substitution; TLS remains
            # verified. A redirect must never forward the supplied bearer token.
            with requests.Session() as transport:
                transport.trust_env = False
                with transport.request(
                    method,
                    self.BASE_URL + path,
                    headers={
                        "Authorization": "Bearer " + self._token,
                        "Content-Type": "application/json",
                        "Accept": "application/json",
                    },
                    json=payload,
                    timeout=(5, 20),
                    allow_redirects=False,
                    stream=True,
                ) as response:
                    if response.status_code != 200:
                        raise SurepassSandboxError(
                            "Sandbox request was not successful."
                        )
                    body = bytearray()
                    for chunk in response.iter_content(chunk_size=8192):
                        body.extend(chunk)
                        if len(body) > self.MAX_RESPONSE_BYTES:
                            raise SurepassSandboxError(
                                "Sandbox response exceeded the limit."
                            )
                    import json

                    envelope = json.loads(body)
        except requests.RequestException, ValueError, UnicodeError:
            raise SurepassSandboxError(
                "Sandbox response unavailable or invalid; do not automatically retry initialization."
            ) from None
        if (
            not isinstance(envelope, dict)
            or envelope.get("success") is not True
            or type(envelope.get("status_code")) is not int
            or envelope["status_code"] != 200
            or not isinstance(envelope.get("data"), dict)
        ):
            raise SurepassSandboxError("Sandbox response did not confirm success.")
        return envelope["data"]

    @staticmethod
    def _client_id(value):
        if not isinstance(value, str) or not re.fullmatch(
            r"digilocker_[A-Za-z0-9]{1,100}", value
        ):
            raise SurepassSandboxError("Invalid sandbox request reference.")
        return value

    def initialize(self):
        data = self._request(
            "POST",
            "/api/v1/digilocker/initialize",
            {
                "data": {
                    "expiry_minutes": 10,
                    "send_sms": False,
                    "send_email": False,
                    "verify_phone": False,
                    "verify_email": False,
                    "redirect_url": self.RETURN_URL,
                    "skip_main_screen": False,
                    "signup_flow": False,
                }
            },
        )
        client_id = self._client_id(data.get("client_id"))
        expiry = data.get("expiry_seconds")
        if (
            type(expiry) not in (int, float)
            or not math.isfinite(expiry)
            or not 0 < expiry <= 600
            or int(expiry) != expiry
        ):
            raise SurepassSandboxError("Invalid sandbox session expiry.")
        url = data.get("url")
        if not isinstance(url, str) or len(url) > 8192 or any(c.isspace() for c in url):
            raise SurepassSandboxError("Invalid sandbox session URL.")
        try:
            parsed = urlsplit(url)
            query = parse_qs(parsed.query, keep_blank_values=True)
            valid = (
                parsed.scheme == "https"
                and parsed.netloc == "digilocker-sdk.notbot.in"
                and parsed.path in ("", "/")
                and not parsed.fragment
                and query.get("gateway") == ["sandbox"]
                and query.get("type") == ["digilocker"]
                and len(query.get("token", [])) == 1
                and bool(query["token"][0])
            )
        except ValueError:
            valid = False
        if not valid:
            raise SurepassSandboxError("Unexpected sandbox session destination.")
        return SandboxSession(client_id=client_id, expires_in=int(expiry), url=url)

    def status(self, client_id):
        data = self._request(
            "GET", "/api/v1/digilocker/status/" + self._client_id(client_id)
        )
        flags = [data.get(key) for key in ("completed", "failed", "aadhaar_linked")]
        if any(type(flag) is not bool for flag in flags):
            raise SurepassSandboxError("Invalid sandbox status flags.")
        completed, failed, linked = flags
        status = data.get("status")
        if status == "completed" and completed and not failed:
            return "completed_aadhaar_linked" if linked else "completed_without_aadhaar"
        if status == "failed" and failed and not completed:
            return "failed"
        if status == "pending" and not completed and not failed:
            return "pending"
        raise SurepassSandboxError("Unknown or contradictory sandbox status.")

    @sensitive_variables()
    def address_preview(self, client_id):
        """Caller must first confirm completed_aadhaar_linked for this reference."""
        client_id = self._client_id(client_id)
        data = self._request("GET", "/api/v1/digilocker/download-aadhaar/" + client_id)
        if data.get("client_id") != client_id:
            raise SurepassSandboxError("Sandbox document reference did not match.")
        source = data.get("aadhaar_xml_data")
        if not isinstance(source, dict) or not isinstance(source.get("address"), dict):
            raise SurepassSandboxError("Sandbox address data is unavailable.")

        @sensitive_variables()
        def text(mapping, key, limit, required=False):
            value = mapping.get(key)
            if value is None and not required:
                return ""
            if (
                not isinstance(value, str)
                or len(value) > limit
                or any(ord(c) < 32 and c not in "\n\r\t" for c in value)
                or (required and not value.strip())
            ):
                raise SurepassSandboxError("Sandbox address fields are invalid.")
            return value.strip()

        address = source["address"]
        # No raw response, photo, birth date, phone, Aadhaar identifier or XML URL
        # crosses this boundary. Do not infer a PartyAddress mapping/default here.
        return SandboxAddressPreview(
            full_name=text(source, "full_name", 250, required=True),
            full_address=text(source, "full_address", 2000, required=True),
            postal_code=text(source, "zip", 24),
            country=text(address, "country", 128),
            state=text(address, "state", 128),
            district=text(address, "dist", 128),
            city=text(address, "vtc", 128),
        )
