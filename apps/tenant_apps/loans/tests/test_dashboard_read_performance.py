"""Imported/corrected dashboard evidence must remain batched and canonical."""

from copy import deepcopy
from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.test import SimpleTestCase
from django.utils import timezone

from apps.tenant_apps.loans import models as m
from apps.tenant_apps.loans.selectors.business_overview import get_business_overview
from apps.tenant_apps.loans.services.opening_validation import Review
from .test_opening_import import OpeningImportFixture


class OpeningDashboardReadTests(OpeningImportFixture):
    def overview(self):
        return get_business_overview(workspace=self.a)

    def test_imported_balance_queries_grow_by_batch_not_by_loan(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        with self.scoped():
            for count in range(1, 4):
                self.review["source"].update(
                    loan_id=f"dashboard-import:{count}", number=f"H-{count:05}"
                )
                self.write()
                # Measure the live historical reader as well as the isolated
                # batch budget for balances. Neither may silently disappear.
                with CaptureQueriesContext(connection) as queries:
                    result = self.overview()
                self.assertEqual(result["health"]["active_records"], count)
                self.assertLessEqual(len(queries), 11 + 34 * count)
                with (
                    patch(
                        "apps.tenant_apps.loans.selectors.business_overview.get_dashboard_health_summary",
                        return_value=result["health"],
                    ),
                    self.assertNumQueries(6),
                ):
                    self.assertEqual(self.overview(), result)
                self.assertEqual(result["active_loans"], count)
                self.assertEqual(
                    result["principal_outstanding"],
                    Decimal(self.review["balances"]["principal"]) * count,
                )
            with (
                patch(
                    "apps.tenant_apps.loans.selectors.business_overview.BALANCE_BATCH_SIZE",
                    1,
                ),
                patch(
                    "apps.tenant_apps.loans.selectors.business_overview.get_dashboard_health_summary",
                    return_value=result["health"],
                ),
                self.assertNumQueries(8),
            ):
                self.assertEqual(self.overview(), result)

    def test_full_relation_cache_does_not_fold_or_validate_future_financial_rows(self):
        with self.scoped():
            loan = self.write().loan
            expected = self.overview()
            m.PawnLoanEvent.objects.create(
                workspace=self.a,
                loan=loan,
                event_kind="REPAYMENT",
                effective_date=timezone.localdate() + timedelta(days=1),
                payload={"values": "malformed future row"},
                payload_fingerprint="future-dashboard-source",
                idempotency_key="future-dashboard-source",
            )
            self.assertEqual(self.overview(), expected)

    def test_broken_opening_is_still_unavailable(self):
        with self.scoped():
            loan = self.write().loan
            original = m.PawnLoanEvent.objects.get(loan=loan)
            payload = deepcopy(original.payload)
            payload["opening"]["review"]["balances"]["principal"] = "999999"
            from apps.tenant_apps.loans.selectors import business_overview

            calculate = business_overview.calculate_pawn_loan_balance

            def corrupt(loan, *, events, **kwargs):
                events[0].payload = payload
                return calculate(loan, events=events, **kwargs)

            with patch.object(
                business_overview, "calculate_pawn_loan_balance", side_effect=corrupt
            ):
                result = self.overview()
            self.assertEqual(result["unavailable_balance_count"], 1)
            self.assertIsNone(result["principal_outstanding"])


class OpeningTextValidationTests(SimpleTestCase):
    def test_controls_are_rejected_and_supported_unicode_is_preserved(self):
        for code in (*range(32), 127):
            with self.subTest(control=code):
                review = Review()
                self.assertIsNone(review.text("reference" + chr(code), "reference"))
                self.assertEqual(review.issues[0]["code"], "REQUIRED_TEXT")
        for text in ("தமிழ் பதிவு", "₹ 1,000", "reference\u0085", "reference\u2028"):
            review = Review()
            self.assertEqual(review.text(text, "reference"), text)
            self.assertFalse(review.issues)
        for text in (None, 12, "", "   ", "x" * 256):
            review = Review()
            self.assertIsNone(review.text(text, "reference"))
