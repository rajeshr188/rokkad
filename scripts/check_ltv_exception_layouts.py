"""Fictional exception editor/review and staff boundaries; offline browser only."""

from decimal import Decimal
from base64 import b64decode
from pathlib import Path
from unittest.mock import patch

from django.http import QueryDict
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.tenant_apps.loans.tests.test_ltv_exceptions import LoanLtvExceptionTests
from scripts import check_counter_workflow_layouts as layouts


class LtvExceptionLayouts(LoanLtvExceptionTests):
    @classmethod
    def get_test_schema_name(cls):
        return "ltv-exception-layout"

    def test_browser(self):
        self.enterContext(
            patch.object(layouts, "OUT", Path("outputs/ltv-exception-20261019"))
        )
        layouts.OUT.mkdir(parents=True, exist_ok=True)
        photograph = b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a3ioAAAAASUVORK5CYII="
        )
        loan, path, _, review = self.exceptional(
            **{
                "collateral-0-photograph": SimpleUploadedFile(
                    "fictional-collateral.png", photograph, content_type="image/png"
                )
            }
        )
        pages = {"ltv-review": review.content.decode()}
        records = {"ltv-review": {"url": path}}
        edit = reverse("loans:pawn_loan_update", args=[loan.pk])
        layouts.read(self, self.client, edit, "ltv-edit", pages, records)
        api = reverse("workspace_loans:pawn_draft_amounts", args=[self.tenant.slug])
        responses, quotes = {}, {}
        item = loan.collateral_items.get()
        photo = item.photos.get()
        photo_url = reverse(
            "workspace_loans:pawn_collateral_photo_document",
            args=[self.tenant.slug, loan.pk, item.pk, photo.pk],
        )
        responses[photo_url] = {"body": photograph, "content_type": "image/png"}
        for ratio in (".9", ".95", ".85"):
            data = self._payload(self.license, self.series)
            data.pop("collateral-0-photograph")
            data.update(
                request_key="1",
                draft=str(loan.pk),
                ltv_override_ratio=ratio,
                ltv_override_reason=loan.ltv_override_reason,
                **{
                    "collateral-0-collateral_item_id": str(
                        loan.collateral_items.get().pk
                    ),
                    "collateral-0-allocated_principal": "9000",
                    "collateral-0-latest_appraised_value": "10000",
                },
            )
            response = self.client.post(api, data)
            self.assertEqual(response.status_code, 200)
            quotes[Decimal(ratio)] = response.content.decode()

        def quote(body):
            values = QueryDict(body)
            key = values["request_key"]
            assert key.isdecimal()
            return quotes[Decimal(values["ltv_override_ratio"])].replace(
                'data-request-key="1"', f'data-request-key="{key}"'
            )

        responses[api] = quote
        ready_url = reverse(
            "workspace_loans:pawn_valuation_readiness", args=[self.tenant.slug]
        )
        ready = self.client.get(
            ready_url,
            dict(
                series=self.series.pk,
                as_of=loan.loan_date,
                metals="GOLD",
                request_key="1",
            ),
        ).content.decode()

        def readiness(query):
            key = QueryDict(query)["request_key"]
            assert key.isdecimal()
            return ready.replace('data-request-key="1"', f'data-request-key="{key}"')

        responses[ready_url] = readiness
        borrower = reverse(
            "workspace_loans:borrower_outstanding", args=[self.tenant.slug]
        )
        responses[borrower] = self.client.get(
            borrower, dict(borrower=self.party.pk)
        ).content.decode()
        self.client.force_login(self.admin())
        layouts.read(self, self.client, edit, "ltv-staff-edit", pages, records)
        layouts.browser(
            pages, records, "ltv", responses=responses, after_capture=self.exercise
        )

    def exercise(self, page, width, label, record):
        if label == "ltv-review":
            self.assertIn(
                "90%", page.locator("[data-review-ltv-exception]").inner_text()
            )
            self.assertIn(
                "80", page.locator("[data-review-ltv-exception]").inner_text()
            )
            return
        page.wait_for_selector('[data-amounts-result][data-state="calculated"]')
        self.assertIn("90%", page.locator("[data-amounts-content]").inner_text())
        ratio = page.locator('[name="ltv_override_ratio"]')
        reason = page.locator('[name="ltv_override_reason"]')
        if label == "ltv-staff-edit":
            self.assertTrue(ratio.is_disabled())
            self.assertTrue(reason.is_disabled())
            record["unauthorized_inputs_disabled"] = True
            return
        self.assertFalse(ratio.is_disabled())
        ratio.fill(".85")
        page.wait_for_selector('[data-amounts-result][data-state="attention"]')
        self.assertNotIn(
            "Estimated net payout", page.locator("[data-amounts-content]").inner_text()
        )
        ratio.fill(".95")
        page.wait_for_selector('[data-amounts-result][data-state="calculated"]')
        self.assertIn("95%", page.locator("[data-amounts-content]").inner_text())
        self.assertEqual(
            reason.input_value(), "Owner accepts the documented extra exposure"
        )
        self.assertFalse(page.locator("[data-rate-readiness-panel]").is_visible())
        self.assertEqual(
            page.locator("[data-recalculate]").get_attribute("type"), "button"
        )
        page.screenshot(
            path=str(layouts.OUT / f"ltv-amounts-{width}.png"), full_page=True
        )
        record["exception_calculation_and_attention_exercised"] = True
