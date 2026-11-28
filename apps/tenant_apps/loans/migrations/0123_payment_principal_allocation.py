from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("loans", "0122_current_balance_interest_position")]

    operations = [
        migrations.AddField(
            model_name="pawnloanpayment",
            name="principal_allocation",
            field=models.JSONField(blank=True, editable=False, null=True),
        ),
    ]
