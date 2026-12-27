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
from apps.tenant_apps.jewellery.tests import enable
from apps.tenant_apps.party.models import Party


class Exceptions(PortabilityFixture):
    def setUp(self):
        super().setUp()
        enable(self.a)
        self.enterContext(self.scoped())
        self.day = timezone.localdate()
        self.party = Party.objects.create(display_name="Local party")

    def post(self, kind, **values):
        data = dict(day=self.day, party=self.party.pk, kind=kind)
        data.update(values)
        return record(self.a, self.actor, uuid4(), data)

    def test_JA13_cross_unit(self):
        self.post(
            "purchase",
            description="Silver chain",
            metal="silver",
            net=20,
            method="touch",
            touch=80,
            unfixed=True,
        )
        bar = self.post(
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
                self.post("pay", tenders=[tender])
        stock.refresh_from_db()
        self.assertTrue(stock.available)
        self.assertEqual(Position.objects.get(unit="silver").remaining, 16)
        self.assertEqual(Tender.objects.count(), 1)

    def test_JA14_cross_party(self):
        other = Party.objects.create(display_name="Other supplier")
        self.post("pay", tenders=[dict(unit="INR", qty=500, advance=True)])
        advance = Position.objects.get()
        self.post(
            "purchase", party=other.pk, description="Ring", metal="gold", amount=400
        )
        bill = Position.objects.get(party=other)
        for party in (self.party, other):
            with self.assertRaises(ValidationError):
                self.post(
                    "offset", party=party.pk, credit=advance.pk, target=bill.pk, qty=400
                )
        with self.assertRaises(ValidationError):
            self.post("pay", party=other.pk, tenders=[dict(unit="INR", qty=500)])
        self.assertFalse(Allocation.objects.exists())
        self.post(
            "pay", party=other.pk, tenders=[dict(unit="INR", qty=500, excess=True)]
        )
        self.assertEqual(
            Position.objects.get(nature="advance", party=other).remaining, 100
        )
        advance.refresh_from_db()
        self.assertEqual(advance.remaining, 500)

    def test_JA17_refund(self):
        self.post(
            "purchase",
            description="Bangles",
            tracking="lot",
            pieces=5,
            metal="gold",
            amount=40000,
        )
        sale = self.post(
            "sale",
            stock=Stock.objects.get().pk,
            amount=50000,
            tenders=[dict(unit="INR", qty=50000)],
        )
        line = TradeLine.objects.get(document=sale)
        position = Position.objects.get(line=line)
        self.post(
            "return",
            source=sale.pk,
            stock=line.stock_id,
            line=line.pk,
            pieces=2,
            consideration={str(position.pk): 20000},
        )
        credit = Position.objects.get(nature="credit")
        self.assertEqual(Tender.objects.get().value, 50000)
        payment = self.post(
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
        direct = self.post(
            "purchase", metal="gold", group="old", tracking="weight", **old
        )
        self.assertEqual(Stock.objects.get(origin=direct).fine, Decimal("7.125"))
        self.assertEqual(
            Position.objects.get(document=direct).remaining, Decimal("53437.50")
        )
        ring = self.post("purchase", description="Ring", metal="gold", amount=35000)
        sale = self.post(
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
        count = self.post("count")
        self.post(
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
        self.post(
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
        self.post(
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
        self.post("handover", source=bar.pending_id, stock=bar.pk)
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
            pending = self.post(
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
            self.post("bill", day=middle, source=pending.pk, stock=item.pk, amount=100)
            self.post("sale", day=later, stock=item.pk, amount=200, physical=self.day)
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
        self.post(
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
            self.post(
                "sale", stock=item.pk, pieces=1, method="touch", touch=93, unfixed=True
            )
        self.post("sale", stock=item.pk, pieces=1, amount=500)
        item.refresh_from_db()
        self.assertEqual(item.pieces, 2)
        self.assertIsNone(item.net)
        self.assertIsNone(TradeLine.objects.get().measurement["purity"])

    def test_J58_grade_conversion(self):
        for grade in (916, 999):
            item = self.post("purchase", description="Ring", metal="gold", amount=50000)
            bill = self.post(
                "sale", stock=Stock.objects.get(origin=item).pk, amount=90000
            )
            target = Position.objects.get(document=bill)
            fine = Decimal(grade) / 100
            self.post(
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
        item = self.post(
            "purchase", description="Chain", metal="gold", net=10, amount=1000
        )
        stock = Stock.objects.get(origin=item)
        sale = self.post(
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
        self.post("return", **old)
        resale = self.post(
            "sale",
            stock=stock.pk,
            method="touch",
            touch=93,
            rate=8000,
            basis="fine",
            per=1,
        )
        with self.assertRaises(ValidationError):
            self.post("return", **old)
        position.refresh_from_db()
        self.assertEqual(position.line.terms, original)
        self.assertEqual(position.original, 69750)
        self.assertEqual(position.remaining, 0)
        self.assertEqual(Position.objects.get(document=resale).remaining, 74400)
        self.assertFalse(Tender.objects.exists())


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


from django.test import TransactionTestCase


class SharedPools(TransactionTestCase):
    def test_AT02_partial_pools(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from django.contrib.auth import get_user_model
        from django.db import connections
        from apps.orgs.models import Company, Membership, Role
        from apps.tenancy.context import workspace_context

        actor = get_user_model().objects.create_user(
            username="shared-pool-" + uuid4().hex
        )
        w = Company.objects.create(
            name="Shared pool", owner=actor, creator=actor, schema_name="sharedpool"
        )
        Membership.objects.create(
            user=actor, company=w, role=Role.objects.get_or_create(name="Owner")[0]
        )
        enable(w)
        with workspace_context(w.pk):
            party = Party.objects.create(display_name="Supplier")
            base = dict(day=timezone.localdate(), party=party.pk)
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
            gate = Barrier(2)

            errors = []

            def attempt(_):
                try:
                    with workspace_context(w.pk):
                        gate.wait(timeout=12)
                        record(w, actor, uuid4(), action)
                    return 1
                except ValidationError as exc:
                    errors.append(exc.messages)
                    return 0
                finally:
                    connections.close_all()

            with ThreadPoolExecutor(max_workers=2) as pool:
                self.assertEqual(sum(pool.map(attempt, range(2))), 1, (mode, errors))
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
