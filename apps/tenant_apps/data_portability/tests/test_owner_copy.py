from datetime import timedelta
from decimal import Decimal
from tempfile import TemporaryDirectory

from django.core.exceptions import PermissionDenied
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from apps.orgs.audit import AuditLog
from ..owner_copy import _write as original_copy_writer
from apps.tenancy.testing import WorkspaceClient, start_workspace_trial
from apps.tenant_apps.loans import models as loans
from apps.tenant_apps.loans.selectors.series_chronology import (
    reviewed_retained_ticket_numbers,
)
from apps.tenant_apps.loans.services.current_state_origination import (
    originate_current_state_loan,
)
from apps.tenant_apps.loans.services.current_state_payments import (
    record_current_state_payment,
)
from apps.tenant_apps.loans.services.pawn_drafts import (
    CollateralDraftInput,
    CreatePawnDraftCommand,
)
from apps.tenant_apps.party.models import Party, PartyDocument

from ..copy_file import copy_path
from ..models import BusinessPackageReceipt
from ..simple_business_jobs import process_workbook_pass, queue_copy
from .fixtures import PortabilityFixture


@override_settings(
    SIMPLE_BUSINESS_EXCHANGE_ENABLED=True,
    CURRENT_STATE_LENDING_ENABLED=True,
    CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"],
)
class OwnerCopyTests(PortabilityFixture):
    def setUp(self):
        super().setUp()
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.enterContext(
            override_settings(
                MEDIA_ROOT=self.temp.name,
                STORAGES={
                    "default": {
                        "BACKEND": "django.core.files.storage.FileSystemStorage"
                    },
                    "staticfiles": {
                        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
                    },
                },
            )
        )
        start_workspace_trial(self.a)
        start_workspace_trial(self.b)
        self.today = timezone.localdate()

    def request_copy(self, workspace, operation, **kwargs):
        job = queue_copy(
            workspace_id=workspace.pk,
            actor=self.actor,
            operation=operation,
            password="test only copy password",
            **kwargs,
        )
        self.assertTrue(process_workbook_pass(workspace_id=workspace.pk))
        job.refresh_from_db()
        return job

    def export(self):
        job = self.request_copy(self.a, "COPY")
        self.assertEqual(job.status, "READY", job.message)
        with default_storage.open(copy_path(job), "rb") as file:
            return file.read()

    def restore(self, data):
        check = self.request_copy(
            self.b, "CHECK", upload=SimpleUploadedFile("test.rokkad", data)
        )
        self.assertEqual(check.status, "READY", check.message)
        self.assertFalse(Party.objects.exists())
        self.assertFalse(BusinessPackageReceipt.objects.exists())
        result = self.request_copy(self.b, "RESTORE", job_id=check.public_id)
        self.assertEqual(result.status, "READY", result.message)
        self.assertEqual(BusinessPackageReceipt.objects.count(), 1)
        self.assertFalse(result.workbook)

    def originate(self, *, day=None):
        day = day or self.today
        license = loans.LoanLicense.objects.create(
            workspace=self.a,
            name="Main",
            license_number="TEST",
            issued_on=day,
            expires_on=self.today + timedelta(days=365),
        )
        series = loans.LoanSeries.objects.create(
            workspace=self.a, license=license, name="Main", code="A"
        )
        loans.LoanNumberSequence.objects.create(
            workspace=self.a,
            series=series,
            document_kind="PAWN_LOAN",
            prefix="A",
            width=5,
            maximum_number=10000,
        )
        from apps.tenant_apps.loans.services import (
            create_pawn_loan_economic_policy,
            create_pawn_metal_interest_rate_policy,
        )

        create_pawn_loan_economic_policy(
            workspace=self.a,
            license=license,
            valuation_method="LATEST_APPRAISAL",
            maximum_ltv_ratio=Decimal("0.8"),
            advance_interest_periods=0,
            effective_from=self.today,
            actor=self.actor,
        )
        create_pawn_metal_interest_rate_policy(
            workspace=self.a,
            license=license,
            metal="GOLD",
            monthly_interest_rate=Decimal("2"),
            effective_from=self.today,
            actor=self.actor,
        )
        party = Party.objects.create(display_name="Portability test")
        doc = PartyDocument(
            workspace=self.a, party=party, title="Synthetic", document_type="OTHER"
        )
        doc.file.save("evidence.pdf", ContentFile(b"synthetic file contents"))
        loan = originate_current_state_loan(
            CreatePawnDraftCommand(
                workspace_id=self.a.pk,
                borrower_id=party.pk,
                license_id=license.pk,
                series_id=series.pk,
                product_version_id=None,
                principal_amount=Decimal(500),
                monthly_interest_rate=Decimal(2),
                loan_date=day,
                tenure_months=6,
                collateral=(
                    CollateralDraftInput(
                        description="Chain",
                        metal="GOLD",
                        gross_weight=Decimal(1),
                        net_weight=Decimal(1),
                        purity_percentage=Decimal(100),
                        latest_appraised_value=Decimal(1000),
                        allocated_principal=Decimal(500),
                    ),
                ),
            ),
            actor=self.actor,
        )
        return loan

    def test_combined_jewellery_and_pawn_copy(self):
        from uuid import uuid4
        from apps.tenant_apps.jewellery.tests import enable
        from apps.tenant_apps.jewellery.models import Position, Stock, Document
        from apps.tenant_apps.jewellery.services import record

        with self.scoped():
            loan = self.originate()
            enable(self.a)
            base = dict(day=self.today, party=Party.objects.get().pk)
            buy = record(
                self.a,
                self.actor,
                uuid4(),
                dict(
                    base,
                    kind="purchase",
                    description="Chain",
                    metal="gold",
                    net=10,
                    method="touch",
                    touch=93,
                    unfixed=True,
                ),
            )
            record(
                self.a,
                self.actor,
                uuid4(),
                dict(
                    base,
                    kind="fix",
                    unit="gold",
                    side="pay",
                    qty=2,
                    basis="fine",
                    per=1,
                    rate=7500,
                ),
            )
            from apps.tenant_apps.jewellery.slips import issue

            issued = issue(self.a, self.actor, buy.pk).issued
            code = Stock.objects.get().code
            approval = record(
                self.a,
                self.actor,
                uuid4(),
                dict(
                    base,
                    kind="inward",
                    metal="silver",
                    description="Bangles",
                    tracking="lot",
                    pieces=10,
                ),
            )
            advance = record(
                self.a,
                self.actor,
                uuid4(),
                dict(
                    base, kind="pay", tenders=[dict(unit="INR", qty=250, advance=True)]
                ),
            )

            def post(kind, **fields):
                return record(
                    self.a, self.actor, uuid4(), dict(base, kind=kind, **fields)
                )

            lot = post(
                "purchase",
                metal="silver",
                tracking="lot",
                pieces=4,
                net=45,
                description="Bands",
                amount=5000,
            )
            parent = Stock.objects.get(origin=lot)
            corrected = post(
                "correct", stock=parent.pk, source=lot.pk, description="Silver bands"
            )
            post("split", stock=parent.pk, net=12, pieces=1, new_tag="split")
            count = post("count")
            data = self.export()
        with self.scoped(self.b):
            from unittest.mock import patch
            from pathlib import Path
            from apps.tenant_apps.data_portability import owner_copy
            from apps.tenant_apps.jewellery.models import Observation

            def private_files():
                return {
                    path
                    for path in Path(self.temp.name).rglob("*")
                    if path.is_file() and path.suffix != ".rokkad"
                }

            before = private_files()
            read_rows = owner_copy._rows

            def dangling(archive, model, counts):
                for row in read_rows(archive, model, counts):
                    if model is Stock:
                        row["origin_id"] = -1
                    yield row

            def preview():
                return self.request_copy(
                    self.b, "CHECK", upload=SimpleUploadedFile("combined.rokkad", data)
                )

            with patch.object(owner_copy, "_rows", dangling):
                self.assertEqual(preview().status, "FAILED")
            checked = preview()
            self.assertEqual(checked.status, "READY")
            with patch.object(
                BusinessPackageReceipt, "save", side_effect=ValueError("interrupted")
            ):
                failed = self.request_copy(self.b, "RESTORE", job_id=checked.public_id)
                self.assertEqual(failed.status, "FAILED")
            for table in (
                Document,
                Position,
                Stock,
                Observation,
                Party,
                loans.PawnLoan,
                BusinessPackageReceipt,
            ):
                self.assertFalse(table.objects.exists(), table)
            self.assertEqual(private_files(), before)
            self.restore(data)

            split = Stock.objects.get(tag="split")
            self.assertEqual(
                (split.parent.code, split.net, split.parent.net), (parent.code, 12, 33)
            )
            self.assertEqual(
                Observation.objects.get(document__key=count.key, stock=split).expected[
                    "description"
                ],
                "Silver bands",
            )
            self.assertEqual(
                Document.objects.get(key=corrected.key).source.key, lot.key
            )
            self.assertEqual(Stock.objects.get(code=code).origin.key, buy.key)
            self.assertEqual(
                Position.objects.get(unit="gold").remaining, Decimal("7.3")
            )
            self.assertEqual(
                Position.objects.get(
                    unit="INR", nature="trade", document__kind="fix"
                ).remaining,
                15000,
            )
            self.assertEqual(
                Position.objects.get(
                    document__key=advance.key, nature="advance", side="receive"
                ).remaining,
                250,
            )
            self.assertEqual(
                Stock.objects.get(
                    pending__key=approval.key, owner="other", here=True
                ).pieces,
                10,
            )
            from apps.tenant_apps.jewellery.models import TradeLine, Allocation

            self.assertEqual(
                TradeLine.objects.get(document__key=buy.key).terms["touch"], "93"
            )
            self.assertEqual(Allocation.objects.get().converted.remaining, 15000)
            self.assertEqual(
                loans.PawnLoan.objects.get().agreed_interest_terms,
                loan.agreed_interest_terms,
            )
            purchase = Document.objects.get(key=buy.key)
            self.assertEqual(purchase.issued, issued)
            self.assertEqual(
                purchase.party_id, loans.PawnLoan.objects.get().borrower_id
            )
            self.assertEqual(Document.objects.count(), 8)

            # Restoring business records must never restore feature grants.
            client = WorkspaceClient(self.b)
            client.force_login(self.actor)
            home = reverse("jewellery:home", args=[self.b.slug])
            directory = reverse("workspace_slug_parties", args=[self.b.slug])
            self.assertEqual(client.get(home).status_code, 403)
            self.assertNotContains(client.get(directory), home)
            enable(self.b)
            self.assertEqual(client.get(home).status_code, 200)
            self.assertContains(client.get(directory), home)
            with PartyDocument.objects.get().file.open("rb") as file:
                self.assertEqual(file.read(), b"synthetic file contents")

    def test_restore_setup_agreement_balance_allocation_and_private_file(self):
        with self.scoped():
            loan = self.originate()
            record_current_state_payment(
                loan.pk,
                actor=self.actor,
                payment_date=self.today,
                principal_paid=100,
                expected_revision=1,
            )
            data = self.export()
            self.assertNotIn(b"synthetic file", data)
        from ..read_business_copy import decrypt, derive
        from io import BytesIO
        from zipfile import ZipFile

        plain = BytesIO()
        decrypt(
            BytesIO(data), plain, lambda salt: derive("test only copy password", salt)
        )
        with ZipFile(plain) as archive:
            self.assertIn("PawnLoan.jsonl", archive.namelist())
            self.assertEqual(archive.read("media/0.pdf"), b"synthetic file contents")
        # Exchange the same fictional pledge through both source readers.
        from pathlib import Path
        from decimal import Decimal
        from ..business_facts import exchange_rows, write_facts
        from ..legacy_preview import build_preview, write_preview
        from .test_legacy_dump import NAMESPACE, source, row

        directory = Path(self.temp.name)
        cloud = directory / "owner.zip"
        cloud.write_bytes(plain.getvalue())
        converted = {r["kind"]: r for r in exchange_rows(cloud, NAMESPACE)}
        self.assertEqual(
            converted["loan"]["facts"]["agreed_terms"], loan.agreed_interest_terms
        )
        self.assertEqual(Decimal(converted["balance"]["facts"]["principal_inr"]), 400)
        self.assertEqual(converted["article"]["facts"]["custody"], "IN_VAULT")
        self.assertIsNotNone(converted["payment"]["facts"]["allocations"])
        data_old = source()
        tables = data_old["tables"]
        tables["girvi_loan"]["1"].update(
            loan_amount="500",
            loan_id=loan.loan_number,
            loan_date=f"{self.today} 00:00:00+00",
        )
        tables["girvi_loanitem"]["1"].update(
            itemdesc="Chain", loanamount="500", weight=None, purity=None
        )
        tables["girvi_loanpayment"]["1"] = row(
            "girvi_loanpayment",
            id="1",
            loan_id="1",
            payment_date=f"{self.today} 00:00:00+00",
            principal_payment="100",
            interest_payment="0",
            payment_amount="100",
            with_release="f",
        )
        summary, records = build_preview(
            data_old, schema="tenant_a", source_namespace=NAMESPACE
        )
        legacy = directory / "legacy"
        write_preview(legacy, summary, records)
        extracted = {r["kind"]: r for r in exchange_rows(legacy)}
        for kind, key in [("loan", "ticket"), ("article", "description")]:
            self.assertEqual(
                converted[kind]["facts"][key], extracted[kind]["facts"][key]
            )
        for kind, key in [
            ("loan", "principal_inr"),
            ("payment", "principal_inr"),
            ("payment", "interest_inr"),
        ]:
            self.assertEqual(
                Decimal(converted[kind]["facts"][key]),
                Decimal(extracted[kind]["facts"][key]),
            )
        self.assertIsNone(extracted["article"]["facts"]["purity_percent"])
        self.assertIsNone(extracted["article"]["facts"]["custody"])
        self.assertNotIn("balance", extracted)
        self.assertFalse(extracted["loan"]["review"]["import_ready"])
        output = directory / "facts.jsonl"
        write_facts(cloud, output, NAMESPACE)
        with self.assertRaises(FileExistsError):
            write_facts(legacy, output)
        with self.scoped(self.b):
            self.restore(data)
            restored = loans.PawnLoan.objects.get()
            self.assertNotEqual(loan.pk, restored.pk)
            self.assertEqual(loan.loan_number, restored.loan_number)
            self.assertEqual(loan.agreed_interest_terms, restored.agreed_interest_terms)
            self.assertIsNone(restored.product_version_id)
            self.assertEqual(restored.current_balance.principal_outstanding, 400)
            self.assertEqual(loans.PawnLoanPayment.objects.get().principal_paid, 100)
            self.assertEqual(loans.LoanNumberSequence.objects.get().next_number, 2)
            with PartyDocument.objects.get().file.open("rb") as file:
                self.assertEqual(file.read(), b"synthetic file contents")
            record_current_state_payment(
                restored.pk,
                actor=self.actor,
                payment_date=self.today,
                principal_paid=10,
                expected_revision=2,
            )
            duplicate = self.request_copy(
                self.b, "CHECK", upload=SimpleUploadedFile("test.rokkad", data)
            )
            self.assertEqual(duplicate.status, "FAILED")
        with self.scoped():
            self.assertEqual(loans.PawnLoanPayment.objects.count(), 1)

    def test_changed_destination_and_late_failure_leave_existing_records_alone(self):
        from unittest.mock import patch
        from pathlib import Path

        with self.scoped():
            self.originate()
            data = self.export()
        with self.scoped(self.b):

            def files():
                return {
                    p
                    for p in Path(self.temp.name).rglob("*")
                    if p.is_file() and p.suffix != ".rokkad"
                }

            before = files()
            with patch.object(
                BusinessPackageReceipt, "save", side_effect=ValueError("late failure")
            ):
                failed = self.request_copy(
                    self.b, "CHECK", upload=SimpleUploadedFile("test.rokkad", data)
                )
                self.assertEqual(failed.status, "FAILED")
            self.assertFalse(Party.objects.exists())
            self.assertEqual(files(), before)
            checked = self.request_copy(
                self.b, "CHECK", upload=SimpleUploadedFile("test.rokkad", data)
            )
            self.assertEqual(checked.status, "READY")
            self.assertEqual(files(), before)
            existing = Party.objects.create(display_name="New customer")
            result = self.request_copy(self.b, "RESTORE", job_id=checked.public_id)
            self.assertEqual(result.status, "FAILED")
            self.assertEqual(Party.objects.get(), existing)
            self.assertFalse(loans.PawnLoan.objects.exists())

    def test_owner_page_copy_and_confirmed_restore(self):
        client = WorkspaceClient(self.a)
        client.force_login(self.actor)

        def url(workspace, name, *args):
            return reverse(
                "workspace_portability:" + name, args=[workspace.slug, *args]
            )

        with self.scoped():
            self.originate()
        home = client.get(url(self.a, "simple_business_exchange"))
        self.assertContains(home, "Prepare encrypted copy")
        self.assertContains(home, "Preview restore")
        password = "owner test password"
        response = client.post(
            url(self.a, "business_copy"), dict(operation="COPY", copy_password=password)
        )
        self.assertEqual(response.status_code, 302)
        with self.scoped():
            self.assertTrue(process_workbook_pass(workspace_id=self.a.pk))
        status = client.get(response.url)
        self.assertContains(status, "Download encrypted business copy")
        job = status.context["job"]
        self.assertEqual(
            client.get(url(self.b, "download_copy", job.public_id)).status_code, 404
        )
        download = client.get(url(self.a, "download_copy", job.public_id))
        data = b"".join(download.streaming_content)
        response = client.post(
            url(self.b, "restore_copy"),
            dict(
                operation="CHECK",
                copy_password=password,
                copy_file=SimpleUploadedFile("test.rokkad", data),
            ),
        )
        self.assertEqual(response.status_code, 302)
        with self.scoped(self.b):
            self.assertTrue(process_workbook_pass(workspace_id=self.b.pk))
        status = client.get(response.url)
        self.assertContains(status, "Confirm restore")
        review = status.context["job"].public_id
        post = dict(operation="RESTORE", review=review)
        self.assertEqual(
            client.post(url(self.b, "restore_copy"), post).status_code, 302
        )
        with self.scoped(self.b):
            self.assertTrue(process_workbook_pass(workspace_id=self.b.pk))
            self.assertTrue(loans.PawnLoan.objects.exists())
        self.assertEqual(
            client.post(url(self.b, "restore_copy"), post).status_code, 400
        )

    def test_restored_recount_preserves_history_without_importing_access(self):
        from django.core.signing import BadSignature
        from apps.orgs.models import Membership
        from apps.tenant_apps.loans.services import physical_verification as vault
        from apps.tenant_apps.loans.services.verification_report import verified_count
        from apps.tenant_apps.loans.tests.test_collateral_media import create_counter

        with self.scoped():
            loan = self.originate()
            counter = create_counter(self.a)
            session = vault.start_physical_verification(
                actor=self.actor, counter_ids=[counter.pk], blind=True
            )
            vault.count_action(session.pk, actor=self.actor, action="reveal")
            observation = vault.record_physical_verification_observation(
                session.pk,
                actor=counter.user,
                collateral_item_id=loan.collateral_items.get().pk,
                classification="MISSING",
            )
            vault.count_action(
                session.pk,
                actor=self.actor,
                action="assign",
                observation_id=observation.pk,
                reviewer=self.actor.pk,
            )
            vault.count_action(
                session.pk,
                actor=self.actor,
                action="recount",
                observation_id=observation.pk,
                result="PRESENT",
                notes="Under tray",
            )
            vault.complete_physical_verification(session.pk, actor=self.actor)
            vault.resolve_physical_verification_discrepancy(
                observation.pk,
                actor=self.actor,
                outcome="CONFIRMED_FOUND",
                reason="Found under tray",
            )
            session.refresh_from_db()
            original = verified_count(session)
            data = self.export()
        with self.scoped(self.b):
            self.restore(data)
            obs = loans.PawnPhysicalVerificationObservation.objects.get()
            restored = obs.session
            self.assertEqual(verified_count(restored), original)
            self.assertEqual(restored.counter_membership_ids, [])
            self.assertFalse(
                Membership.objects.filter(company=self.b, user=counter.user).exists()
            )
            self.assertEqual(restored.count_policy["roster"], [counter.user.username])
            self.assertEqual(obs.recorded_by_id, counter.user_id)
            self.assertNotEqual(obs.pk, observation.pk)
            self.assertEqual(restored.recounts[obs.pk]["result"], "PRESENT")
            self.assertEqual(obs.resolution.outcome, "CONFIRMED_FOUND")
            restored.count_events[-1]["result"] = "ABSENT"
            with self.assertRaises(BadSignature):
                verified_count(restored)
            restored.refresh_from_db()
            restored.public_id = session.public_id
            with self.assertRaises(BadSignature):
                verified_count(restored)
            restored.refresh_from_db()
            restored.signed_report += "x"
            with self.assertRaises(BadSignature):
                verified_count(restored)

    def test_renewal_vault_reservations_and_original_ticket(self):
        from apps.tenant_apps.loans.services.current_state_renewal import (
            preview_current_state_renewal,
            renew_current_state_loan,
        )
        from apps.tenant_apps.loans.services.physical_verification import (
            complete_physical_verification,
            observe_packet,
            start_physical_verification,
        )
        from apps.tenant_apps.loans.services.storage_operations import (
            create_storage_location,
            place_or_transfer_collateral,
        )

        with self.scoped():
            loan = self.originate()
            branch = create_storage_location(
                workspace=self.a,
                level="BRANCH",
                name="Branch",
                code="B",
                actor=self.actor,
            )
            vault = create_storage_location(
                workspace=self.a,
                level="VAULT",
                name="Vault",
                code="V",
                parent=branch,
                actor=self.actor,
            )
            cabinet = create_storage_location(
                workspace=self.a,
                level="CABINET",
                name="Cabinet",
                code="C",
                parent=vault,
                actor=self.actor,
            )
            box = create_storage_location(
                workspace=self.a,
                level="BOX",
                name="Box",
                code="BX",
                parent=cabinet,
                actor=self.actor,
            )
            from apps.tenant_apps.loans.services.storage_operations import (
                packet_token,
                update_packets,
            )

            item = loan.collateral_items.get()
            update_packets(
                workspace=self.a,
                actor=self.actor,
                tokens=[packet_token([item])],
                assignments={item.pk: 2},
            )
            place_or_transfer_collateral(
                item.pk, destination_id=box.pk, reason="placed", actor=self.actor
            )
            session = start_physical_verification(
                scope_location_id=vault.pk, series_id=loan.series_id, actor=self.actor
            )
            observe_packet(
                session.pk,
                item_id=item.pk,
                classification="FOUND",
                observed_location_id=box.pk,
                actor=self.actor,
            )
            complete_physical_verification(session.pk, actor=self.actor)
            from apps.tenant_apps.loans.services.verification_report import (
                verified_count,
            )

            session.refresh_from_db()
            original_report = verified_count(session)
        client = WorkspaceClient(self.a)
        client.force_login(self.actor)

        def ticket(workspace, pk):
            return client.get(
                reverse(
                    "workspace_loans:pawn_loan_ticket_pdf", args=[workspace.slug, pk]
                )
            )

        original = ticket(self.a, loan.pk)
        self.assertEqual(original.status_code, 200)
        with self.scoped():
            args = dict(
                actor=self.actor,
                top_up=Decimal("0"),
                series_id=loan.series_id,
                tenure_months=6,
            )
            review = preview_current_state_renewal(loan, **args)
            renew_current_state_loan(loan.pk, expected_revision=review.revision, **args)
            loans.LoanNumberSequence.objects.update(
                chronological=True,
                minimum_number=3,
                chronological_cutoff=self.today,
                skipped_earlier_numbers=[4],
            )
            AuditLog.log(
                "SETTINGS_UPDATE",
                company=self.a,
                user=self.actor,
                success=True,
                description="Reviewed",
                data=dict(
                    entity="chronological_ticket_register",
                    series_id=loan.series_id,
                    cutoff=self.today.isoformat(),
                    reviewed_retained_numbers={"old": 5, "outside": None},
                ),
            )
            data = self.export()
        with self.scoped(self.b):
            self.restore(data)
            renewal = loans.PawnLoanRenewal.objects.get()
            old = renewal.source_loan
            observed = loans.PawnPhysicalVerificationObservation.objects.get()
            self.assertNotEqual(observed.session.public_id, session.public_id)
            self.assertNotEqual(observed.collateral_item_id, item.pk)
            self.assertEqual(observed.session.signed_report, session.signed_report)
            self.assertEqual(verified_count(observed.session), original_report)
            self.assertEqual(observed.sealed_packet, 2)
            self.assertEqual(observed.expectation.packet_number, 2)
            self.assertEqual(observed.session.scope_series, old.series)
            self.assertEqual(
                renewal.successor_loan.collateral_items.get().packet_number, 2
            )
            self.assertEqual(
                renewal.successor_loan.collateral_items.get().renewed_from.loan, old
            )
            self.assertEqual(
                loans.PawnPhysicalVerificationObservation.objects.get().collateral_item.loan,
                old,
            )
            sequence = loans.LoanNumberSequence.objects.get()
            self.assertEqual(reviewed_retained_ticket_numbers(sequence), {5})
            self.assertEqual(sequence.skipped_earlier_numbers, [4])
            self.assertEqual(
                loans.LoanDocumentIssue.objects.get().source_id, str(old.pk)
            )
        self.assertEqual(ticket(self.b, old.pk).content, original.content)

    def test_corrupt_copy_wrong_password_owner_only_and_expiration(self):
        from ..models import SimpleBusinessWorkbookJob

        with self.scoped():
            self.originate()
            data = self.export()
            with self.assertRaises(PermissionDenied):
                queue_copy(
                    workspace_id=self.a.pk,
                    actor=self.other_actor,
                    operation="COPY",
                    password="test copy only",
                )
            job = SimpleBusinessWorkbookJob.objects.get()
            self.assertTrue(default_storage.exists(copy_path(job)))
            SimpleBusinessWorkbookJob.objects.update(expires_at=timezone.now())
            self.assertFalse(process_workbook_pass(workspace_id=self.a.pk))
            self.assertFalse(default_storage.exists(copy_path(job)))
        with self.scoped(self.b):
            for content, password in (
                (data, "wrong password"),
                (data[:-4] + b"fake", "test only copy password"),
            ):
                job = queue_copy(
                    workspace_id=self.b.pk,
                    actor=self.actor,
                    operation="CHECK",
                    password=password,
                    upload=SimpleUploadedFile("test.rokkad", content),
                )
                self.assertTrue(process_workbook_pass(workspace_id=self.b.pk))
                job.refresh_from_db()
                self.assertEqual(job.status, "FAILED")
                self.assertFalse(job.workbook)
                self.assertFalse(Party.objects.exists())
                self.assertFalse(BusinessPackageReceipt.objects.exists())

    def test_corrected_tickets_and_void_preserve_history(self):
        from apps.tenant_apps.loans.services.current_state_corrections import (
            correct_current_state_collateral,
        )
        from apps.tenant_apps.loans.services.current_state_payments import (
            void_current_state_payment,
        )

        client = WorkspaceClient(self.a)
        client.force_login(self.actor)

        def ticket(workspace, pk):
            response = client.get(
                reverse(
                    "workspace_loans:pawn_loan_ticket_pdf", args=[workspace.slug, pk]
                )
            )
            self.assertEqual(response.status_code, 200)
            return response.content

        with self.scoped():
            loan = self.originate()
        original = ticket(self.a, loan.pk)
        with self.scoped():
            correct_current_state_collateral(
                loan.collateral_items.get().pk,
                actor=self.actor,
                expected_revision=1,
                description="Corrected chain",
                quantity=1,
                metal="GOLD",
                gross_weight=1,
                net_weight=1,
                purity_percentage=100,
                appraised_value=1000,
            )
        corrected = ticket(self.a, loan.pk)
        self.assertNotEqual(original, corrected)
        with self.scoped():
            record_current_state_payment(
                loan.pk,
                actor=self.actor,
                payment_date=self.today,
                principal_paid=100,
                expected_revision=2,
            )
            data = self.export()
        with self.scoped(self.b):
            self.restore(data)
            restored = loans.PawnLoan.objects.get()
            self.assertEqual(loans.LoanDocumentIssue.objects.count(), 2)
            self.assertEqual(
                loans.LoanChangeLog.objects.get(
                    event_kind="CURRENT_STATE_CORRECTED"
                ).metadata["collateral_id"],
                str(restored.collateral_items.get().public_id),
            )
            void_current_state_payment(
                loans.PawnLoanPayment.objects.get().pk,
                actor=self.actor,
                reason="test",
                expected_revision=3,
            )
            self.assertEqual(
                loans.PawnLoanCurrentBalance.objects.get().principal_outstanding, 500
            )
            with (
                loans.LoanDocumentIssue.objects.order_by("pk")
                .first()
                .artifact.open("rb") as file
            ):
                self.assertEqual(file.read(), original)
        self.assertEqual(ticket(self.b, restored.pk), corrected)

    def test_paid_held_independent_settlement_restores_for_later_pickup(self):
        from apps.tenant_apps.loans.services.independent_settlements import (
            review,
            settle,
        )
        from apps.tenant_apps.loans.services.physical_verification import (
            start_physical_verification,
        )

        with self.scoped():
            from apps.tenant_apps.loans.services.storage_operations import (
                create_storage_location,
                packet_token,
                update_packets,
            )
            from ..simple_business_data import export_simple_business_data
            from ..simple_business_import import preview_simple_business_data

            day = self.today - timedelta(days=2)
            loan = self.originate(day=day)
            box = create_storage_location(
                workspace=self.a,
                level="BOX",
                name="Test packet box",
                code="BX",
                actor=self.actor,
            )
            update_packets(
                workspace=self.a,
                actor=self.actor,
                tokens=[packet_token(list(loan.collateral_items.all()))],
                destination_id=box.pk,
            )
            item = loan.collateral_items.get()
            self.assertEqual(item.current_storage_location_id, box.pk)
            loans.LoanNumberSequence.objects.create(
                workspace=self.a,
                series=loan.series,
                document_kind="PAWN_LOAN_RELEASE",
                prefix="R",
            )
            settle(
                workspace=self.a,
                actor=self.actor,
                loan_id=loan.pk,
                day=self.today,
                token=review(loan, self.actor, self.today)["token"],
                actual=Decimal("12"),
                difference="correction",
                returned=False,
                confirmed=True,
            )
            self.assertTrue(
                start_physical_verification(actor=self.actor)
                .expectations.get()
                .paid_held
            )
            workbook = preview_simple_business_data(
                export_simple_business_data(
                    workspace_id=self.a.pk, as_of_date=self.today
                )
            )
            row = workbook.rows["Loans"][0]
            self.assertEqual(row["confirmed_payout_date"].date(), day)
            self.assertEqual(row["loan_date"].date(), day)
            self.assertEqual(
                workbook.rows["Collateral"][0]["custody_state"], "IN_VAULT"
            )
            self.assertEqual(workbook.rows["Payments"][0]["interest_paid"], 12)
            data = self.export()
        with self.scoped(self.b):
            self.restore(data)
            restored = loans.PawnLoan.objects.get()
            self.assertEqual(restored.loan_number, loan.loan_number)
            self.assertEqual(restored.loan_date, day)
            self.assertEqual(restored.agreed_interest_terms, loan.agreed_interest_terms)
            self.assertEqual(
                restored.change_log.get(metadata__payout__isnull=False).metadata[
                    "payout"
                ]["date"],
                day.isoformat(),
            )
            self.assertEqual(
                restored.collateral_items.get().current_storage_location.code, "BX"
            )
            self.assertTrue(
                restored.change_log.filter(
                    reason__contains="Historical calculation correction"
                ).exists()
            )
            self.assertEqual(restored.current_state_payments.get().interest_paid, 12)
            self.assertTrue(
                loans.PawnPhysicalVerificationSession.objects.get()
                .expectations.get()
                .paid_held
            )
            self.assertEqual(restored.collateral_items.get().custody_state, "IN_VAULT")
            settle(
                workspace=self.b,
                actor=self.actor,
                loan_id=restored.pk,
                day=self.today,
                token=review(restored, self.actor, self.today)["token"],
                actual=Decimal("0"),
                difference="",
                returned=True,
                confirmed=True,
            )
            self.assertEqual(restored.current_state_payments.count(), 1)
            self.assertEqual(restored.releases.get().settlement_amount, 0)
            self.assertIsNone(
                restored.collateral_items.get().current_storage_location_id
            )

    def test_unknown_archive_and_released_payment(self):
        from apps.tenant_apps.loans.services.archive import (
            accept_evidence,
            review_document,
        )
        from apps.tenant_apps.loans.services.current_state_closure import (
            close_current_state_loan,
            release_custody_revision,
        )

        from .test_loan_archive import document

        with self.scoped():
            evidence = document()
            accept_evidence(
                workspace_id=self.a.pk,
                actor=self.actor,
                document=evidence,
                expected_sha256=review_document(evidence)["source_sha256"],
                confirmed=True,
            )
            loan = self.originate()
            loans.LoanNumberSequence.objects.create(
                workspace=self.a,
                series=loan.series,
                document_kind="PAWN_LOAN_RELEASE",
                prefix="R",
            )
            close_current_state_loan(
                loan.pk,
                actor=self.actor,
                effective_date=self.today,
                request_key=None,
                expected_revision=1,
                settlement_amount=loan.current_balance.total_due,
                expected_custody_revision=release_custody_revision(
                    loan.collateral_items.all()
                ),
                confirmed_borrower_id=loan.borrower_id,
            )
            data = self.export()
        with self.scoped(self.b):
            self.restore(data)
            archive = loans.HistoricalLoanEvidence.objects.get()
            self.assertEqual(archive.document, evidence)
            self.assertIsNone(archive.document["facts"]["payments"])
            self.assertEqual(loans.PawnLoan.objects.get().state, "CLOSED")
            self.assertEqual(
                loans.PawnLoanRelease.objects.get().valuation_snapshot["payment_id"],
                loans.PawnLoanPayment.objects.get().pk,
            )
            self.assertEqual(
                loans.PawnCollateralItem.objects.get().custody_state,
                loans.PawnCollateralCustodyEvent.objects.get().to_state,
            )

    def test_expired_trial_can_leave_but_cannot_restore(self):
        from apps.tenancy.testing import expire_workspace_trial

        expire_workspace_trial(self.a)
        client = WorkspaceClient(self.a)
        client.force_login(self.actor)

        def url(name):
            return reverse("workspace_portability:" + name, args=[self.a.slug])

        home = client.get(url("simple_business_exchange"))
        self.assertContains(home, "Prepare encrypted copy")
        self.assertNotContains(home, "Preview restore")
        self.assertEqual(
            client.post(url("restore_copy"), {"operation": "CHECK"}).status_code, 403
        )
        self.assertEqual(
            client.post(url("business_copy"), {"operation": "RESTORE"}).status_code, 400
        )
        self.assertEqual(
            client.post(
                url("business_copy"),
                {"operation": "COPY", "copy_password": "test only password"},
            ).status_code,
            302,
        )
        with self.scoped():
            self.assertTrue(process_workbook_pass(workspace_id=self.a.pk))
            from ..models import SimpleBusinessWorkbookJob

            self.assertEqual(SimpleBusinessWorkbookJob.objects.get().status, "READY")


from apps.tenant_apps.loans.tests import test_opening_import as opening


@override_settings(
    SIMPLE_BUSINESS_EXCHANGE_ENABLED=True,
    CURRENT_STATE_LENDING_ENABLED=True,
    CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"],
)
class HistoricalCopyTests(opening.OpeningImportFixture):
    request_copy = OwnerCopyTests.request_copy
    export = OwnerCopyTests.export
    restore = OwnerCopyTests.restore

    def test_historical_opening(self):
        self.check_historical_opening(earlier=False)

    def test_pre_consolidation_owner_copy(self):
        self.check_historical_opening(earlier=True)

    @staticmethod
    def earlier_copy(archive, workspace):
        """Write original v6 streams through the normal signed copy pipeline."""
        import json
        from io import BytesIO
        from zipfile import ZipFile

        original = BytesIO()
        with ZipFile(original, "w") as current:
            original_copy_writer(current, workspace)
        with ZipFile(original) as current:
            manifest = json.loads(current.read("manifest.json"))
            counts = manifest["counts"]
            headers, versions = {}, []
            for line in current.read("LegacyRepaymentTerms.jsonl").splitlines():
                version = json.loads(line)
                header = {
                    key: version.pop(key) for key in ("name", "code", "is_active")
                }
                source = version.pop("source_catalogue_id") or str(9000 + len(headers))
                header.update(id=source, workspace_id=version["workspace_id"])
                for key in (
                    "created_at",
                    "updated_at",
                    "created_by_id",
                    "updated_by_id",
                ):
                    header[key] = version.pop("source_" + key)
                header["created_at"] = header["created_at"] or version["created_at"]
                header["updated_at"] = header["updated_at"] or version["created_at"]
                headers[source] = header
                version["product_id"] = source
                versions.append(version)
            counts.pop("LegacyRepaymentTerms")
            for label, rows in (
                ("LoanProduct", headers.values()),
                ("LoanProductVersion", versions),
            ):
                counts[label] = len(rows)
                archive.writestr(
                    label + ".jsonl", "".join(json.dumps(row) + "\n" for row in rows)
                )
            for name in current.namelist():
                if name in ("manifest.json", "LegacyRepaymentTerms.jsonl"):
                    continue
                data = current.read(name)
                if name == "PawnLoan.jsonl":
                    rows = [json.loads(line) for line in data.splitlines()]
                    for row in rows:
                        row.pop("agreed_repayment_terms")
                    data = "".join(json.dumps(row) + "\n" for row in rows)
                archive.writestr(name, data)
            archive.writestr("manifest.json", json.dumps(manifest))
            return counts

    def check_historical_opening(self, *, earlier):
        from unittest.mock import patch
        from .. import owner_copy

        with (
            TemporaryDirectory() as directory,
            self.settings(
                MEDIA_ROOT=directory,
                STORAGES={
                    "default": {
                        "BACKEND": "django.core.files.storage.FileSystemStorage"
                    },
                    "staticfiles": {
                        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
                    },
                },
            ),
        ):
            start_workspace_trial(self.b)
            with self.scoped():
                self.write()
                from apps.tenant_apps.loans.selectors.balances import (
                    get_pawn_loan_balance,
                )

                before = get_pawn_loan_balance(
                    loans.PawnLoan.objects.get(), as_of_date=timezone.localdate()
                )
                terms = loans.PawnLoan.objects.get().agreed_repayment_terms
                with patch.object(
                    owner_copy,
                    "_write",
                    self.earlier_copy if earlier else original_copy_writer,
                ):
                    data = self.export()
            with self.scoped(self.b):
                self.restore(data)
                loan = loans.PawnLoan.objects.get()
                self.assertEqual(loan.agreed_repayment_terms, terms)
                self.assertEqual(
                    get_pawn_loan_balance(
                        loan, as_of_date=timezone.localdate()
                    ).total_due,
                    before.total_due,
                )
                self.assertEqual(loan.product_version.operational_grace_days, 3)
                self.assertEqual(
                    loans.HistoricalLoanImport.objects.get().loan_id, loan.pk
                )
