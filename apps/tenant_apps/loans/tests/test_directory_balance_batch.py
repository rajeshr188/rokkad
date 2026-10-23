"""Page-scoped evidence batching preserves canonical collection facts/errors."""

from datetime import date
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.db import connection
from django.test import override_settings
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.tenancy.testing import WorkspaceTestCase
from apps.tenant_apps.loans import models as m
from apps.tenant_apps.loans.selectors.accrual_evidence import load_pawn_accrual_evidence
from apps.tenant_apps.loans.selectors.servicing_contract import get_servicing_position
from apps.tenant_apps.loans.services import approve_pawn_loan, disburse_pawn_loan
from apps.tenant_apps.loans.services.product_catalog import _seed_default_loan_products
from apps.tenant_apps.party.models import Party
from . import test_release_batches as native, test_continuation_admissions as admissions


@override_settings(ROOT_URLCONF="django_project.workspace_urls")
class DirectoryBalanceBatchTests(WorkspaceTestCase):
    setup_tenant = classmethod(native.ReleaseBatchTests.setup_tenant.__func__)
    _configured_setup = native.ReleaseBatchTests._configured_setup
    _payload = native.ReleaseBatchTests._payload

    @classmethod
    def get_test_schema_name(cls):
        return "directory-balance-batch"

    def setUp(self):
        super().setUp()
        self.enterContext(
            override_settings(MEDIA_ROOT=self.enterContext(TemporaryDirectory()))
        )
        self.enterContext(
            patch("django.utils.timezone.localdate", return_value=date(2026, 7, 18))
        )
        self.owner = self.tenant.owner
        self.start_active_trial()
        self.client = self.make_workspace_client()
        self.client.force_login(self.owner)
        self.product_version = _seed_default_loan_products()[0]
        m.LoanProductVersion.objects.filter(pk=self.product_version.pk).update(
            status="ACTIVE"
        )
        self.loans = []
        for index in range(2):
            self.party = Party.objects.create(display_name=f"Batch borrower {index}")
            license, series = self._configured_setup()
            for sequence in m.LoanNumberSequence.objects.filter(series=series):
                sequence.prefix = f"batch-{index}-{sequence.prefix}"
                sequence.save(update_fields=["prefix"])
            response = self.client.post(
                reverse("loans:pawn_loan_create"), self._payload(license, series)
            )
            self.assertEqual(response.status_code, 302)
            loan = m.PawnLoan.objects.latest("pk")
            approve_pawn_loan(loan.pk, actor=self.owner)
            disburse_pawn_loan(
                loan.pk, effective_date=date(2026, 7, 18), actor=self.owner
            )
            loan.refresh_from_db()
            self.loans.append(loan)

    def read(self, ids):
        loans = list(m.PawnLoan.objects.filter(pk__in=ids))
        evidence = load_pawn_accrual_evidence(loans)
        return {
            loan.pk: get_servicing_position(
                loan, as_of_date=date(2026, 7, 18), _accrual_evidence=evidence[loan.pk]
            )
            for loan in loans
        }

    def test_native_page_query_count_does_not_grow_per_displayed_loan(self):
        with CaptureQueriesContext(connection) as first:
            one = self.read([self.loans[0].pk])
        with CaptureQueriesContext(connection) as second:
            both = self.read([loan.pk for loan in self.loans])
        self.assertEqual(len(first), len(second))
        self.assertEqual(one[self.loans[0].pk].balance, both[self.loans[0].pk].balance)

    def test_batch_preparation_failure_retains_per_row_calculations(self):
        url = reverse("loans:pawn_loan_list")
        baseline = self.client.get(url, {"amounts": "1"})
        expected = {
            row["loan"].pk: row["collection_position"].balance
            for row in baseline.context["directory_rows"]
        }
        events = m.PawnLoanEvent.objects.count()

        def load(loans):
            if len(loans) > 1:
                raise ValueError("Unavailable batch source")
            return load_pawn_accrual_evidence(loans)

        with patch(
            "apps.tenant_apps.loans.selectors.accrual_evidence.load_pawn_accrual_evidence",
            side_effect=load,
        ):
            response = self.client.get(url, {"amounts": "1"})
        self.assertEqual(
            {
                row["loan"].pk: row["collection_position"].balance
                for row in response.context["directory_rows"]
            },
            expected,
        )
        self.assertEqual(m.PawnLoanEvent.objects.count(), events)

    def test_one_unsupported_row_stays_unknown_while_other_rows_remain_available(self):
        broken = self.loans[0].pk
        actual = get_servicing_position

        def read(loan, **kwargs):
            if loan.pk == broken:
                raise ValueError("Review this saved contract")
            return actual(loan, **kwargs)

        with patch(
            "apps.tenant_apps.loans.selectors.servicing_contract.get_servicing_position",
            side_effect=read,
        ):
            response = self.client.get(
                reverse("loans:pawn_loan_list"), {"amounts": "1"}
            )
        rows = {row["loan"].pk: row for row in response.context["directory_rows"]}
        self.assertNotIn("collection_position", rows[broken])
        self.assertEqual(rows[broken]["collection_error"], "Review this saved contract")
        self.assertIn("collection_position", rows[self.loans[1].pk])

    def test_prepared_evidence_rejects_a_different_loan(self):
        evidence = load_pawn_accrual_evidence(self.loans)
        with self.assertRaisesMessage(ValueError, "matching loan"):
            get_servicing_position(
                self.loans[1],
                as_of_date=date(2026, 7, 18),
                _accrual_evidence=evidence[self.loans[0].pk],
            )


class MixedDirectoryBalanceParityTests(admissions.AdmissionFixture):
    def test_direct_paper_history_and_opening_balances_match_without_posting(self):
        with self.scoped():
            day = date(2026, 5, 5)
            ids = [loan.pk for loan in self.loans]
            events = m.PawnLoanEvent.objects.count()
            baseline = {
                loan.pk: get_servicing_position(loan, as_of_date=day)
                for loan in m.PawnLoan.objects.filter(pk__in=ids)
            }
            loans = list(m.PawnLoan.objects.filter(pk__in=ids))
            with CaptureQueriesContext(connection) as reads:
                evidence = load_pawn_accrual_evidence(loans)
                prepared = {
                    loan.pk: get_servicing_position(
                        loan, as_of_date=day, _accrual_evidence=evidence[loan.pk]
                    )
                    for loan in loans
                }
            for pk in ids:
                self.assertEqual(prepared[pk].balance, baseline[pk].balance)
                self.assertEqual(prepared[pk].contract, baseline[pk].contract)
                self.assertEqual(prepared[pk].balance_basis, baseline[pk].balance_basis)
            self.assertFalse(
                any(
                    query["sql"]
                    .lstrip()
                    .upper()
                    .startswith(("INSERT ", "UPDATE ", "DELETE "))
                    for query in reads
                )
            )
            self.assertEqual(m.PawnLoanEvent.objects.count(), events)
