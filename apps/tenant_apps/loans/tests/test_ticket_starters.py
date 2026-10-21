from django.test import SimpleTestCase
import fitz

from apps.tenant_apps.loans.documents import (
    ConfigurableDocumentRenderer,
    DocumentAssetError,
)
from apps.tenant_apps.loans.documents.packs import read_layout_pack
from apps.tenant_apps.loans.documents.ticket_setup import (
    TICKET_SAMPLE_CASES,
    sample_ticket_payload,
)
from apps.tenant_apps.loans.documents.ticket_starters import (
    TICKET_STARTERS,
    ticket_starter_components,
)
from apps.tenant_apps.loans.services.ticket_starters import ticket_starter_pack
from apps.tenant_apps.loans.services.ticket_workflow_packs import (
    read_ticket_workflow_pack,
)


class TicketStarterTests(SimpleTestCase):
    def test_all_examples_and_cases_render_without_business_queries(self):
        for starter in TICKET_STARTERS:
            layout, profile, assets = ticket_starter_components(
                starter.key, workspace_id=7
            )
            for case, _label in TICKET_SAMPLE_CASES:
                for mode in ("design", "print"):
                    with self.subTest(starter=starter.key, case=case, mode=mode):
                        result = ConfigurableDocumentRenderer.render_with_print_profile(
                            sample_ticket_payload(workspace_id=7, case=case),
                            layout,
                            profile,
                            assets=assets,
                            preview=True,
                            design_preview=mode == "design",
                        )
                        with fitz.open(stream=result.pdf, filetype="pdf") as pdf:
                            self.assertEqual(
                                len(pdf), 2 if starter.workflow == "preprinted" else 1
                            )
                            self.assertAlmostEqual(
                                pdf[0].rect.width * 25.4 / 72,
                                148 if len(pdf) == 2 else 297,
                                places=1,
                            )
                            text = "\n".join(page.get_text() for page in pdf)
                            self.assertIn("ORIGINAL", text)
                            self.assertIn("DUPLICATE", text)
                            self.assertIn("NOT AN OFFICIAL ISSUE", text)
                            self.assertNotIn("Workspace:7", text)
                            self.assertEqual(
                                "Ticket number" in text,
                                mode == "design" or starter.workflow == "own_form",
                            )
                            if case == "dense":
                                for index in range(1, 6):
                                    self.assertIn(f"Sample chain {index}", text)

    def test_examples_use_existing_pack_formats_and_neutral_assets(self):
        for starter in TICKET_STARTERS:
            with self.subTest(starter=starter.key):
                content = ticket_starter_pack(starter.key, workspace_id=7)
                inner, profile, _name = read_ticket_workflow_pack(
                    content, workspace_id=7
                )
                _manifest, layout, assets = read_layout_pack(inner, workspace_id=8)
                self.assertEqual(profile.scaling_policy, "ACTUAL_SIZE")
                self.assertEqual(
                    profile.stock_mode,
                    "PREPRINTED" if starter.workflow == "preprinted" else "PLAIN",
                )
                self.assertFalse(layout.business_name_preprinted)
                self.assertFalse(layout.signature_areas)
                self.assertEqual(len(assets), 2)
                for _metadata, binary in assets:
                    with fitz.open(stream=binary, filetype="pdf") as pdf:
                        self.assertEqual(len(pdf), 1)
                        self.assertAlmostEqual(
                            pdf[0].rect.height * 25.4 / 72, 210, places=1
                        )
                        for private_value in (
                            "SAMPLE-00001",
                            "JCL",
                            "JSK",
                            "Workspace:",
                            "10000",
                        ):
                            self.assertNotIn(private_value, pdf[0].get_text())

    def test_preprinted_summary_is_duplicate_only_and_rate_remains_internal(self):
        layout, _profile, _assets = ticket_starter_components(
            "stationery_v1", workspace_id=7
        )
        blocks = layout.all_blocks()
        summary = next(
            block for block in blocks if block.binding == "loan.summary_label"
        )
        self.assertEqual(summary.copy_scope, "DUPLICATE")
        self.assertFalse(layout.require_interest_rate)
        self.assertFalse(
            any(
                block.binding == "loan.monthly_interest_rate"
                for block in layout.all_blocks()
            )
        )
        self.assertIn(
            "loan.monthly_interest_rate",
            {field.key for field in sample_ticket_payload(workspace_id=7).fields},
        )

    def test_sample_assets_never_satisfy_another_workspace_or_official_media(self):
        layout, profile, assets = ticket_starter_components(
            "plain_form_v1", workspace_id=7
        )
        with self.assertRaises(DocumentAssetError):
            ConfigurableDocumentRenderer.render_with_print_profile(
                sample_ticket_payload(workspace_id=8),
                layout,
                profile,
                assets=assets,
                preview=True,
            )
        with self.assertRaises(DocumentAssetError):
            ConfigurableDocumentRenderer.render_with_print_profile(
                sample_ticket_payload(workspace_id=7),
                layout,
                profile,
                assets=assets,
            )

    def test_versioned_examples_reject_unknown_keys_and_keep_stable_definitions(self):
        for key in ("../private", "jcl", "plain_form_v2", ""):
            with self.assertRaises(ValueError):
                ticket_starter_components(key, workspace_id=7)
        first = ticket_starter_components("plain_form_v1", workspace_id=7)
        second = ticket_starter_components("plain_form_v1", workspace_id=8)
        self.assertEqual(first[0].content_hash, second[0].content_hash)
        self.assertEqual(
            [asset.sha256 for asset in first[2]], [asset.sha256 for asset in second[2]]
        )
