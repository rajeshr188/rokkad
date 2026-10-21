"""Concrete admission limits; these checks never authorize or post a loan."""

from decimal import Decimal


def supports_monthly_product(product):
    return (
        product is not None
        and product.repayment_structure
        in ("SINGLE_PAYMENT_BULLET", "FLEXIBLE_PARTIAL_PAYMENT")
        and product.amortisation_method == "NONE"
    )


def setup_capabilities(policy, products, *, fees=()):
    """Explain concrete term support; this never authorizes a future transaction."""
    if policy is None:
        return []
    monthly = (
        policy.interest_method == "SIMPLE"
        and policy.partial_month_method == "FULL_MONTH"
        and policy.rounding_method == "PER_ACCRUAL_PERIOD"
        and Decimal(policy.currency_quantum) in (Decimal("0.01"), Decimal("1"))
    )
    fees = tuple(fees)
    recorded_fees = not fees or (
        len(fees) == 1
        and fees[0].deducted_at_disbursal
        and fees[0].code in {"DOCUMENT_CHARGE", "DOC", "DOCUMENT", "DOC_FEE"}
    )
    return [
        dict(
            product=product,
            completed_recording=monthly
            and supports_monthly_product(product)
            and policy.advance_interest_periods in (0, 1)
            and recorded_fees,
            financial_correction=monthly and supports_monthly_product(product),
            standard_tenure_matches=policy.default_tenure_months is None
            or (
                product.minimum_tenor_months
                <= policy.default_tenure_months
                <= product.maximum_tenor_months
            ),
        )
        for product in products
    ]


def supports_paper_monthly_terms(
    *, interest_method, partial_month_method, advance_interest_periods, currency_quantum
):
    """The published recorded-anniversary/3 contract, without substituting rules."""
    return (
        interest_method == "SIMPLE"
        and partial_month_method == "FULL_MONTH"
        and advance_interest_periods in (0, 1)
        and Decimal(currency_quantum) in (Decimal("0.01"), Decimal("1"))
    )


def capability_notes(values):
    """Explain concrete known limits; history/dependency checks still run later."""
    if not values.get("interest_method") or not values.get("partial_month_method"):
        return [
            "Calculation capability is not established by this evidence. Review the saved agreement before servicing or correction."
        ]
    notes = []
    if not supports_paper_monthly_terms(
        **{
            key: values.get(key, "0")
            for key in (
                "interest_method",
                "partial_month_method",
                "advance_interest_periods",
                "currency_quantum",
            )
        }
    ):
        notes.append(
            "Paper admission supports simple full monthly interest with zero or one upfront month and paise or rupee rounding. These rules cannot be substituted for a different actual agreement."
        )
    if (
        values["interest_method"] != "SIMPLE"
        or values["partial_month_method"] != "FULL_MONTH"
        or Decimal(values.get("currency_quantum", "0"))
        not in (Decimal(".01"), Decimal("1"))
    ):
        notes.append(
            "Financial agreement correction currently requires a supported simple full-month contract. This saved rule remains valid for ordinary direct origination; later financial correction needs a supported reconciliation. Borrower and collateral fact corrections have their own dependency checks."
        )
    return notes
