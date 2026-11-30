"""Fictional routine editor checks, using the existing offline browser harness."""

from pathlib import Path
from base64 import b64decode
from unittest.mock import patch

from django.urls import reverse
from django.http import QueryDict
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.tenant_apps.loans.tests.test_origination_ux import RoutineEditorTests
from scripts import check_counter_workflow_layouts as layouts


class RoutineOriginationLayouts(RoutineEditorTests):
    @classmethod
    def get_test_schema_name(cls):
        return "origination-ux-layouts"

    def test_browser(self):
        self.enterContext(
            patch.object(layouts, "OUT", Path("outputs/application-density-20261023"))
        )
        layouts.OUT.mkdir(parents=True, exist_ok=True)
        pages, records = {}, {}
        create = reverse("loans:pawn_loan_create")
        layouts.read(
            self, self.client, create + "?entry=direct", "direct-entry", pages, records
        )
        photograph = b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a3ioAAAAASUVORK5CYII="
        )
        loan, path, _, page = self.start_review(
            **{
                "collateral-0-photograph": SimpleUploadedFile(
                    "fictional-chain.png", photograph, content_type="image/png"
                ),
            }
        )
        pages["agreement-review"] = page.content.decode()
        records["agreement-review"] = {"url": path}
        edit = reverse("loans:pawn_loan_update", args=[loan.pk])
        layouts.read(self, self.client, edit, "draft-edit", pages, records)
        data = self._payload(self.license, self.series)
        data.pop("collateral-0-photograph")
        data.update(
            action="preview",
            **{
                "collateral-0-collateral_item_id": str(loan.collateral_items.get().pk),
                "collateral-0-net_weight": "",
                "collateral-0-interest_rate_override": "3",
            },
        )
        invalid = self.client.post(edit, data)
        self.assertTrue(invalid.context["formset"].total_error_count())
        pages["draft-errors"] = invalid.content.decode()
        records["draft-errors"] = {"url": edit}
        setup = reverse("loans:pawn_economics_setup")
        layouts.read(self, self.client, setup, "lending-terms", pages, records)
        responses = {}
        for name in (
            "pawn_valuation_readiness",
            "borrower_outstanding",
            "collateral_appraisal_suggestion",
        ):
            url = reverse("workspace_loans:" + name, args=[self.tenant.slug])
            # Capture actual server reads before Playwright starts its event loop.
            # Offline interaction only echoes request identity, never calculates debt.
            snapshots = {}
            for day in ("2026-07-18", "2026-07-17"):
                response = self.client.get(
                    url,
                    dict(
                        borrower=self.party.pk,
                        series=self.series.pk,
                        as_of=day,
                        metals="GOLD",
                        metal="GOLD",
                        gross_weight="10",
                        net_weight="9",
                        purity="91.6",
                        appraisal="50000",
                        principal="10000",
                        request_key="1",
                    ),
                )
                self.assertEqual(response.status_code, 200)
                snapshots[day] = response.content.decode()

            def replay(query, snapshots=snapshots):
                values = QueryDict(query)
                key = values.get("request_key", "1")
                assert key.isdecimal()
                return snapshots[values.get("as_of", "2026-07-18")].replace(
                    'data-request-key="1"', f'data-request-key="{key}"'
                )

            responses[url] = replay
        amounts_url = reverse(
            "workspace_loans:pawn_draft_amounts", args=[self.tenant.slug]
        )
        quotes = {}
        for day in ("2026-07-17", "2026-07-18"):
            for principal in ("10000.00", "11500"):
                response = self.amounts(
                    loan_date=day, **{"collateral-0-allocated_principal": principal}
                )
                self.assertEqual(response.context["amounts_state"], "calculated")
                quotes[(day, principal)] = response.content.decode()

        def replay_amounts(body):
            values = QueryDict(body)
            assert not any(
                "photograph" in key or key in {"borrower", "submission_token"}
                for key in values
            )
            key = values["request_key"]
            assert key.isdecimal()
            return quotes[
                (values["loan_date"], values["collateral-0-allocated_principal"])
            ].replace('data-request-key="17"', f'data-request-key="{key}"')

        responses[amounts_url] = replay_amounts
        item = loan.collateral_items.get()
        photo = item.photos.get()
        photo_url = reverse(
            "workspace_loans:pawn_collateral_photo_document",
            args=[self.tenant.slug, loan.pk, item.pk, photo.pk],
        )
        responses[photo_url] = {"body": photograph, "content_type": "image/png"}
        layouts.browser(
            pages, records, "routine", responses=responses, after_capture=self.exercise
        )

    def exercise(self, page, width, label, record):
        self.assertEqual(page.locator("[data-density-control]").count(), 0)
        self.assertIsNone(page.locator("html").get_attribute("data-ui-density"))
        if label == "agreement-review":
            agreement = page.locator("[data-origination-agreement]")
            self.assertIn("Gold chain", agreement.inner_text())
            self.assertTrue(
                page.get_by_role(
                    "button", name="Confirm payout", exact=True
                ).is_visible()
            )
            self.assertFalse(
                page.locator("[data-agreement-rules]").evaluate("e=>e.open")
            )
            self.assertTrue(page.locator("[data-agreement-key-rules]").is_visible())
            page.screenshot(
                path=str(layouts.OUT / f"single-view-review-{width}.png"),
                full_page=True,
            )
            record["review_facts_and_confirmation_preserved"] = True
        if label not in {"direct-entry", "draft-edit", "draft-errors"}:
            return
        self.assertFalse(page.locator(".counter-entry-bar").is_visible())
        self.assertFalse(page.locator("#draft-loan-summary").is_visible())
        self.assertEqual(page.locator("#id_loan_date").count(), 1)
        if label == "direct-entry":
            description = page.locator('[name="collateral-0-description"]')
            description.fill("Guidance preserves this item")
            photo = page.locator('[name="collateral-0-photograph"]')
            photo.set_input_files(
                {
                    "name": "fictional.png",
                    "mimeType": "image/png",
                    "buffer": b64decode(
                        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a3ioAAAAASUVORK5CYII="
                    ),
                }
            )
            self.assertFalse(page.locator("#draft-loan-summary").is_visible())
            self.assertFalse(page.locator(".counter-entry-bar").is_visible())
            self.assertTrue(page.locator("[data-loan-amounts]").is_visible())
            self.assertEqual(description.input_value(), "Guidance preserves this item")
            self.assertEqual(photo.evaluate("e=>e.files.length"), 1)
            page.screenshot(
                path=str(layouts.OUT / f"single-view-entry-{width}.png"), full_page=True
            )
            self.assertEqual(description.input_value(), "Guidance preserves this item")
            self.assertEqual(photo.evaluate("e=>e.files.length"), 1)
            record["single_view_preserves_input_photo_and_amounts"] = True
            page.reload()
            page.locator("[data-new-loan-entry]").wait_for()
            self.assertEqual(page.locator("[data-density-control]").count(), 0)
        if label == "draft-edit":
            self.assertEqual(page.locator("[data-borrower-result]").count(), 1)
            self.assertNotIn(
                "unavailable",
                page.locator("[data-rate-readiness-summary]").inner_text().lower(),
            )
            record["normal_lookup_responses_verified"] = True
            page.wait_for_selector('[data-amounts-result][data-state="calculated"]')
            self.assertFalse(page.locator("[data-rate-readiness-panel]").is_visible())
            self.assertTrue(page.locator("[data-appraisal-basis]").first.is_visible())
            self.assertNotIn(
                "No usable INR", page.locator("#collateral-formset").inner_text()
            )
            self.assertNotIn(
                "Suggested appraisal", page.locator("#collateral-formset").inner_text()
            )
            self.assertIn(
                "Estimated net payout",
                page.locator("[data-amounts-content]").inner_text(),
            )
            page.screenshot(
                path=str(layouts.OUT / f"draft-amounts-{width}.png"), full_page=True
            )
            page.locator('[name="collateral-0-photograph"]').set_input_files(
                {
                    "name": "fictional-new-photo.png",
                    "mimeType": "image/png",
                    "buffer": b64decode(
                        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a3ioAAAAASUVORK5CYII="
                    ),
                }
            )
            page.locator('[name="collateral-0-allocated_principal"]').fill("11500")
            self.assertEqual(
                page.locator("[data-amounts-content] [data-state]").get_attribute(
                    "data-state"
                ),
                "calculating",
            )
            page.wait_for_selector('[data-amounts-result][data-state="calculated"]')
            self.assertIn("11,500", page.locator("[data-amounts-content]").inner_text())
            page.locator('[name="collateral-0-net_weight"]').fill("")
            self.assertEqual(
                page.locator("[data-amounts-content] [data-state]").get_attribute(
                    "data-state"
                ),
                "incomplete",
            )
            self.assertNotIn(
                "Estimated net payout",
                page.locator("[data-amounts-content]").inner_text(),
            )
            page.locator('[name="collateral-0-net_weight"]').fill("9.000")
            page.locator("[data-recalculate]").click()
            page.wait_for_selector('[data-amounts-result][data-state="calculated"]')
            self.assertEqual(
                page.locator('[name="collateral-0-photograph"]').evaluate(
                    "e => e.files.length"
                ),
                1,
            )
            record["automatic_quote_verified"] = True
        if label == "draft-errors":
            page.locator('a[href="#id_collateral-0-interest_override_reason"]').click()
            self.assertTrue(
                page.locator(
                    "[name=collateral-0-interest_override_reason]"
                ).is_visible()
            )
            self.assertTrue(
                page.locator("[name=collateral-0-interest_override_reason]").evaluate(
                    "e => e === document.activeElement"
                )
            )
        else:
            self.assertFalse(
                page.locator("[data-direct-rate-exception]").first.evaluate(
                    "e => e.open"
                )
            )
        if label == "direct-entry":
            self.assertFalse(page.locator("#expected-loan-number").is_visible())
        loan_date = page.locator("[name=loan_date]")
        self.assertTrue(loan_date.is_visible())
        loan_date.fill("2026-07-17")
        self.assertEqual(loan_date.input_value(), "2026-07-17")

        page.locator("[name=collateral-0-description]").fill(
            "Fictional corrected chain"
        )
        count = page.locator("[data-collateral-form]").count()
        page.locator("#add-collateral").click()
        self.assertEqual(page.locator("[data-collateral-form]").count(), count + 1)
        added = page.locator("[data-collateral-form]").last
        added.get_by_role("button", name="Remove collateral").click()
        self.assertTrue(added.locator('[name$="-DELETE"]').is_checked())
        self.assertFalse(added.is_visible())
        self.assertTrue(
            page.locator("#add-collateral").evaluate(
                "e => e === document.activeElement"
            )
        )
        blocked = page.evaluate("""() => {
            const event = new Event('beforeunload', {cancelable:true});
            window.dispatchEvent(event); return event.defaultPrevented;
        }""")
        self.assertTrue(blocked)
        record["interaction_checks"] = [
            "single view at desktop and mobile widths",
            "visible editable loan date",
            "add/remove collateral",
            "unsaved guard",
            (
                "error disclosure and focus"
                if label == "draft-errors"
                else "exceptions collapsed"
            ),
        ]
