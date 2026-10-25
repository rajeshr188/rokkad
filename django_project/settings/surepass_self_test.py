"""Loopback-only attended self-test, on a dedicated empty rehearsal database."""

from .baseline_rehearsal_web import *  # noqa: F403

if not REHEARSAL_DATABASE_NAME.startswith(
    "rokkad_baseline_rehearsal_surepass_"
):  # noqa: F405
    raise RuntimeError("Select a dedicated Surepass self-test database.")
if DATABASES["default"]["HOST"] not in {"localhost", "127.0.0.1", "::1"}:  # noqa: F405
    raise RuntimeError("Surepass self-test requires loopback PostgreSQL.")

DEBUG = False
SILENCED_SYSTEM_CHECKS = ["debug_toolbar.W001"]
SESSION_COOKIE_NAME = "rokkad_surepass_self_test"
CSRF_COOKIE_NAME = "rokkad_surepass_self_test_csrf"
SUREPASS_SANDBOX_ENABLED = True
SUREPASS_SANDBOX_SELF_TEST_ENABLED = True
# Workspace IDs, tester IDs and bearer are supplied by the attended launcher.
# Do not save a bearer or returned personal data in this settings module.
BILLING_PROVIDER_MODE = "disabled"
RAZORPAY_KEY_ID = ""
RAZORPAY_KEY_SECRET = ""
RAZORPAY_WEBHOOK_SECRET = ""
PLATFORM_WHATSAPP_INBOUND_ENABLED = False
PLATFORM_WHATSAPP_DISPATCH_ENABLED = False
PLATFORM_WHATSAPP_INTENTS_ENABLED = False
PLATFORM_WHATSAPP_ACCESS_TOKEN = ""
