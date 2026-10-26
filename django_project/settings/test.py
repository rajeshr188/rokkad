"""Owner-backed test database setup; RLS tests assume restricted roles explicitly."""

from .migration import *  # noqa: F403

SUREPASS_SANDBOX_ENABLED = False
SUREPASS_SANDBOX_SELF_TEST_ENABLED = False
SUREPASS_SANDBOX_WORKSPACE_IDS = []
SUREPASS_SANDBOX_TESTER_IDS = []
SUREPASS_SANDBOX_TOKEN = ""
PHONE_SMS_ENABLED = False
PHONE_SMS_MSG91_AUTH_KEY = ""
PHONE_SMS_MSG91_TEMPLATE_ID = ""
PHONE_SMS_REGISTRATION_REFERENCE = ""
PHONE_SMS_WORKER_DAILY_LIMIT = 0
WORKSPACE_WHATSAPP_PHONE_CHALLENGES_ENABLED = False
WORKSPACE_WHATSAPP_CUSTOMER_MESSAGING_ENABLED = False

# Tests must never inherit payment credentials/mode from a developer's .env.
BILLING_PROVIDER_MODE = "test"
BILLING_TAX_RATE = "18"  # Fictional arithmetic fixture, never production policy.
BILLING_SELLER_NAME = ""
BILLING_SELLER_ADDRESS = ""
BILLING_SELLER_TAX_STATUS = ""
RAZORPAY_KEY_ID = "rzp_test_fixture"
RAZORPAY_KEY_SECRET = "fixture-secret"
RAZORPAY_WEBHOOK_SECRET = "fixture-webhook-secret"


CACHES = {
    **CACHES,  # noqa: F405
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "rokkad-tests",
    },
}

# Unit and HTTP tests use local media and unhashed assets. Production manifest
# collection is verified separately in the application-image release checks.
# A developer's .env must not turn ordinary test uploads into real R2 writes.
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}

# Do not inherit platform WhatsApp reception or credentials from a local .env.
PLATFORM_WHATSAPP_INBOUND_ENABLED = False
PLATFORM_WHATSAPP_PHONE_ID = ""
PLATFORM_WHATSAPP_WABA_ID = ""
PLATFORM_WHATSAPP_APP_SECRET = ""
PLATFORM_WHATSAPP_VERIFY_TOKEN = ""
PLATFORM_WHATSAPP_SENDER_NUMBER = ""
PLATFORM_WHATSAPP_BASE_URL = ""

# PW-03 tests never inherit a chargeable platform sender.
PLATFORM_WHATSAPP_DISPATCH_ENABLED = False
PLATFORM_WHATSAPP_ACCESS_TOKEN = ""
PLATFORM_WHATSAPP_API_VERSION = ""
PLATFORM_WHATSAPP_TEMPLATES = {}

PLATFORM_WHATSAPP_INTENTS_ENABLED = False
PLATFORM_WHATSAPP_PILOT = {}

PLATFORM_WHATSAPP_RETENTION_REFERENCE = ""
PLATFORM_WHATSAPP_SUPPORT_MONITOR = ""
