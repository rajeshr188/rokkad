"""Run explicitly with manage.py test scripts.check_jewellery_volume and test settings.

Synthetic opening and read loads. Bulk data is a calculator-independent query fixture,
never an admission path. No timing assertions across unlike hardware.
"""

from statistics import median
from time import perf_counter
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from apps.tenancy.testing import WorkspaceClient
from apps.tenant_apps.jewellery.tests import enable
from apps.tenant_apps.data_portability.tests.fixtures import PortabilityFixture
from apps.tenant_apps.jewellery.models import (
    Stock,
    Document,
    TradeLine,
    Position,
    Allocation,
)
from apps.tenant_apps.party.models import Party


def seed_volume(w, actor, size):
    """Shared synthetic read fixture. No posting or correction against these rows."""
    today = timezone.localdate()
    parties = Party.objects.bulk_create(
        [
            Party(
                workspace=w,
                party_code=f"Sample-{i}",
                display_name=f"Sample {i}",
            )
            for i in range(0, size // 10)
        ]
    )
    for base in range(0, size, 500):

        def batch(kind, side):
            return Document.objects.bulk_create(
                [
                    Document(
                        workspace=w,
                        party=parties[(base + i) % len(parties)],
                        actor=actor,
                        day=today,
                        kind=kind,
                        side=side,
                        name=parties[(base + i) % len(parties)].display_name,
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
                        measurement={
                            "net": qty * 10,
                            "metal": s.metal,
                            "description": s.description,
                            "code": str(s.code),
                            "pieces": qty,
                            "group": "finished",
                            "tracking": "lot",
                            "purity": "916",
                            "tag": "",
                        },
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
                    Allocation(workspace=w, document=doc, position=p, amount=100)
                    for doc, p in zip(payments, positions)
                ]
            )


class CounterVolume(PortabilityFixture):
    def test_large_opening(self):
        from uuid import uuid4
        from apps.tenant_apps.jewellery.opening import excel, read
        from apps.tenant_apps.jewellery.slips import submit

        enable(self.a)
        with self.scoped():
            content = excel(
                "Opening",
                [
                    "kind",
                    "source",
                    "owner",
                    "custody",
                    "metal",
                    "description",
                    "verified",
                ],
                [
                    ["stock", f"S{i}", "ours", "here", "gold", "Ring", "yes"]
                    for i in range(10000)
                ],
            ).content
            key = uuid4()
            start = perf_counter()
            data = dict(kind="cutover", day=timezone.localdate(), rows=read(content))
            preview = submit(self.a, self.actor, key, data)
            self.assertFalse(Stock.objects.exists())
            reviewed = perf_counter()
            submit(self.a, self.actor, key, data, preview["token"])
            self.assertEqual(Stock.objects.count(), 10000)
            print(
                f"Opening {len(content)} bytes, review {reviewed-start:.2f}s, save {perf_counter()-reviewed:.2f}s",
                flush=True,
            )

    def test_overview(self):
        w = self.a

        enable(w)
        client = WorkspaceClient(w)
        client.force_login(self.actor)
        for size in (1000, 10000):
            from django.db import transaction

            savepoint = transaction.savepoint()
            with self.scoped():
                seed_volume(w, self.actor, size)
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
