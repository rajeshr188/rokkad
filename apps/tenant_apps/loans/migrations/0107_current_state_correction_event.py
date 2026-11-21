from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("loans", "0106_simple_current_state_release")]

    operations = [
        migrations.AlterField(
            model_name="loanchangelog",
            name="event_kind",
            field=models.CharField(
                choices=[
                    ("DRAFT_CREATED", "Draft Created"),
                    ("DRAFT_UPDATED", "Draft Updated"),
                    ("BORROWER_CORRECTED", "Borrower Corrected"),
                    ("COLLATERAL_CORRECTED", "Collateral Corrected"),
                    ("LICENSE_TRANSFERRED", "License Transferred"),
                    ("APPROVED", "Approved"),
                    ("RETURNED_TO_DRAFT", "Returned To Draft"),
                    ("CANCELLED", "Cancelled"),
                    ("DISBURSED", "Disbursed"),
                    ("CURRENT_STATE_ORIGINATED", "Current State Originated"),
                    ("CURRENT_STATE_ACTIVATED", "Current State Activated"),
                    ("CURRENT_STATE_CORRECTED", "Current State Corrected"),
                    ("REPAYMENT_RECORDED", "Repayment Recorded"),
                    ("ACCRUAL_FINALIZED", "Accrual Finalized"),
                    ("INTEREST_CAPITALIZED", "Interest Capitalized"),
                    ("RELEASE_COMPLETED", "Release Completed"),
                    ("AUCTION_INITIATED", "Auction Initiated"),
                    ("AUCTION_STARTED", "Auction Started"),
                    ("AUCTION_CANCELLED", "Auction Cancelled"),
                    ("AUCTION_COMPLETED", "Auction Completed"),
                    ("AUCTION_REVERSED", "Auction Reversed"),
                    ("RENEWAL_COMPLETED", "Renewal Completed"),
                    ("RENEWAL_SUCCESSOR_ACTIVATED", "Renewal Successor Activated"),
                    ("RENEWAL_REVERSED", "Renewal Reversed"),
                    ("CLOSED", "Closed"),
                    ("REVERSAL_RECORDED", "Reversal Recorded"),
                ],
                max_length=40,
            ),
        )
    ]
