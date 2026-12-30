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
from apps.subscriptions.models import Subscription, SubscriptionEntitlement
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
        subscription=Subscription.objects.filter(company=w).first()
        or start_workspace_trial(w),
        feature_code="jewellery.core",
        enabled=True,
    )


class CounterCase(PortabilityFixture):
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


class Counter(CounterCase):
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

    def test_JA15_16(self):
        with self.scoped():
            for kind in ("inward", "outward"):
                lot = dict(
                    description="Bangles", metal="gold", tracking="lot", pieces=10
                )
                if kind == "outward":
                    self.buy(**lot)
                    lot = dict(stock=Stock.objects.get(origin__kind="purchase").pk)
                doc = self.save(kind, **lot)
                s = Stock.objects.get(pending=doc)
                self.save("bill", source=doc.pk, stock=s.pk, pieces=6, amount=6000)
                self.save("send_back", source=doc.pk, stock=s.pk, pieces=3)
                s.refresh_from_db()
                self.assertEqual(
                    (s.pieces, s.here, s.owner),
                    (1, kind == "inward", "ours" if kind == "outward" else "other"),
                )
                self.assertEqual(
                    StockChange.objects.filter(
                        action="title", document__source=doc
                    ).count(),
                    1,
                )

    def test_JA17_18(self):
        with self.scoped():
            self.buy(tracking="lot", pieces=5)
            sale = self.save(
                "sale",
                stock=Stock.objects.get().pk,
                amount=50000,
                tenders=[dict(unit="INR", qty=50000)],
            )
            line = TradeLine.objects.get(document=sale)
            p = Position.objects.get(line=line)
            self.save(
                "return",
                source=sale.pk,
                line=line.pk,
                stock=line.stock_id,
                pieces=2,
                consideration={str(p.pk): 20000},
            )
            self.assertEqual(self.balance(nature="credit"), 20000)
            self.assertEqual(Tender.objects.get().value, 50000)
            self.buy(tag="Retail")
            self.save(
                "sale",
                stock=Stock.objects.get(tag="Retail").pk,
                amount=80000,
                exchange=dict(
                    description="Old",
                    gross=10,
                    deduction=".5",
                    purity=750,
                    touch=75,
                    method="touch",
                    rate=7500,
                    per=1,
                    basis="fine",
                ),
                tenders=[dict(unit="INR", qty="26562.50")],
            )
            self.assertEqual(Stock.objects.get(group="old").fine, D("7.125"))
            self.assertEqual(self.balance(side="receive"), 0)

    def test_JA19_20_24(self):
        with self.scoped():
            purchase = self.buy(tracking="lot", pieces=100)
            s = Stock.objects.get()
            self.save(
                "correct", source=purchase.pk, stock=s.pk, description="Corrected"
            )
            count = self.save("count")
            obs = Observation.objects.get()
            self.save("observe", source=count.pk, observation=obs.pk, pieces=98)
            s.refresh_from_db()
            self.assertEqual(s.pieces, 100)
            self.save(
                "resolve", source=count.pk, observation=obs.pk, resolution="adjust"
            )
            s.refresh_from_db()
            self.assertEqual((s.description, s.pieces), ("Corrected", 98))
            with self.assertRaises(ValidationError):
                self.save(
                    "correct", source=purchase.pk, stock=s.pk, description="Unsafe"
                )

    def test_JA21_22_23(self):
        from apps.tenant_apps.jewellery.opening import excel, read, COLUMNS

        with self.scoped():
            rows = []
            for unit, detail, residual, total in [
                ("INR", 200000, 100000, 300000),
                ("gold", 150, 50, 200),
            ]:
                base = dict(party_code=self.party.party_code, side="pay", unit=unit)
                rows.extend(
                    [
                        dict(
                            base,
                            source=unit + "1",
                            kind="detail",
                            reference="B1",
                            outstanding=detail,
                        ),
                        dict(
                            base,
                            source=unit + "2",
                            kind="residual",
                            outstanding=residual,
                            confirmed=total,
                        ),
                    ]
                )
            for owner, custody, net in [
                ("ours", "here", 800),
                ("ours", "outward", 200),
                ("other", "inward", 150),
            ]:
                rows.append(
                    dict(
                        source=custody,
                        kind="stock",
                        description="Lot",
                        tracking="weight",
                        metal="gold",
                        party_code=self.party.party_code,
                        owner=owner,
                        custody=custody,
                        net=net,
                        verified="yes",
                    )
                )
            rows = read(
                excel(
                    "Opening", COLUMNS, [[r.get(k) for k in COLUMNS] for r in rows]
                ).content
            )
            with self.assertRaises(ValidationError):
                self.save("cutover", rows=rows + rows[:1])
            self.assertFalse(Document.objects.exists())
            self.save("cutover", rows=rows)
            self.assertEqual((self.balance(), self.balance("gold")), (300000, 200))
            self.assertEqual(
                Stock.objects.filter(owner="ours").aggregate(n=Sum("net"))["n"], 1000
            )
            self.assertEqual(
                Stock.objects.filter(here=True).aggregate(n=Sum("net"))["n"], 950
            )
            with self.assertRaises(ValidationError):
                self.buy(reference="B1")
            with self.assertRaises(ValidationError):
                self.save("cutover", rows=rows)

    def test_quotes_full_fix_rounding_and_history(self):
        from apps.tenant_apps.jewellery.pricing import quote, value
        from apps.tenant_apps.jewellery.slips import issue, submit
        from apps.tenant_apps.jewellery.reports import report

        with self.scoped():
            for grade in (916, 999):
                agreed = quote(dict(basis="convert", grade=grade, rate=75000, per=10))
                self.assertEqual(value(D(grade) / 100, agreed), 75000)
                with self.assertRaises(ValidationError):
                    quote(dict(basis="fine", grade=grade, rate=75000, per=10))
            yesterday = self.today - timedelta(days=1)
            buy = self.buy(net=1, day=yesterday, physical=self.today)
            hist = report(self.a, "stock", yesterday, {})[0].get()
            self.assertFalse(hist.after["here"])
            self.assertTrue(Stock.objects.get().available)
            slip = issue(self.a, self.actor, buy.pk).issued
            with self.assertRaises(ValidationError):
                self.save("correct", source=buy.pk, reference="Changed")
            self.party.display_name = "New Name"
            self.party.save()
            self.assertEqual(issue(self.a, self.actor, buy.pk).issued, slip)
            for _ in range(2):
                self.metal(1)
            data = dict(
                kind="fix",
                party=self.p,
                day=self.today,
                unit="gold",
                side="pay",
                rate="1.005",
                per=1,
                basis="fine",
            )
            key = uuid4()
            preview = submit(self.a, self.actor, key, data)
            self.metal(1)
            with self.assertRaises(ValidationError):
                submit(self.a, self.actor, key, data, preview["token"])
            self.assertEqual(self.balance("gold"), 3)
            fix = record(self.a, self.actor, key, data)
            self.assertEqual(
                list(
                    Position.objects.filter(document=fix)
                    .order_by("pk")
                    .values_list("original", flat=True)
                ),
                [D("1.01"), D("1.01"), D("1.00")],
            )

    def test_JA09_matrix_and_metal_advance(self):
        with self.scoped():
            for i in (True, False):
                for j in (True, False):
                    bought = self.buy(
                        net=100,
                        purity=916,
                        method="touch",
                        touch=93,
                        unfixed=i,
                        **({} if i else dict(rate=7500, basis="fine", per=1)),
                    )
                    self.save(
                        "sale",
                        stock=Stock.objects.get(origin=bought).pk,
                        method="touch",
                        touch="93.5",
                        unfixed=j,
                        **({} if j else dict(rate=7500, basis="fine", per=1)),
                    )
            self.assertEqual(
                (self.balance("gold"), self.balance("gold", "receive")), (186, 187)
            )
            self.assertFalse(Stock.objects.filter(owner="ours").exists())
            bar = self.buy(tracking="weight", group="loose", net=25, purity=995)
            self.save(
                "pay",
                tenders=[
                    dict(
                        unit="gold",
                        qty=25,
                        stock=Stock.objects.get(origin=bar).pk,
                        advance=True,
                    )
                ],
            )
            self.assertEqual(Tender.objects.get().stock.fine, D("24.875"))
            target = Position.objects.get(document=self.metal(100))
            before = StockChange.objects.count()
            self.save(
                "offset",
                credit=Position.objects.get(nature="advance").pk,
                target=target.pk,
                qty=25,
            )
            target.refresh_from_db()
            self.assertEqual(
                (target.remaining, StockChange.objects.count()), (75, before)
            )
            with self.assertRaises(ValidationError):
                self.save(
                    "pay",
                    tenders=[dict(unit="silver", qty=10, stock=target.line.stock_id)],
                )

    def test_return_both_fixed_and_unfixed(self):
        with self.scoped():
            buy = self.metal(100, tracking="lot", pieces=10)
            line = TradeLine.objects.get(document=buy)
            fix = self.save(
                "fix", unit="gold", side="pay", rate=7500, per=1, basis="fine", qty=50
            )
            gold = Position.objects.get(document=buy)
            cash = Position.objects.get(document=fix)
            self.save(
                "return",
                source=buy.pk,
                stock=line.stock_id,
                line=line.pk,
                pieces=2,
                net=20,
                consideration={str(gold.pk): 10, str(cash.pk): 75000},
            )
            self.assertEqual((self.balance("gold"), self.balance()), (40, 300000))
            self.assertFalse(Tender.objects.exists())

    def test_approval_review_return_and_chronology(self):
        from apps.tenant_apps.jewellery.slips import submit

        with self.scoped():
            y = self.today - timedelta(days=1)
            bought = self.buy(tracking="lot", pieces=3, net=30)
            self.save("correct", source=bought.pk, correct_day=y)
            bought.refresh_from_db()
            self.assertEqual(bought.day, y)
            line = TradeLine.objects.get(document=bought)
            data = dict(
                kind="return",
                day=self.today,
                source=bought.pk,
                line=line.pk,
                stock=line.stock_id,
                net=10,
                pieces=1,
                consideration={str(Position.objects.get().pk): 1000},
            )
            key = uuid4()
            review = submit(self.a, self.actor, key, data)
            submit(self.a, self.actor, key, data, review["token"])
            self.assertEqual(self.balance(), 9000)
            self.assertEqual(Stock.objects.get(owner="ours").pieces, 2)
            with self.assertRaises(ValidationError):
                self.save("correct", source=bought.pk, correct_day=self.today)

    def test_AT03_rollback_and_retry(self):
        from unittest.mock import patch
        from .slips import submit
        from .balances import add

        with self.scoped():
            key = uuid4()
            data = dict(
                kind="purchase",
                day=self.today,
                party=self.p,
                description="Chain",
                metal="gold",
                amount="125.50",
            )
            token = submit(self.a, self.actor, key, data)["token"]

            def after_balance(*args, **kwargs):
                add(*args, **kwargs)
                raise RuntimeError("Interrupted after balance")

            with patch(
                "apps.tenant_apps.jewellery.services.add", side_effect=after_balance
            ):
                with self.assertRaises(RuntimeError):
                    submit(self.a, self.actor, key, data, token)
            for model in (Document, Stock, TradeLine, Position, StockChange):
                self.assertFalse(model.objects.exists())
            submit(self.a, self.actor, key, data, token)
            # The caller lost the response and resubmits the same reviewed form.
            self.assertEqual(
                submit(self.a, self.actor, key, data, token), Document.objects.get()
            )
            self.assertEqual(self.balance(), D("125.50"))
            self.assertEqual(StockChange.objects.count(), 1)

    def test_JA20_count_changed_and_missing(self):
        with self.scoped():
            first = self.buy(net=5)
            self.buy(tracking="weight", net=10)
            count = self.save("count")
            changed = Observation.objects.get(stock__origin=first)
            self.save("place", stock=changed.stock_id, place="Shelf 2")
            self.save(
                "observe",
                source=count.pk,
                observation=changed.pk,
                pieces=1,
                net=5,
                place="Shelf 1",
            )
            changed.refresh_from_db()
            self.assertTrue(changed.observed["changed"])
            with self.assertRaises(ValidationError):
                self.save(
                    "resolve",
                    source=count.pk,
                    observation=changed.pk,
                    resolution="adjust",
                )
            missing = Observation.objects.exclude(pk=changed.pk).get()
            self.save(
                "observe", source=count.pk, observation=missing.pk, net="0.000000"
            )
            self.save(
                "resolve", source=count.pk, observation=missing.pk, resolution="adjust"
            )
            self.assertEqual(Stock.objects.get(owner="missing").pk, missing.stock_id)
            with self.assertRaises(ValidationError):
                self.save(
                    "resolve",
                    source=count.pk,
                    observation=missing.pk,
                    resolution="adjust",
                )
            self.assertEqual(self.balance(), 20000)

    def test_metal_position_by_title_and_day(self):
        from .reports import report, prepare, workbook
        from openpyxl import load_workbook
        from io import BytesIO

        with self.scoped():
            prior = self.today - timedelta(days=2)
            self.buy(net=100, purity=1000, tracking="weight", day=prior)
            self.save(
                "inward", description="Supplier ring", metal="gold", net=10, purity=916
            )
            self.save("outward", stock=Stock.objects.get(owner="ours").pk, net=20)
            self.save(
                "receive",
                tenders=[
                    dict(
                        unit="gold",
                        net=5,
                        qty=5,
                        purity=1000,
                        description="Advance",
                        advance=True,
                    )
                ],
            )
            item = self.metal(50, purity=1000)
            self.save(
                "sale",
                stock=Stock.objects.get(origin=item).pk,
                method="touch",
                touch="100.5",
                unfixed=True,
            )
            for side, qty, rate in [("pay", 30, 9200), ("receive", 20, 9300)]:
                self.save(
                    "fix",
                    side=side,
                    unit="gold",
                    qty=qty,
                    rate=rate,
                    basis="fine",
                    per=1,
                )
            self.save(
                "pay",
                tenders=[
                    dict(
                        unit="gold",
                        net=20,
                        qty=20,
                        stock=Stock.objects.get(owner="ours", net=80).pk,
                    )
                ],
            )
            self.save(
                "receive",
                tenders=[
                    dict(
                        unit="gold",
                        net=20,
                        qty=20,
                        purity=1000,
                        description="Fine receipt",
                    )
                ],
            )
            prepared = prepare(self.a, "exposure", {})
            summary = prepared[-1]
            self.assertEqual(summary["totals"][1], ("gold", "10.25", "0", "10.25"))
            gold, silver = summary["metal_position"]
            self.assertEqual(
                [gold[k] for k in ("here", "away", "trade", "credits", "total")],
                ["85", "20", "10.25", "-5", "110.25"],
            )
            self.assertEqual(silver["total"], "0")
            history = report(self.a, "exposure", prior, {})[-1]
            self.assertEqual(history["metal_position"][0]["total"], "100")
            self.assertNotIn(
                "metal_position",
                report(self.a, "exposure", self.today, {"party": self.p})[-1],
            )
            book = load_workbook(
                BytesIO(workbook("exposure", prepared).content), read_only=True
            )
            self.assertTrue(
                any("110.25" in str(row) for sheet in book for row in sheet.values)
            )
            book.close()
            self.buy(net=1)
            self.assertIsNone(
                prepare(self.a, "exposure", {})[-1]["metal_position"][0]["total"]
            )

    def test_review_correct_and_retry_payment_last_allocation_first(self):
        from .slips import submit, issue
        from .reports import report

        with self.scoped():
            yesterday = self.today - timedelta(days=1)
            for i, amt in enumerate((30000, 18000, 2000)):
                self.buy(reference=f"B-{i}", amount=amt, day=yesterday, due=yesterday)
            payment = self.save(
                "pay", day=yesterday, tenders=[dict(unit="INR", qty=50000)]
            )
            t = Tender.objects.get(document=payment)
            data = dict(
                kind="correct",
                day=self.today,
                source=payment.pk,
                tender=t.pk,
                qty=45000,
                note="Verified bank transfer",
            )
            key = uuid4()
            review = submit(self.a, self.actor, key, data)
            self.assertEqual(self.balance(), 0)
            self.assertIn("B-2", str(review["rows"]))
            self.assertIn("B-1", str(review["rows"]))
            self.assertNotIn("B-0", str(review["rows"]))
            change = submit(self.a, self.actor, key, data, review["token"])
            self.assertEqual(
                change, submit(self.a, self.actor, key, data, review["token"])
            )
            self.assertEqual(
                list(
                    Position.objects.order_by("pk").values_list("remaining", flat=True)
                ),
                [0, 3000, 2000],
            )
            self.assertEqual(
                list(
                    Allocation.objects.order_by("pk").values_list("amount", flat=True)
                ),
                [30000, 15000],
            )
            self.assertEqual(Tender.objects.get().accepted, 45000)
            self.assertEqual(Tender.objects.get().value, 45000)
            self.assertEqual(Tender.objects.get().document.day, yesterday)
            for day in (yesterday, self.today):
                summary = report(self.a, "statement", day, {"party": self.p})[-1]
                self.assertEqual(summary["totals"][0][2], "5000")
            self.assertEqual(summary["due_summary"][0]["overdue"], 5000)
            for invalid in ({"qty": 48001}, {"qty": 42000, "note": ""}, {"qty": 0}):
                with self.assertRaises(ValidationError):
                    self.save(**(data | invalid))
            key = uuid4()
            data.update(qty=47000)
            token = submit(self.a, self.actor, key, data)["token"]
            self.save(**(data | dict(qty=46000)))
            with self.assertRaises(ValidationError):
                submit(self.a, self.actor, key, data, token)
            self.assertEqual(self.balance(), 4000)
            issue(self.a, self.actor, payment.pk)
            with self.assertRaises(ValidationError):
                self.save(**data)

    def test_receipt_correction_keeps_actual_metal_and_rejects_advance(self):
        with self.scoped():
            self.buy()
            self.save("sale", stock=Stock.objects.get().pk, amount=50000)
            receipt = self.save(
                "receive",
                tenders=[
                    dict(unit="INR", qty=40000),
                    dict(
                        unit="gold",
                        net=1,
                        purity=1000,
                        qty=1,
                        description="Bar",
                        rate=10000,
                        basis="fine",
                        per=1,
                    ),
                ],
            )
            cash = Tender.objects.get(unit="INR")
            metal = Tender.objects.get(unit="gold")
            self.save(
                "correct",
                source=receipt.pk,
                tender=cash.pk,
                qty=35000,
                note="Bank confirmation",
            )
            self.assertEqual(self.balance(side="receive"), 5000)
            self.assertEqual(Stock.objects.get(owner="ours").fine, 1)
            with self.assertRaises(ValidationError):
                self.save(
                    "correct", source=receipt.pk, tender=metal.pk, qty=2, note="Weight"
                )
            extra = self.save(
                "receive", tenders=[dict(unit="INR", qty=6000, excess=True)]
            )
            with self.assertRaises(ValidationError):
                self.save(
                    "correct",
                    source=extra.pk,
                    tender=Tender.objects.get(document=extra).pk,
                    qty=3000,
                    note="Excess",
                )
            self.assertEqual(self.balance(nature="advance"), 1000)

    def test_JA26_reconcile_by_unit_party_and_date(self):
        from .reports import report, overview

        with self.scoped():
            earlier = self.today - timedelta(days=40)
            self.metal(10, day=earlier, due=earlier)
            sold = self.buy(
                net=7, amount=300, day=earlier, physical=self.today, metal="silver"
            )
            self.save(
                "sale",
                stock=Stock.objects.get(origin=sold).pk,
                method="touch",
                touch=100,
                unfixed=True,
            )
            self.save("receive", tenders=[dict(unit="INR", qty=500, advance=True)])
            self.save(
                "fix", side="pay", unit="gold", rate=7000, qty=4, basis="fine", per=1
            )
            self.save("pay", tenders=[dict(unit="INR", qty=100)])
            expected = [
                ("INR", "0", "28200", "-28200"),
                ("gold", "0", "6", "-6"),
                ("silver", "7", "0", "7"),
            ]
            home = overview(self.a)
            self.assertEqual(home["totals"], expected)
            self.assertEqual(home["credits"], 1)
            for label in ("statement", "dues"):
                qs, _, _, summary = report(self.a, label, self.today, {"party": self.p})
                self.assertEqual(summary["totals"], expected)
                self.assertEqual(summary["credits"][0], ("INR", "0", "500", "-500"))
            overdue, _, show, _ = report(
                self.a, "dues", self.today, {"queue": "overdue"}
            )
            self.assertEqual(overdue.count(), home["overdue"])
            self.assertEqual({show(p)[1][-1] for p in overdue}, {"31–60"})
            qs, _, show, _ = report(self.a, "receive", self.today, {})
            self.assertEqual(show(qs.get())[1][-1], "Unknown")
            qs, _, show, _ = report(self.a, "purchases", earlier, {})
            before = show(qs.get(document=sold))[1]
            self.assertEqual(before[-3], str(sold.key))
            self.assertEqual(D(before[-1][0]["balance"]), 300)
            qs, _, show, _ = report(self.a, "purchases", self.today, {})
            after = show(qs.get(document=sold))[1]
            self.assertIsNone(after[-3])
            self.assertEqual(D(after[-1][0]["balance"]), 200)
            other = Party.objects.create(display_name="Other")
            self.buy(party=other.pk)
            self.assertEqual(
                report(self.a, "statement", self.today, {"party": self.p})[-1][
                    "totals"
                ],
                expected,
            )

    def test_JA08_components_and_JA11_override(self):
        with self.scoped():
            b = self.buy(
                tracking="lot",
                pieces=2,
                net=8,
                amount=1000,
                charges=[
                    dict(label="making", rate=25, basis="piece"),
                    dict(label="stone", rate=10, basis="net"),
                    dict(label="hallmark", rate=1, basis="percent"),
                ],
                adjustment=-10,
            )
            self.assertEqual(TradeLine.objects.get(document=b).money, 1130)
            with self.assertRaises(ValidationError):
                self.metal(1, charges=[dict(label="making", rate=10, basis="net")])
            a = self.metal(8)
            b = self.metal(10)
            first, second = [Position.objects.get(document=x) for x in (a, b)]
            fix = dict(unit="gold", rate=7500, per=1, basis="fine", side="pay")
            self.save("fix", **fix, qty=2)
            self.save("fix", **fix, allocations={str(first.pk): 1, str(second.pk): 4})
            first.refresh_from_db()
            second.refresh_from_db()
            self.assertEqual((first.remaining, second.remaining), (5, 6))
            with self.assertRaises(ValidationError):
                self.save("fix", **fix, qty=2, allocations={str(first.pk): 3})

    def test_AT06_opening_and_JA21_residual_evidence(self):
        from .opening import read, excel, COLUMNS
        from .slips import submit

        with self.scoped():
            for bad in (
                b"not a workbook",
                b"x" * 2_000_001,
                excel(
                    "Opening", ["source", "source", "kind"], [["a", "b", "stock"]]
                ).content,
            ):
                with self.assertRaises(ValidationError):
                    read(bad)
            detail = dict(
                kind="detail",
                unit="INR",
                party_code=self.party.party_code,
                reference="A",
                source="1",
                side="pay",
                original="200000",
                outstanding="75000",
            )
            advance = dict(
                kind="advance",
                unit="silver",
                party_code=self.party.party_code,
                source="2",
                side="receive",
                outstanding="15.1",
            )
            rows = read(
                excel(
                    "Opening",
                    COLUMNS,
                    [[r.get(k) for k in COLUMNS] for r in (detail, advance)],
                ).content
            )
            data = dict(kind="cutover", day=self.today, rows=rows)
            key = uuid4()
            preview = submit(self.a, self.actor, key, data)
            self.assertFalse(Document.objects.exists())
            doc = submit(self.a, self.actor, key, data, preview["token"])
            self.assertEqual(
                doc, submit(self.a, self.actor, key, data, preview["token"])
            )
            self.assertEqual(self.balance(), 75000)
            self.assertEqual(self.balance("silver", "receive", "advance"), D("15.1"))
            self.assertFalse(Tender.objects.exists())
            self.assertFalse(StockChange.objects.exists())
            line = Position.objects.get(unit="INR")
            with self.assertRaises(ValidationError):
                self.save(
                    "correct", source=line.document_id, position=line.pk, qty=200001
                )
            self.save("correct", source=line.document_id, position=line.pk, qty=74500)
            self.buy(amount=500)
            self.assertEqual(self.balance(), 75000)

    def test_AT01(self):
        with self.scoped(self.b):
            other = Party.objects.create(display_name="Different")
        with self.scoped():
            self.buy()
            self.assertFalse(Party.objects.filter(pk=other.pk).exists())
            with self.assertRaises(IntegrityError), transaction.atomic():
                Position.objects.update(party=other)
                connection.check_constraints()
        with self.scoped(self.b):
            self.assertFalse(Stock.objects.exists())
            self.assertFalse(Document.objects.exists())

    def test_exact_decimal_text_in_reports(self):
        from apps.tenant_apps.jewellery.reports import display

        self.assertEqual(
            display(
                [
                    dict(amount="20000.000000000000000", reference="002.000"),
                    dict(accepted="53437.500000000000000", remaining="0E-15"),
                    dict(quantity="93.500000000000000", tag="123.000"),
                    dict(net="0.000001", balance="0.000000000000001"),
                ]
            ),
            "amount 20000 · reference 002.000 / accepted 53437.5 · remaining 0 / "
            "quantity 93.5 · tag 123.000 / net 0.000001 · balance 0.000000000000001",
        )

    def test_JA25_26_27(self):
        from apps.tenant_apps.jewellery import reports
        from apps.tenancy.testing import WorkspaceClient
        from django.urls import reverse

        yesterday = self.today - timedelta(days=1)
        with self.scoped():
            doc = self.metal(200, day=yesterday)
            self.save(
                "fix", unit="gold", side="pay", rate=7500, per=1, basis="fine", qty=50
            )
            self.assertEqual(reports.positions(self.a, yesterday).get().balance, 200)
            self.assertEqual(self.balance("gold"), 150)
            self.assertEqual(reports.overview(self.a)["totals"][1][2], "150")
        client = WorkspaceClient(self.a)
        client.force_login(self.actor)

        def url(name, *args):
            return reverse("jewellery:" + name, args=[self.a.slug, *args])

        home = client.get(url("home"))
        self.assertContains(home, "Jewellery overview")
        self.assertNotContains(home, "Opening position")
        self.assertContains(home, "unit=gold&amp;queue=trade")
        with self.scoped():
            stock = Stock.objects.get()
            gold = Position.objects.get(unit="gold")
            money = Position.objects.get(unit="INR")
        filters = dict(party=self.p, side="pay", unit="INR")

        def targets(**changes):
            rows = client.get(url("find", "target"), {**filters, **changes}).json()
            return [pk for pk, text in rows]

        self.assertEqual(targets(), [money.pk])
        self.assertEqual(targets(day=str(yesterday)), [])
        self.assertEqual(targets(side="receive"), [])
        self.assertEqual(targets(unit="gold"), [gold.pk])
        self.assertEqual(targets(against=money.pk), [])
        dues = client.get(url("register", "dues"), {"unit": "gold", "queue": "trade"})
        self.assertContains(dues, 'name="queue" value="trade"')
        self.assertContains(dues, url("entry", "fix"))
        previous = client.get(url("register", "dues"), {"day": yesterday})
        self.assertNotContains(previous, url("entry", "fix") + "?")
        self.assertNotContains(previous, url("entry", "pay") + "?")
        label = client.get(url("label", stock.pk))
        self.assertContains(label, "<svg")
        self.assertContains(label, stock.code.hex[:12])
        for term in (stock.code.hex, stock.code.hex[:12], str(stock.code)):
            self.assertEqual(
                client.get(url("find", "stock"), {"q": term}).json()[0][0], stock.pk
            )
            self.assertContains(
                client.get(url("register", "stock"), {"q": term}), stock.code.hex[:8]
            )
        stock_url = url("register", "stock")
        headers = {"HX-Request": "true", "HX-Target": "stock-results"}
        result = client.get(stock_url, {"q": stock.code.hex}, headers=headers)
        self.assertEqual(result["X-Rokkad-Fragment"], "stock-results")
        self.assertContains(result, stock.code.hex[:8])
        self.assertNotContains(result, 'id="register-query"')
        self.assertIn("no-store", result["Cache-Control"])
        for override in (
            {"HX-History-Restore-Request": "true"},
            {"HX-Boosted": "true"},
            {"HX-Target": "other"},
        ):
            full = client.get(stock_url, headers=headers | override)
            self.assertNotIn("X-Rokkad-Fragment", full)
            self.assertContains(full, 'id="register-query"')
        statement = client.get(url("register", "statement"))
        self.assertContains(statement, "amount 200 ·")
        self.assertNotContains(statement, ".000000000000000")
        for name in reports.REPORTS:
            with self.subTest(report=name):
                self.assertEqual(client.get(url("register", name)).status_code, 200)
                self.assertEqual(
                    client.get(
                        url("register", name), {"xlsx": 1, "day": yesterday}
                    ).status_code,
                    200,
                )
        action = url("entry", "purchase")
        payload = dict(
            day=self.today,
            party=self.p,
            item1_metal="gold",
            item1_description="Chain",
            item1_amount=250,
            key=str(uuid4()),
        )
        review = client.post(action, payload)
        self.assertEqual(review.status_code, 200, review.content[:200])
        payload["token"] = review.json()["token"]
        first = client.post(action, payload)
        self.assertEqual(first.status_code, 200, first.content[:200])
        self.assertEqual(client.post(action, payload).json(), first.json())
        with self.scoped():
            self.assertEqual(self.balance(), 375250)
        self.grant.enabled = False
        self.grant.save()
        self.assertEqual(client.post(action, payload).status_code, 403)
        self.assertEqual(client.get(url("detail", doc.pk)).status_code, 403)
        self.assertEqual(client.get(url("label", stock.pk)).status_code, 403)


from django.test import TransactionTestCase


from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from django.db import connections
from apps.tenancy.context import workspace_context
from django.contrib.auth import get_user_model
from apps.orgs.models import Company, Membership, Role


class RaceCase(TransactionTestCase):
    def setUp(self):
        super().setUp()

        actor = get_user_model().objects.create_user(
            username="counter-race-" + uuid4().hex
        )
        w = Company.objects.create(
            name="Counter race", owner=actor, creator=actor, schema_name="race"
        )
        Membership.objects.create(
            user=actor, company=w, role=Role.objects.get_or_create(name="Owner")[0]
        )
        enable(w)
        with workspace_context(w.pk):
            p = Party.objects.create(display_name="Seller")
            base = dict(day=timezone.localdate(), party=p.pk)

        self.workspace, self.actor, self.base = w, actor, base

    def assert_one_wins(self, *requests):
        w, actor = self.workspace, self.actor
        gate = Barrier(2)

        def submit(data):
            try:
                with workspace_context(w.pk):
                    gate.wait(timeout=12)
                    record(w, actor, uuid4(), data)
                return 1
            except ValidationError:
                return 0
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sum(pool.map(submit, requests)), 1)


class Concurrency(RaceCase):
    def test_AT02(self):
        w, actor, base = self.workspace, self.actor, self.base
        with workspace_context(w.pk):
            record(
                w,
                actor,
                uuid4(),
                dict(
                    base,
                    kind="purchase",
                    description="Chain",
                    metal="gold",
                    net=10,
                    method="touch",
                    touch=100,
                    unfixed=True,
                ),
            )
            sale = dict(base, kind="sale", stock=Stock.objects.get().pk, amount=200)
        fix = dict(
            base,
            kind="fix",
            side="pay",
            unit="gold",
            qty=8,
            rate=5000,
            basis="fine",
            per=1,
        )
        with workspace_context(w.pk):
            bar = record(
                w,
                actor,
                uuid4(),
                dict(
                    base,
                    kind="purchase",
                    description="Bar",
                    metal="gold",
                    tracking="weight",
                    group="loose",
                    net=2,
                    purity=1000,
                    amount=500,
                ),
            )
            stock_id = Stock.objects.get(origin=bar).pk
        metal_pay = dict(
            base, kind="pay", tenders=[dict(unit="gold", stock=stock_id, qty=2)]
        )
        for requests in [(sale, sale), (fix, fix), (dict(fix, qty=2), metal_pay)]:
            self.assert_one_wins(*requests)
        with workspace_context(w.pk):
            self.assertEqual(Position.objects.get(unit="gold").remaining, 0)
            self.assertEqual(Document.objects.count(), 5)
            self.assertEqual(
                Stock.objects.get(pk=stock_id).available, not Tender.objects.exists()
            )
