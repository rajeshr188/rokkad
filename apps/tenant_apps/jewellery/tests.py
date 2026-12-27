from datetime import timedelta
from decimal import Decimal as D
from uuid import uuid4
from django.core.exceptions import ValidationError, PermissionDenied
from django.db import transaction, connection, IntegrityError
from django.db.models import Sum
from django.utils import timezone
from apps.tenancy.testing import start_workspace_trial
from apps.tenant_apps.data_portability.tests.fixtures import PortabilityFixture
from apps.tenant_apps.party.models import Party
from apps.subscriptions.models import SubscriptionEntitlement
from apps.tenant_apps.jewellery.services import record
from apps.tenant_apps.jewellery.models import (
    Document,
    TradeLine,
    Stock,
    Position,
    Tender,
    StockChange,
    Allocation,
    Observation,
)
from apps.tenant_apps.jewellery.pricing import price


def enable(w):
    return SubscriptionEntitlement.objects.create(
        subscription=start_workspace_trial(w),
        feature_code="jewellery.core",
        enabled=True,
    )


class Counter(PortabilityFixture):
    def setUp(self):
        super().setUp()
        self.grant = enable(self.a)
        self.today = timezone.localdate()
        with self.scoped():
            self.party = Party.objects.create(display_name="Sample Traders")
            self.p = self.party.pk

    def save(self, kind, **data):
        return record(
            self.a,
            self.actor,
            data.pop("key", uuid4()),
            dict({"day": self.today, "party": self.p, "kind": kind}, **data),
        )

    def buy(self, **values):
        return self.save(
            "purchase",
            **dict(
                {"description": "Coin", "metal": "gold", "amount": "10000"}, **values
            ),
        )

    def balance(self, unit="INR", side="pay", nature="trade"):
        return (
            Position.objects.filter(unit=unit, side=side, nature=nature).aggregate(
                n=Sum("remaining")
            )["n"]
            or 0
        )

    def test_JA01_02_03(self):
        with self.scoped(self.b):
            foreign = Party.objects.create(display_name="Outside")
            with self.assertRaises(PermissionDenied):
                record(self.b, self.actor, uuid4(), {})
        with self.scoped():
            with self.assertRaises(ValidationError):
                self.buy(party=foreign.pk)
            lines = [
                dict(description="Ring", tag=f"T{i}", metal="gold", amount=5000)
                for i in range(10)
            ]
            key = uuid4()
            doc = self.buy(key=key, lines=lines)
            self.assertEqual(doc, self.buy(key=key, lines=lines))
            with self.assertRaises(ValidationError):
                self.buy(key=key, lines=lines[:3])
            self.assertEqual(self.balance(), 50000)
            stocks = list(Stock.objects.all())
            self.assertEqual(len(stocks), 10)
            self.save("sale", lines=[dict(stock=s.pk, amount=6000) for s in stocks[:4]])
            self.assertEqual(Stock.objects.filter(owner="ours").count(), 6)
            self.assertEqual(self.balance(side="receive"), 24000)
            self.assertEqual(self.balance(), 50000)
            with self.assertRaises(ValidationError):
                self.save("sale", stock=stocks[0].pk, amount=1)
            self.save("receive", tenders=[dict(unit="INR", qty=4000)])
            self.assertEqual(self.balance(side="receive"), 20000)

    def test_JA04_05(self):
        with self.scoped():
            purchase = self.buy(status="pending", tracking="lot", pieces=3)
            s = Stock.objects.get()
            self.assertFalse(s.available)
            self.save("handover", source=purchase.pk, stock=s.pk, pieces=1)
            self.save("handover", source=purchase.pk, stock=s.pk)
            with self.assertRaises(ValidationError):
                self.save("handover", source=purchase.pk, stock=s.pk)
            sale = self.save("sale", stock=s.pk, amount=400, status="pending")
            self.save("handover", source=sale.pk, stock=s.pk, pieces=1)
            self.save("handover", source=sale.pk, stock=s.pk)
            missing = self.save(
                "unbilled", side="pay", description="Bracelet", metal="silver"
            )
            piece = Stock.objects.get(origin=missing)
            self.assertFalse(piece.available)
            self.assertFalse(Position.objects.filter(document=missing).exists())
            self.save("bill", source=missing.pk, stock=piece.pk, amount=10)
            self.assertEqual(self.balance(), 10010)
            self.assertEqual(Stock.objects.filter(origin=missing).count(), 1)

    def test_JA06_07_08(self):
        with self.scoped():
            self.buy(tracking="lot", pieces=10, net=100, purity=916)
            s = Stock.objects.get()
            self.save("sale", stock=s.pk, pieces=3, net="30.3", amount=300)
            for grams in ("10.2", "9.6"):
                self.save("split", stock=s.pk, pieces=1, net=grams, new_tag=grams)
            s.refresh_from_db()
            self.assertEqual((s.pieces, s.net), (5, D("49.9")))
            for net, purity, touch, fine, due in [
                (10, 916, 93, "9.16", "9.3"),
                (20, 750, 83, "15", "16.6"),
                (10, 916, 102, "9.16", "10.2"),
                (8, 916, "93.5", "7.328", "7.48"),
            ]:
                doc = self.buy(
                    net=net, purity=purity, method="touch", touch=touch, unfixed=True
                )
                item = Stock.objects.get(origin=doc)
                self.assertEqual(
                    (item.fine, TradeLine.objects.get(document=doc).unfixed),
                    (D(fine), D(due)),
                )
            for invalid in [
                dict(purity=1001),
                dict(net="1.0000001"),
                dict(method="touch", touch=90, unfixed=True),
            ]:
                with self.assertRaises(ValidationError):
                    self.buy(**invalid)
            self.save(
                "sale",
                stock=item.pk,
                method="grade",
                basis="grade",
                grade=916,
                rate=6500,
                per=1,
                va=10,
                charges=[dict(label="hallmark", basis="fixed", rate=50)],
            )
            self.assertEqual(self.balance(side="receive"), 57550)
            self.assertEqual(
                price(
                    item,
                    dict(
                        method="direct",
                        amount=20000,
                        charges=[dict(label="making", basis="percent", rate=10)],
                        adjustment=-5,
                    ),
                )["money"],
                21995,
            )

    def metal(self, net, **kwargs):
        return self.buy(net=net, method="touch", touch=100, unfixed=True, **kwargs)

    def test_JA09_10_11(self):
        with self.scoped():
            self.buy(amount=500000)
            self.metal(100)
            last = self.metal(100)
            p = Position.objects.get(document=last)
            fix = dict(side="pay", rate=7500, basis="fine", per=1, unit="gold")
            self.save("fix", **fix, qty=50, target=p.pk)
            self.assertEqual((self.balance("gold"), self.balance()), (150, 875000))
            self.assertFalse(Tender.objects.exists())
            with self.assertRaises(ValidationError):
                self.save("fix", **fix, qty=51, target=p.pk)
            self.save("fix", **fix)
            self.assertEqual(self.balance("gold"), 0)
            self.assertEqual(StockChange.objects.count(), 3)

    def test_JA12_13_14(self):
        with self.scoped():
            self.metal(100, charges=[dict(label="stone", rate=2000, basis="fixed")])
            bar = self.buy(
                tracking="weight",
                group="loose",
                net=40,
                purity=995,
                amount=1,
                tenders=[dict(unit="INR", qty=1)],
            )
            fix = dict(qty=20, rate=7500, basis="fine", per=1, unit="gold")
            with self.assertRaises(ValidationError):
                self.save("pay", fix=fix, tenders=[dict(unit="INR", qty=9999999)])
            self.assertEqual(self.balance(), 2000)
            self.save(
                "pay",
                fix=fix,
                tenders=[
                    dict(
                        unit="gold", qty="39.8", stock=Stock.objects.get(origin=bar).pk
                    ),
                    dict(unit="INR", qty=102000),
                ],
            )
            self.assertEqual((self.balance("gold"), self.balance()), (D("40.2"), 50000))
            self.save("sale", stock=Stock.objects.get(owner="ours").pk, amount=80000)
            self.save(
                "receive",
                tenders=[
                    dict(
                        unit="gold",
                        net=5,
                        purity=1000,
                        description="Metal",
                        qty=5,
                        rate=7000,
                        basis="fine",
                        per=1,
                    ),
                    dict(unit="INR", qty=45000),
                ],
            )
            self.assertEqual(self.balance(side="receive"), 0)
            self.save("pay", tenders=[dict(unit="INR", qty=50000, advance=True)])
            purchase = self.buy(amount=120000)
            self.save(
                "offset",
                credit=Position.objects.get(nature="advance").pk,
                target=Position.objects.get(document=purchase).pk,
                qty=50000,
            )
            self.assertEqual(Position.objects.get(document=purchase).remaining, 70000)
