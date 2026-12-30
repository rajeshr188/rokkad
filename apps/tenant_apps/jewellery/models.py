"""Current stock and open components, with the dated evidence behind each."""

import uuid
from django.conf import settings
from django.db import models as m
from django.db.models import Q, F
from apps.tenancy.models import WorkspaceOwnedModel


def link(target, optional=False):
    return m.ForeignKey(target, on_delete=m.PROTECT, null=optional, related_name="+")


def quantity(optional=False):
    return m.DecimalField(max_digits=32, decimal_places=15, null=optional)


class Document(WorkspaceOwnedModel):
    key = m.UUIDField(default=uuid.uuid4)
    fingerprint = m.CharField(max_length=64, blank=True)
    actor = link(settings.AUTH_USER_MODEL)
    recorded = m.DateTimeField(auto_now_add=True)
    kind = m.CharField(max_length=24)
    day = m.DateField()
    party = link("party.Party", True)
    name = m.CharField(max_length=255, blank=True)
    side = m.CharField(max_length=8, blank=True)
    reference = m.CharField(max_length=100, blank=True)
    due = m.DateField(null=True)
    source = link("self", True)
    evidence = m.JSONField(default=dict)
    issued = m.JSONField(null=True)

    class Meta:
        constraints = [
            m.UniqueConstraint(fields=["workspace", "key"], name="j_doc_key"),
            m.UniqueConstraint(
                fields=["workspace"], condition=Q(kind="cutover"), name="j_cutover"
            ),
            m.UniqueConstraint(
                fields=["workspace", "party", "side", "reference"],
                condition=Q(kind__in=["purchase", "sale", "bill", "detail"])
                & ~Q(reference=""),
                name="j_bill_once",
            ),
        ]
        indexes = [
            m.Index(fields=["workspace", "kind", "day"]),
            m.Index(fields=["workspace", "party", "day"]),
        ]

    def __str__(self):
        return f"{self.kind.replace('_', ' ').title()} {self.reference or self.key.hex[:10]}"


class Stock(WorkspaceOwnedModel):
    code = m.UUIDField(default=uuid.uuid4)
    parent = link("self", True)
    origin = link(Document)
    pending = link(Document, True)
    day = m.DateField()
    version = m.PositiveIntegerField(default=0)
    description = m.CharField(max_length=180)
    category = m.CharField(max_length=80, blank=True)
    tag = m.CharField(max_length=80, blank=True)
    certificate = m.CharField(max_length=100, blank=True)
    tracking = m.CharField(max_length=10)
    group = m.CharField(max_length=10)
    metal = m.CharField(max_length=8)
    pieces = m.PositiveIntegerField(null=True)
    gross = quantity(True)
    deduction = quantity(True)
    net = quantity(True)
    purity = quantity(True)
    assay = m.CharField(max_length=80, blank=True)
    owner = m.CharField(max_length=10)
    here = m.BooleanField()
    holder = link("party.Party", True)
    place = m.CharField(max_length=80, blank=True)

    class Meta:
        constraints = [
            m.UniqueConstraint(fields=["workspace", "code"], name="j_stock_code"),
            m.UniqueConstraint(
                fields=["workspace", "tag"], condition=~Q(tag=""), name="j_tag"
            ),
            m.CheckConstraint(
                condition=Q(
                    purity__gt=0,
                    purity__lte=1000,
                    net__gt=0,
                    gross__gt=0,
                    deduction__gte=0,
                ),
                name="j_measure",
            ),
            m.CheckConstraint(
                condition=Q(tracking="article", pieces=1, pieces__isnull=False)
                | Q(tracking="lot", pieces__gt=0, pieces__isnull=False)
                | Q(tracking="weight", pieces=None, net__isnull=False),
                name="j_tracking",
            ),
            m.CheckConstraint(
                condition=Q(here=True) | Q(holder__isnull=False) | Q(owner="missing"),
                name="j_holder",
            ),
        ]
        indexes = [
            m.Index(fields=["workspace", "owner", "here", "metal"]),
            m.Index(fields=["workspace", "pending"]),
        ]

    @property
    def available(self):
        return self.owner == "ours" and self.here and not self.pending_id

    @property
    def fine(self):
        return self.net * self.purity / 1000 if self.net and self.purity else None

    def __str__(self):
        return f"{self.tag or self.code.hex[:10]} · {self.description}"


class StockChange(WorkspaceOwnedModel):
    document = link(Document)
    stock = link(Stock)
    day = m.DateField()
    action = m.CharField(max_length=20)
    before = m.JSONField(null=True)
    after = m.JSONField()

    class Meta:
        indexes = [m.Index(fields=["workspace", "stock", "day"])]


class TradeLine(WorkspaceOwnedModel):
    document = link(Document)
    stock = link(Stock)
    measurement = m.JSONField()
    method = m.CharField(max_length=16)
    terms = m.JSONField()
    money = quantity()
    unfixed = quantity()

    class Meta:
        constraints = [
            m.CheckConstraint(condition=Q(money__gte=0, unfixed__gte=0), name="j_price")
        ]


class Position(WorkspaceOwnedModel):
    document = link(Document)
    line = link(TradeLine, True)
    party = link("party.Party")
    side = m.CharField(max_length=8)
    unit = m.CharField(max_length=8)
    nature = m.CharField(max_length=10, default="trade")
    due = m.DateField(null=True)
    original = quantity()
    remaining = quantity()

    class Meta:
        constraints = [
            m.CheckConstraint(
                condition=Q(
                    unit__in=["INR", "gold", "silver"],
                    side__in=["pay", "receive"],
                    original__gt=0,
                    remaining__gte=0,
                    remaining__lte=F("original"),
                ),
                name="j_remainder",
            ),
        ]
        indexes = [
            m.Index(
                fields=["workspace", "party", "unit", "side"],
                condition=Q(remaining__gt=0),
                name="j_open",
            )
        ]


class Tender(WorkspaceOwnedModel):
    document = link(Document)
    stock = link(Stock, True)
    measured = m.JSONField(null=True)
    method = m.CharField(max_length=80)
    unit = m.CharField(max_length=8)
    accepted = quantity()
    valuation = m.JSONField(null=True)
    value = quantity()

    class Meta:
        constraints = [
            m.CheckConstraint(
                condition=Q(accepted__gt=0, value__gt=0), name="j_tender_positive"
            )
        ]


class Allocation(WorkspaceOwnedModel):
    document = link(Document)
    position = link(Position)
    amount = quantity()
    converted = link(Position, True)
    tender = link(Tender, True)

    class Meta:
        constraints = [
            m.CheckConstraint(condition=Q(amount__gt=0), name="j_allocate_positive")
        ]


class Observation(WorkspaceOwnedModel):
    document = link(Document)
    stock = link(Stock, True)
    expected = m.JSONField(null=True)
    observed = m.JSONField(null=True)
    resolution = link(Document, True)

    class Meta:
        constraints = [
            m.UniqueConstraint(
                fields=["workspace", "document", "stock"], name="j_single_count"
            )
        ]
