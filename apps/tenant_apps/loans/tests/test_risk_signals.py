from datetime import date, datetime, timezone
from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.test import SimpleTestCase

from apps.tenant_apps.loans import risk_signals
from apps.tenant_apps.rates.models import Rate


class RiskSignalScopeTests(SimpleTestCase):
    def test_price_scope_includes_rollover_rows_only_when_applicable(self):
        rate = SimpleNamespace(
            pk=None,
            workspace_id=7,
            supersedes_id=None,
            metal=Rate.Metal.GOLD,
            currency=Rate.Currency.INR,
            purity=Rate.Purity.K24,
            effective_at=datetime(2026, 8, 13, 10, tzinfo=timezone.utc),
        )
        for today in (date(2026, 8, 12), date(2026, 8, 13), date(2026, 8, 14)):
            with (
                self.subTest(today=today),
                patch.object(
                    risk_signals, "current_tenant_workspace_id", return_value=7
                ),
                patch.object(risk_signals.Company.objects, "select_for_update") as lock,
                patch.object(risk_signals.timezone, "localdate", return_value=today),
                patch.object(risk_signals, "_advance_later_hints") as advance,
                patch(
                    "apps.tenant_apps.loans.services.risk_scheduling.current_tenant_workspace_id",
                    return_value=7,
                ),
                patch.object(
                    risk_signals.LoanRiskSnapshot.objects, "filter"
                ) as filtered,
            ):
                snapshots = filtered.return_value
                queryset = Mock()
                snapshots.filter.return_value = queryset
                queryset.filter.return_value = queryset
                risk_signals._mark_rate_change(Rate, rate)
                lock.assert_called_once_with(no_key=True)
                lock.return_value.only.return_value.get.assert_called_once_with(pk=7)
                filtered.assert_called_once_with(workspace_id=7, loan__state="ACTIVE")
                query = snapshots.filter.call_args.args[0]
                self.assertIn(("loan__collateral_items__metal", "GOLD"), query.children)
                cutoff = ("as_of_date__gte", date(2026, 8, 13))
                if today < cutoff[1]:
                    self.assertIn(cutoff, query.children)
                    advance.assert_called_once_with(queryset, cutoff[1])
                else:
                    self.assertNotIn(cutoff, query.children)
                    advance.assert_not_called()
                queryset.filter.assert_called_once_with(workspace_id=7)
                queryset.update.assert_called_once()
                self.assertEqual(queryset.update.call_args.kwargs["failure_count"], 0)
                self.assertIn("refresh_due_at", queryset.update.call_args.kwargs)

    def test_irrelevant_currency_or_purity_does_not_invalidate_snapshots(self):
        rate = SimpleNamespace(
            pk=None,
            workspace_id=7,
            supersedes_id=None,
            metal=Rate.Metal.GOLD,
            currency=Rate.Currency.USD,
            purity=Rate.Purity.K24,
            effective_at=datetime(2026, 8, 13, 10, tzinfo=timezone.utc),
        )
        with patch.object(risk_signals.LoanRiskSnapshot.objects, "filter") as filtered:
            risk_signals._mark_rate_change(Rate, rate)

        filtered.assert_not_called()
