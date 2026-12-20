"""Shared fixture reuse must not repeat another suite's scenarios."""

import unittest

from django.test import SimpleTestCase

from . import test_business_package_command as package
from . import test_concurrency as concurrency
from . import test_delegated_loan_preparation as delegated
from . import test_exchange_snapshot as exchange
from . import test_legacy_opening as legacy
from . import test_loan_history as history
from . import test_loan_history_v4 as recorded
from . import test_loan_restore as restore
from . import test_name_reviews as names


class FixtureDiscoveryTests(SimpleTestCase):
    def test_shared_fixtures_do_not_inherit_test_scenarios(self):
        loader = unittest.TestLoader()
        for fixture in (
            history.LoanHistoryFixture,
            recorded.RecordedSourceHistoryFixture,
            legacy.LegacyOpeningFixture,
            concurrency.PortabilityConcurrencyFixture,
        ):
            with self.subTest(fixture=fixture.__name__):
                self.assertEqual(loader.getTestCaseNames(fixture), [])
        for child in (
            delegated.DelegatedHistoryTests,
            delegated.DelegatedLegacyTests,
            package.BusinessPackageCommandTests,
            exchange.ExchangeSnapshotTests,
            restore.LoanFileRestoreTests,
            names.NameReviewTests,
        ):
            with self.subTest(child=child.__name__):
                own = {
                    name
                    for name in child.__dict__
                    if name.startswith("test") and callable(getattr(child, name))
                }
                self.assertEqual(set(loader.getTestCaseNames(child)), own)
