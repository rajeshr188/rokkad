"""Run explicitly with manage.py test scripts.check_jewellery_volume and test settings.

Synthetic read load only. Bulk data is a calculator-independent query fixture,
never an admission path. No timing assertions across unlike hardware.
"""

from statistics import median
from time import perf_counter
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from apps.tenancy.testing import WorkspaceClient, start_workspace_trial
from apps.subscriptions.models import SubscriptionEntitlement
from apps.tenant_apps.data_portability.tests.fixtures import PortabilityFixture
from apps.tenant_apps.jewellery.models import (
    Stock,
    Document,
    TradeLine,
    Position,
    Allocation,
)
from apps.tenant_apps.party.models import Party


class CounterVolume(PortabilityFixture):
    def test_overview(self):
        w = self.a
        today = timezone.localdate()
        SubscriptionEntitlement.objects.create(
            subscription=start_workspace_trial(w), feature_code="jewellery.core"
        )
        client = WorkspaceClient(w)
        client.force_login(self.actor)
        for size in (1000, 10000):
            from django.db import transaction

            savepoint = transaction.savepoint()
            previous = 0
            with self.scoped():
                parties = Party.objects.bulk_create(
                    [
                        Party(
                            workspace=w,
                            party_code=f"Sample-{i}",
                            display_name=f"Sample {i}",
                        )
                        for i in range(previous // 10, size // 10)
                    ]
                )
                for base in range(previous, size, 500):

                    def batch(kind, side):
                        return Document.objects.bulk_create(
                            [
                                Document(
                                    workspace=w,
                                    party=parties[i % len(parties)],
                                    actor=self.actor,
                                    day=today,
                                    kind=kind,
                                    side=side,
                                )
                                for i in range(500)
                            ]
                        )

                    purchases = batch("purchase", "pay")
                    stock = Stock.objects.bulk_create(
                        [
                            Stock(
                                workspace=w,
                                origin=purchase,
                                description="Sample lot",
                                tracking="lot",
                                group="finished",
                                pieces=6,
                                net=60,
                                purity=916,
                                day=today,
                                here=True,
                                owner="ours",
                                metal="gold" if i % 3 else "silver",
                            )
                            for i, purchase in enumerate(purchases)
                        ]
                    )
                    issues = 4 if size == 1000 else 2
                    for docs, qty in [(purchases, 10)] + [
                        (batch("sale", "receive"), 4 // issues) for _ in range(issues)
                    ]:
                        lines = TradeLine.objects.bulk_create(
                            [
                                TradeLine(
                                    workspace=w,
                                    document=doc,
                                    stock=s,
                                    measurement={"net": qty * 10, "metal": s.metal},
                                    terms={"base": qty * 5000},
                                    method="direct",
                                    money=qty * 5000,
                                    unfixed=0,
                                )
                                for s, doc in zip(stock, docs)
                            ]
                        )
                        positions = Position.objects.bulk_create(
                            [
                                Position(
                                    workspace=w,
                                    party=doc.party,
                                    document=doc,
                                    line=line,
                                    unit="INR",
                                    side=doc.side,
                                    original=line.money,
                                    remaining=line.money - 100,
                                )
                                for line, doc in zip(lines, docs)
                            ]
                        )
                        payments = batch(docs[0].side, docs[0].side)
                        Allocation.objects.bulk_create(
                            [
                                Allocation(
                                    workspace=w, document=doc, position=p, amount=100
                                )
                                for doc, p in zip(payments, positions)
                            ]
                        )
                self.assertEqual(
                    TradeLine.objects.count(), 5000 if size == 1000 else 30000
                )
            for path in ("", "report/stock/", "report/dues/"):
                times = []
                for i in range(21):
                    with CaptureQueriesContext(connection) as queries:
                        start = perf_counter()
                        response = client.workspace_get("/jewellery/" + path)
                        times.append(perf_counter() - start)
                    self.assertEqual(response.status_code, 200)
                print(
                    f"Units {size}, {path or 'overview'}, queries {len(queries)}, cold {times[0]:.3f}s, warm median {median(times[1:]):.3f}s, p95 {sorted(times[1:])[18]:.3f}s, max {max(times[1:]):.3f}s",
                    flush=True,
                )

            transaction.savepoint_rollback(savepoint)
