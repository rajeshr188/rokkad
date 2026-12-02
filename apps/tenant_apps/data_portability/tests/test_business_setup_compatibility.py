from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from apps.tenant_apps.data_portability import business_package, services
from apps.tenant_apps.loans.models import PawnLendingSettings
from apps.tenant_apps.loans.services import business_setup_portability as setup
from apps.tenant_apps.loans.services.history_contract import HistoryError
from apps.tenant_apps.loans.tests import test_opening_import


class BusinessSetupCompatibilityTests(test_opening_import.OpeningImportFixture):
    def test_legacy_setup_formats_preserve_default_numbering(self):
        with self.scoped():
            for version in range(1, 6):
                with self.subTest(version=version):
                    tables = setup.export_setup(
                        workspace_id=self.a.pk,
                        actor=self.actor,
                        save_file=None,
                        version=version,
                    )
                    sequence = tables["loans.LoanNumberSequence"][0]
                    self.assertEqual(sequence["next_number"], self.sequence.next_number)
                    self.assertNotIn("chronological", sequence)
                    self.assertNotIn("chronological_cutoff", sequence)
                    self.assertNotIn("minimum_number", sequence)

    def test_legacy_setup_holds_chronological_numbering(self):
        with self.scoped():
            self.sequence.chronological = True
            self.sequence.chronological_cutoff = date(2026, 12, 2)
            self.sequence.minimum_number = 2
            self.sequence.save(
                update_fields=[
                    "chronological",
                    "chronological_cutoff",
                    "minimum_number",
                ]
            )
            with self.assertRaisesRegex(HistoryError, "chronological ticket settings"):
                setup.export_setup(
                    workspace_id=self.a.pk, actor=self.actor, save_file=None
                )

    def test_legacy_package_holds_saved_current_lending_defaults(self):
        with self.scoped(), TemporaryDirectory() as folder:
            PawnLendingSettings.objects.create(
                workspace=self.a, overrides={"monthly_interest_rate": "2"}
            )
            with (
                patch.object(services, "require_export_snapshot"),
                self.assertRaisesRegex(HistoryError, "saved current lending defaults"),
            ):
                business_package.write_package(
                    workspace_id=self.a.pk,
                    actor=self.actor,
                    directory=Path(folder),
                    _consistent_snapshot=True,
                )
