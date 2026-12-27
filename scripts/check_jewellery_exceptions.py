"""Additional Phase 1B acceptance scenarios on isolated PostgreSQL fixtures."""

from decimal import Decimal
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.tenant_apps.data_portability.tests.fixtures import PortabilityFixture
from apps.tenant_apps.jewellery.models import (
    Allocation,
    Document,
    Observation,
    Position,
    Stock,
    Tender,
    TradeLine,
)
from apps.tenant_apps.jewellery.reports import report, overview
from apps.tenant_apps.jewellery.services import record
from apps.tenant_apps.jewellery.tests import enable, CounterCase, RaceCase
from apps.tenant_apps.party.models import Party


class Exceptions(CounterCase):
    def setUp(self):
        super().setUp()
        self.enterContext(self.scoped())
        self.day = self.today

    def test_JA13_cross_unit(self):
        self.save(
            "purchase",
            description="Silver chain",
            metal="silver",
            net=20,
            method="touch",
            touch=80,
            unfixed=True,
        )
        bar = self.save(
            "purchase",
            description="Gold",
            metal="gold",
            tracking="weight",
            group="loose",
            net=5,
            purity=995,
            amount=500,
            tenders=[dict(unit="INR", qty=500)],
        )
        stock = Stock.objects.get(origin=bar)
        for tender in [
            dict(unit="INR", qty=500),
            dict(unit="gold", qty=5, stock=stock.pk),
            dict(unit="silver", qty=5, stock=stock.pk),
        ]:
            with self.assertRaises(ValidationError):
                self.save("pay", tenders=[tender])
        stock.refresh_from_db()
        self.assertTrue(stock.available)
        self.assertEqual(Position.objects.get(unit="silver").remaining, 16)
        self.assertEqual(Tender.objects.count(), 1)

    def test_JA14_cross_party(self):
        other = Party.objects.create(display_name="Other supplier")
        self.save("pay", tenders=[dict(unit="INR", qty=500, advance=True)])
        advance = Position.objects.get()
        self.save(
            "purchase", party=other.pk, description="Ring", metal="gold", amount=400
        )
        bill = Position.objects.get(party=other)
        for party in (self.party, other):
            with self.assertRaises(ValidationError):
                self.save(
                    "offset", party=party.pk, credit=advance.pk, target=bill.pk, qty=400
                )
        with self.assertRaises(ValidationError):
            self.save("pay", party=other.pk, tenders=[dict(unit="INR", qty=500)])
        self.assertFalse(Allocation.objects.exists())
        self.save(
            "pay", party=other.pk, tenders=[dict(unit="INR", qty=500, excess=True)]
        )
        self.assertEqual(
            Position.objects.get(nature="advance", party=other).remaining, 100
        )
        advance.refresh_from_db()
        self.assertEqual(advance.remaining, 500)

    def test_JA17_refund(self):
        self.save(
            "purchase",
            description="Bangles",
            tracking="lot",
            pieces=5,
            metal="gold",
            amount=40000,
        )
        sale = self.save(
            "sale",
            stock=Stock.objects.get().pk,
            amount=50000,
            tenders=[dict(unit="INR", qty=50000)],
        )
        line = TradeLine.objects.get(document=sale)
        position = Position.objects.get(line=line)
        self.save(
            "return",
            source=sale.pk,
            stock=line.stock_id,
            line=line.pk,
            pieces=2,
            consideration={str(position.pk): 20000},
        )
        credit = Position.objects.get(nature="credit")
        self.assertEqual(Tender.objects.get().value, 50000)
        payment = self.save(
            "pay", tenders=[dict(unit="INR", qty=20000, target=credit.pk)]
        )
        credit.refresh_from_db()
        self.assertEqual(credit.remaining, 0)
        self.assertEqual(
            Allocation.objects.get(document=payment).position_id, credit.pk
        )
        self.assertEqual(Tender.objects.get(document=payment).value, 20000)
        self.assertEqual(
            Position.objects.get(document__kind="purchase").remaining, 40000
        )

    def test_JA18_grade_and_excess(self):
        old = dict(
            description="Old chain",
            gross=10,
            deduction=".5",
            purity=750,
            method="grade",
            grade=750,
            basis="grade",
            rate=5625,
            per=1,
        )
        direct = self.save(
            "purchase", metal="gold", group="old", tracking="weight", **old
        )
        self.assertEqual(Stock.objects.get(origin=direct).fine, Decimal("7.125"))
        self.assertEqual(
            Position.objects.get(document=direct).remaining, Decimal("53437.50")
        )
        ring = self.save("purchase", description="Ring", metal="gold", amount=35000)
        sale = self.save(
            "sale", stock=Stock.objects.get(origin=ring).pk, amount=50000, exchange=old
        )
        purchase = Document.objects.get(source=sale, kind="purchase")
        self.assertEqual(
            Position.objects.get(document=purchase).remaining, Decimal("3437.50")
        )
        self.assertEqual(Position.objects.get(document=sale).remaining, 0)
        self.assertEqual(Stock.objects.filter(group="old", owner="ours").count(), 2)
        self.assertFalse(Tender.objects.exists())
        self.assertEqual(report(self.a, "old", self.day, {})[0].count(), 2)

    def test_JA20_unexpected(self):
        count = self.save("count")
        self.save(
            "observe",
            source=count.pk,
            unexpected=True,
            metal="silver",
            description="Loose silver",
            tracking="weight",
            net="10.25",
            place="Box",
            group="loose",
        )
        observation = Observation.objects.get()
        self.assertFalse(Stock.objects.exists())
        self.assertEqual(overview(self.a)["differences"], 1)
        self.save(
            "resolve", source=count.pk, observation=observation.pk, resolution="adjust"
        )
        self.assertEqual(Stock.objects.get().net, Decimal("10.25"))
        self.assertEqual(overview(self.a)["differences"], 0)
        self.assertFalse(Position.objects.exists())

    def test_JA22_opening_and_receipt(self):
        common = dict(
            kind="stock",
            metal="gold",
            owner="ours",
            verified="yes",
            party_code=self.party.party_code,
        )
        self.save(
            "cutover",
            rows=[
                dict(
                    common,
                    source="1",
                    description="Ring",
                    custody="here",
                    tracking="article",
                ),
                dict(
                    common,
                    source="2",
                    description="Lot",
                    custody="away",
                    tracking="lot",
                    pieces=4,
                ),
                dict(
                    common,
                    source="3",
                    description="Bar",
                    custody="awaiting",
                    tracking="weight",
                    net=10,
                ),
            ],
        )
        lot = Stock.objects.get(tracking="lot")
        self.assertFalse(lot.available)
        self.assertIsNone(lot.fine)
        bar = Stock.objects.get(tracking="weight")
        self.assertFalse(bar.available)
        self.save("handover", source=bar.pending_id, stock=bar.pk)
        bar.refresh_from_db()
        self.assertTrue(bar.available)
        self.assertFalse(Position.objects.exists())
        self.assertFalse(Tender.objects.exists())
        self.assertEqual(Stock.objects.count(), 3)

    def test_J04_J08_custody_dates(self):
        from datetime import timedelta

        first = self.day - timedelta(days=3)
        middle = self.day - timedelta(days=2)
        later = self.day - timedelta(days=1)
        for owner in ("ours", "other", "unknown"):
            pending = self.save(
                "unbilled",
                side="pay",
                day=first,
                description=owner,
                metal="gold",
                owner=owner,
            )
            item = Stock.objects.get(origin=pending)
            self.assertEqual(item.owner, owner)
            self.assertTrue(item.here)
            self.assertFalse(item.available)
            self.save("bill", day=middle, source=pending.pk, stock=item.pk, amount=100)
            self.save("sale", day=later, stock=item.pk, amount=200, physical=self.day)
        for day, pay, receive, pending in [
            (first, "0", "0", 3),
            (middle, "300", "0", 0),
            (later, "300", "600", 3),
            (self.day, "300", "600", 0),
        ]:
            summary = report(self.a, "statement", day, {})[-1]["totals"]
            self.assertEqual(summary[0][1:3], (receive, pay))
            self.assertEqual(report(self.a, "pending", day, {})[0].count(), pending)
        self.assertEqual(Stock.objects.count(), 3)
        self.assertFalse(Stock.objects.filter(here=True).exists())
        self.assertFalse(Tender.objects.exists())

    def test_J20_J88_unknown(self):
        self.save(
            "cutover",
            rows=[
                dict(
                    source="A",
                    kind="stock",
                    tracking="lot",
                    pieces=3,
                    owner="ours",
                    custody="here",
                    description="Unknown",
                    metal="gold",
                    verified="yes",
                ),
                dict(
                    source="B",
                    kind="detail",
                    party_code=self.party.party_code,
                    reference="Prior",
                    side="receive",
                    unit="silver",
                    outstanding=2,
                ),
            ],
        )
        item = Stock.objects.get()
        self.assertIsNone(item.net)
        self.assertIsNone(item.purity)
        self.assertIsNone(item.fine)
        self.assertEqual(overview(self.a)["groups"].get()["unknown"], 1)
        self.assertNotIn("date", Document.objects.get(kind="detail").evidence)
        self.assertIsNone(Position.objects.get().due)
        with self.assertRaises(ValidationError):
            self.save(
                "sale", stock=item.pk, pieces=1, method="touch", touch=93, unfixed=True
            )
        self.save("sale", stock=item.pk, pieces=1, amount=500)
        item.refresh_from_db()
        self.assertEqual(item.pieces, 2)
        self.assertIsNone(item.net)
        self.assertIsNone(TradeLine.objects.get().measurement["purity"])

    def test_J58_grade_conversion(self):
        for grade in (916, 999):
            item = self.save("purchase", description="Ring", metal="gold", amount=50000)
            bill = self.save(
                "sale", stock=Stock.objects.get(origin=item).pk, amount=90000
            )
            target = Position.objects.get(document=bill)
            fine = Decimal(grade) / 100
            self.save(
                "receive",
                tenders=[
                    dict(
                        unit="gold",
                        description="Bar",
                        net=10,
                        purity=grade,
                        qty=fine,
                        basis="convert",
                        grade=grade,
                        rate=75000,
                        per=10,
                        target=target.pk,
                    )
                ],
            )
            target.refresh_from_db()
            self.assertEqual(target.remaining, 15000)
            self.assertEqual(
                Allocation.objects.get(position=target).tender.accepted, fine
            )
        self.assertFalse(Tender.objects.filter(unit="INR").exists())

    def test_J70_J71_prior_sale(self):
        item = self.save(
            "purchase", description="Chain", metal="gold", net=10, amount=1000
        )
        stock = Stock.objects.get(origin=item)
        sale = self.save(
            "sale",
            stock=stock.pk,
            method="touch",
            touch=93,
            rate=7500,
            basis="fine",
            per=1,
        )
        position = Position.objects.get(document=sale)
        original = position.line.terms
        old = dict(
            source=sale.pk,
            stock=stock.pk,
            line=position.line_id,
            consideration={str(position.pk): 69750},
        )
        self.save("return", **old)
        resale = self.save(
            "sale",
            stock=stock.pk,
            method="touch",
            touch=93,
            rate=8000,
            basis="fine",
            per=1,
        )
        with self.assertRaises(ValidationError):
            self.save("return", **old)
        position.refresh_from_db()
        self.assertEqual(position.line.terms, original)
        self.assertEqual(position.original, 69750)
        self.assertEqual(position.remaining, 0)
        self.assertEqual(Position.objects.get(document=resale).remaining, 74400)
        self.assertFalse(Tender.objects.exists())

    def test_J12_26_30_52_optional_fields(self):
        from apps.tenant_apps.rates.models import RateSource, Rate
        from apps.tenant_apps.jewellery.slips import issue

        purchase = self.buy(net=10, purity=916, method="touch", unfixed=True)
        stock = Stock.objects.get()
        self.assertEqual((stock.category, stock.place, stock.tag), ("", "", ""))
        self.assertTrue(stock.available)
        bought = TradeLine.objects.get()
        self.assertEqual(bought.unfixed, Decimal("9.16"))
        self.assertTrue(bought.terms["touch_from_fineness"])
        saved = issue(self.a, self.actor, purchase.pk).issued
        self.save(
            "sale",
            stock=stock.pk,
            method="touch",
            touch="93.5",
            rate=7500,
            basis="fine",
            per=1,
        )
        source = RateSource.objects.create(name="Reference", location="Local")
        for rate in (7000, 7500):
            Rate.objects.create(
                rate_source=source, buying_rate=rate, selling_rate=rate + 50
            )
            indication = report(self.a, "exposure", self.day, {})[-1]["indications"][0]
            self.assertEqual(Decimal(indication[-1]), -Decimal("9.16") * rate)
            self.assertEqual(self.balance(side="receive"), 70125)
            self.assertEqual(self.balance("gold"), Decimal("9.16"))
            self.assertEqual(issue(self.a, self.actor, purchase.pk).issued, saved)
        with self.assertRaises(ValidationError):
            self.save("correct", stock=stock.pk, source=purchase.pk, purity=999)
        bought.refresh_from_db()
        self.assertEqual(bought.measurement["purity"], "916")

    def test_J18_54_62_64_multi_tender(self):
        from apps.tenant_apps.jewellery.models import StockChange
        from apps.tenant_apps.jewellery.slips import submit, issue
        from datetime import timedelta

        earlier = self.day - timedelta(days=2)
        newest = self.buy(
            reference="New",
            amount=700,
            net=10,
            method="touch",
            touch=100,
            unfixed=True,
            charges=[dict(label="stone", basis="fixed", rate=700)],
        )
        older = self.buy(
            day=earlier,
            reference="First",
            amount=300,
            net=5,
            method="touch",
            touch=100,
            unfixed=True,
            charges=[dict(label="stone", basis="fixed", rate=300)],
        )
        bar = self.buy(
            tracking="weight",
            group="loose",
            net=8,
            purity=1000,
            amount=1,
            tenders=[dict(unit="INR", qty=1)],
        )
        metal = Stock.objects.get(origin=bar)
        pos = lambda doc: Position.objects.get(document=doc, unit="gold")
        data = dict(
            kind="pay",
            party=self.p,
            day=self.day,
            reference="Supplier",
            tenders=[
                dict(unit="INR", qty=400, payment_method="Bank"),
                dict(
                    unit="gold",
                    qty=8,
                    stock=metal.pk,
                    allocations={str(pos(older).pk): 2, str(pos(newest).pk): 6},
                    payment_method="Counter",
                ),
            ],
        )
        key = uuid4()
        preview = submit(self.a, self.actor, key, data)
        for text in ("Bank", "Counter", "First", "New"):
            self.assertIn(text, str(preview["rows"]))
        doc = submit(self.a, self.actor, key, data, preview["token"])
        self.assertEqual(submit(self.a, self.actor, key, data, preview["token"]), doc)
        self.assertEqual((pos(older).remaining, pos(newest).remaining), (3, 4))
        self.assertEqual(Position.objects.get(document=older, unit="INR").remaining, 0)
        self.assertEqual(
            Position.objects.get(document=newest, unit="INR").remaining, 600
        )
        self.assertEqual(Allocation.objects.filter(document=doc).count(), 4)
        self.assertEqual(StockChange.objects.filter(action="metal paid").count(), 1)
        t = Tender.objects.get(document=doc, unit="INR")
        correction = self.save(
            "correct", source=doc.pk, tender=t.pk, payment_method="Bank T42"
        )
        self.assertEqual(correction.evidence["before"]["method"], "Bank")
        self.assertEqual(Tender.objects.get(pk=t.pk).method, "Bank T42")
        self.assertEqual(self.balance(), 600)
        issue(self.a, self.actor, doc.pk)
        with self.assertRaises(ValidationError):
            self.save("correct", source=doc.pk, tender=t.pk, payment_method="T43")
        self.assertEqual(StockChange.objects.filter(action="metal paid").count(), 1)

    def test_J72_75_return_and_exchange(self):
        from apps.tenant_apps.jewellery.slips import submit

        buy = self.buy(
            net=100, tracking="lot", pieces=10, method="touch", touch=100, unfixed=True
        )
        line = TradeLine.objects.get()
        fixed = self.save(
            "fix", side="pay", unit="gold", qty=50, basis="fine", per=1, rate=7500
        )
        self.save("pay", tenders=[dict(unit="INR", qty=350000)])
        rupees = Position.objects.get(document=fixed)
        gold = Position.objects.get(document=buy)
        data = dict(
            kind="return",
            day=self.day,
            source=buy.pk,
            stock=line.stock_id,
            line=line.pk,
            pieces=2,
            net=20,
            consideration={str(rupees.pk): 75000, str(gold.pk): 10},
        )
        key = uuid4()
        preview = submit(self.a, self.actor, key, data)
        self.assertIn("50000", str(preview["rows"]))
        doc = submit(self.a, self.actor, key, data, preview["token"])
        self.assertEqual(len(doc.evidence["components"]), 2)
        self.assertEqual(self.balance("gold"), 40)
        self.assertEqual(self.balance("INR", "receive", "credit"), 50000)
        self.assertEqual(Tender.objects.count(), 1)
        summary = report(self.a, "purchases", self.day, {})[-1]
        self.assertEqual(summary["returns"][0]["pieces"], 2)
        self.assertEqual(
            summary["return_value"][:2],
            [("INR", "25000", "50000"), ("gold", "10", "0")],
        )
        old = dict(
            description="Old",
            gross=10,
            deduction=".5",
            purity=750,
            touch=75,
            method="touch",
            rate=7500,
            per=1,
            basis="fine",
        )
        with self.assertRaises(ValidationError):
            self.buy(group="old", tracking="weight", **dict(old, touch=50))
        ring = self.buy()
        self.save(
            "sale",
            stock=Stock.objects.get(origin=ring).pk,
            amount=80000,
            exchange=old,
            tenders=[dict(unit="INR", qty="26562.50")],
        )
        item = report(self.a, "old", self.day, {})[0].get()
        self.assertEqual(
            (
                item.stock.net,
                item.stock.fine,
                item.money,
                item.money_received,
                item.sale_due,
            ),
            (
                Decimal("9.5"),
                Decimal("7.125"),
                Decimal("53437.50"),
                Decimal("26562.50"),
                0,
            ),
        )

    def test_J80_89_90_91_92_opening_roundtrip(self):
        from apps.tenant_apps.jewellery.opening import excel, read
        from apps.tenant_apps.jewellery.slips import submit

        values = [
            dict(
                source="Stock",
                kind="stock",
                description="Lot",
                owner="ours",
                custody="here",
                tracking="lot",
                pieces=3,
                net=12,
                metal="gold",
                verified="yes",
            )
        ]
        for unit, outstanding, original in (
            ("INR", 200000, 210000),
            ("gold", 150, 160),
        ):
            values.append(
                dict(
                    source=unit,
                    kind="detail",
                    reference="Invoice-11",
                    unit=unit,
                    original=original,
                    outstanding=outstanding,
                    party_code=self.party.party_code,
                    side="pay",
                )
            )
        columns = sorted(set().union(*values), reverse=True)
        rows = read(
            excel(
                "Opening", columns, [[r.get(c) for c in columns] for r in values]
            ).content
        )
        with self.assertRaises(ValidationError):
            self.save("cutover", rows=[dict(rows[0], verified="no")])
        with self.assertRaises(ValidationError):
            self.save(
                "cutover",
                rows=rows + [dict(rows[1], source="repeated", reference="invoice-11")],
            )
        key = uuid4()
        data = dict(kind="cutover", day=self.day, rows=rows)
        preview = submit(self.a, self.actor, key, data)
        self.assertFalse(Stock.objects.exists())
        for label in ("pieces", "200000", "150", "net"):
            self.assertIn(label, str(preview["rows"]))
        batch = submit(self.a, self.actor, key, data, preview["token"])
        self.assertEqual(batch, submit(self.a, self.actor, key, data, preview["token"]))
        with self.assertRaises(ValidationError):
            self.buy(reference="invoice-11")
        item = Stock.objects.get()
        self.save("correct", stock=item.pk, source=item.origin_id, pieces=4, net=16)
        item.refresh_from_db()
        self.assertEqual((item.pieces, item.net), (4, 16))
        p = Position.objects.get(unit="gold")
        with self.assertRaises(ValidationError):
            self.save("correct", source=p.document_id, position=p.pk, qty=170)
        self.save("correct", source=p.document_id, position=p.pk, qty=145)
        self.assertEqual(
            report(self.a, "opening", self.day, {})[-1]["totals"][1][2], "145"
        )
        self.assertEqual(batch.evidence["rows"], rows)
        self.save("sale", stock=item.pk, pieces=1, net=3, amount=100)
        opening = report(self.a, "opening", self.day, {})[-1]["physical"][0]
        self.assertEqual((opening["pieces"], opening["grams"]), (4, 16))
        with self.assertRaises(ValidationError):
            self.save("correct", source=item.origin_id, stock=item.pk, net=11)
        with self.assertRaises(ValidationError):
            self.save("cutover", rows=rows)

    def test_JA26_27_mixed_registers(self):
        from datetime import timedelta
        from io import BytesIO
        from openpyxl import load_workbook
        from apps.tenant_apps.jewellery.reports import (
            REPORTS,
            prepare,
            workbook,
            positions,
            totals,
        )

        first = self.day - timedelta(days=80)
        another = Party.objects.create(display_name="Second counterparty")
        opening = []
        for custody, owner, grams in [
            ("here", "ours", 800),
            ("outward", "ours", 200),
            ("inward", "other", 150),
        ]:
            opening.append(
                dict(
                    kind="stock",
                    tracking="weight",
                    metal="gold",
                    description="Opening lot",
                    verified="yes",
                    custody=custody,
                    owner=owner,
                    net=grams,
                    source=custody,
                    party_code=self.party.party_code,
                )
            )
        self.save("cutover", day=first, rows=opening)
        self.assertEqual(
            sum(g["grams"] for g in overview(self.a)["groups"] if g["owner"] == "ours"),
            1000,
        )
        self.assertEqual(
            sum(g["grams"] for g in overview(self.a)["groups"] if g["here"]), 950
        )
        self.assertEqual(
            sum(g["available"] or 0 for g in overview(self.a)["groups"]), 800
        )
        for i, metal in enumerate(["gold", "silver"]):
            buyer = [self.p, another.pk][i]
            lot = self.buy(
                party=buyer,
                day=first,
                net=10,
                metal=metal,
                method="touch",
                touch=100,
                unfixed=True,
            )
            self.save(
                "sale",
                party=buyer,
                day=first,
                stock=Stock.objects.get(origin=lot).pk,
                method="touch",
                touch=93,
                unfixed=True,
            )
        for n in (0, 1, 30, 31, 60, 61):
            self.buy(amount=100, day=first, due=self.day - timedelta(days=n))
        self.save("fix", unit="gold", side="pay", rate=7500, per=1, basis="fine", qty=2)
        self.save("pay", tenders=[dict(unit="INR", qty=50)])
        self.save("receive", tenders=[dict(unit="INR", qty=300, advance=True)])
        self.save("unbilled", side="pay", metal="silver", description="Pending")
        lot = self.buy(amount=1000, tracking="lot", pieces=2)
        sale = self.save(
            "sale",
            stock=Stock.objects.get(origin=lot).pk,
            amount=2500,
            tenders=[dict(unit="INR", qty=1000)],
        )
        line = TradeLine.objects.get(document=sale)
        self.save(
            "return",
            source=sale.pk,
            line=line.pk,
            stock=line.stock_id,
            pieces=1,
            consideration={str(Position.objects.get(document=sale).pk): 1800},
        )
        self.save("count")
        self.save(
            "purchase",
            description="Old",
            tracking="weight",
            metal="gold",
            group="old",
            gross=10,
            deduction=".5",
            purity=750,
            method="touch",
            rate=7500,
            basis="fine",
            per=1,
        )
        daily = overview(self.a)
        self.assertEqual(
            daily["totals"],
            [
                ("INR", "0", "69987.5", "-69987.5"),
                ("gold", "9.3", "8", "1.3"),
                ("silver", "9.3", "10", "-0.7"),
            ],
        )
        self.assertEqual(daily["credits"], 2)
        self.assertEqual(daily["overdue"], 5)
        self.assertEqual(
            report(self.a, "dues", self.day, {"queue": "overdue"})[0].count(), 5
        )
        self.assertEqual(report(self.a, "pay", self.day, {})[-1]["unknown_bills"], 1)
        buckets = report(self.a, "dues", self.day, {})[-1]["ageing"]
        self.assertEqual(
            {
                b["bucket"]: b["count"]
                for b in buckets
                if b["unit"] == "INR" and b["bucket"] != "Unknown"
            },
            {"Current": 1, "1–30": 2, "31–60": 2, "61+": 1},
        )
        self.assertEqual(
            report(self.a, "pending", self.day, {})[0].count(),
            sum(p["n"] for p in daily["pending"]),
        )
        for name in REPORTS:
            with self.subTest(register=name):
                prepared = prepare(self.a, name, {})
                day, qs, headers, cells, summary = prepared
                self.assertTrue(qs.exists(), name)
                if name in ("stock", "custody", "movements"):
                    self.assertEqual(summary["physical"], list(daily["groups"]))
                if name in ("statement", "dues"):
                    self.assertEqual(summary["totals"], daily["totals"])
                    self.assertEqual(summary["credits"][0][2], "600")
                book = load_workbook(
                    BytesIO(workbook(name, prepared).content), read_only=True
                )
                try:
                    exported = list(book[name].values)
                    self.assertEqual(exported[0], tuple(headers))
                    self.assertEqual(len(exported), qs.count() + 1)
                    for expected, actual in zip(qs, exported[1:], strict=True):
                        self.assertEqual(tuple(map(str, cells(expected)[1])), actual)
                    self.assertIn("Summary", book.sheetnames)
                finally:
                    book.close()
                self.assertFalse(
                    report(self.a, name, self.day, {"q": "Never-matches-000"})[
                        0
                    ].exists()
                )
        for day in (first, self.day - timedelta(days=1), self.day):
            live = positions(self.a, day)
            for pos in live:
                used = sum(
                    Allocation.objects.filter(
                        position=pos, document__day__lte=day
                    ).values_list("amount", flat=True)
                )
                self.assertEqual(pos.original - used, pos.balance)
            self.assertEqual(
                totals(live.filter(nature="trade")),
                report(self.a, "statement", day, {})[-1]["totals"],
            )
        self.assertEqual(
            report(self.a, "statement", self.day, {"start": str(self.day)})[-1][
                "brought"
            ][0][2],
            "600",
        )

    def test_AT01_report_worker_checks(self):
        from django.test import override_settings
        from django.core.exceptions import PermissionDenied
        from apps.tenant_apps.data_portability.simple_business_jobs import (
            queue_workbook,
            process_workbook_pass,
        )

        with override_settings(SIMPLE_BUSINESS_EXCHANGE_ENABLED=True):

            def queue(name):
                return queue_workbook(
                    workspace_id=self.a.pk,
                    actor=self.actor,
                    operation="EXPORT",
                    jewellery_report=name,
                )

            with self.assertRaises(PermissionDenied):
                queue("unknown")
            self.buy()
            job = queue("purchases")
            self.grant.enabled = False
            self.grant.save()
            self.assertTrue(process_workbook_pass(workspace_id=self.a.pk))
            job.refresh_from_db()
            self.assertEqual(job.status, "FAILED")
            self.assertFalse(job.workbook)


class ForeignWorkspace(PortabilityFixture):
    def test_AT01_forged_requests(self):
        from apps.tenancy.testing import WorkspaceClient
        from django.urls import reverse
        from django.core.exceptions import PermissionDenied

        enable(self.b)
        enable(self.a)
        self.day = timezone.localdate()
        with self.scoped():
            party = Party.objects.create(display_name="Origin")
            doc = record(
                self.a,
                self.actor,
                uuid4(),
                dict(
                    kind="purchase",
                    day=self.day,
                    party=party.pk,
                    description="Private ring",
                    metal="gold",
                    amount=100,
                ),
            )
            item = Stock.objects.get()
        with self.scoped(self.b):
            party = Party.objects.create(display_name="Second workspace")
            with self.assertRaises(PermissionDenied):
                record(self.a, self.actor, uuid4(), {})
            client = WorkspaceClient(self.b)
            client.force_login(self.actor)

            def url(kind, *args):
                return reverse("jewellery:" + kind, args=[self.b.slug, *args])

            self.assertEqual(client.get(url("detail", doc.pk)).status_code, 404)
            self.assertEqual(client.post(url("detail", doc.pk)).status_code, 404)
            self.assertEqual(client.get(url("label", item.pk)).status_code, 404)
            self.assertEqual(
                client.get(url("find", "stock"), {"q": item.code.hex}).json(), []
            )
            self.assertEqual(
                client.post(
                    url("entry", "sale"),
                    dict(
                        key=str(uuid4()),
                        day=self.day,
                        party=party.pk,
                        item1_stock=item.pk,
                        item1_amount=500,
                    ),
                ).status_code,
                400,
            )
            self.assertFalse(Document.objects.exists())
        with self.scoped():
            doc.refresh_from_db()
            item.refresh_from_db()
        self.assertIsNone(doc.issued)
        self.assertTrue(item.available)


class SharedPools(RaceCase):
    def test_AT02_partial_pools(self):
        from apps.tenancy.context import workspace_context

        w, actor, base = self.workspace, self.actor, self.base
        for mode in ("lot", "weight"):
            with workspace_context(w.pk):
                extra = (
                    dict(pieces=10)
                    if mode == "lot"
                    else dict(group="loose", purity=1000)
                )
                buy = record(
                    w,
                    actor,
                    uuid4(),
                    dict(
                        base,
                        kind="purchase",
                        description="Measured pool",
                        tracking=mode,
                        metal="gold",
                        net=100,
                        method="touch",
                        touch=100,
                        unfixed=True,
                        **extra,
                    ),
                )
                stock = Stock.objects.get(origin=buy)
                if mode == "lot":
                    action = dict(
                        base, kind="sale", stock=stock.pk, amount=500, pieces=6, net=61
                    )
                else:
                    action = dict(
                        base,
                        kind="pay",
                        tenders=[
                            dict(
                                unit="gold",
                                qty=61,
                                net=61,
                                stock=stock.pk,
                                target=Position.objects.get(document=buy).pk,
                            )
                        ],
                    )
            self.assert_one_wins(action, action)
            with workspace_context(w.pk):
                stock.refresh_from_db()
                self.assertEqual(stock.net, 39)
                self.assertEqual(stock.pieces, 4 if mode == "lot" else None)
                self.assertEqual(Stock.objects.get(parent=stock).net, 61)
                self.assertEqual(
                    Position.objects.get(document=buy).remaining,
                    100 if mode == "lot" else 39,
                )
                self.assertEqual(Tender.objects.count(), 0 if mode == "lot" else 1)
