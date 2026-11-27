from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("loans", "0120_pawnloan_agreed_interest_terms")]

    operations = [
        migrations.AddField(
            model_name="pawnloan",
            name="advance_interest_deducted",
            field=models.DecimalField(
                blank=True, decimal_places=4, editable=False, max_digits=20, null=True
            ),
        ),
        migrations.AddField(
            model_name="pawnloan",
            name="fees_deducted_at_payout",
            field=models.DecimalField(
                blank=True, decimal_places=4, editable=False, max_digits=20, null=True
            ),
        ),
    ]
