from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("loans", "0121_pawnloan_payout_deductions")]

    operations = [
        migrations.AddField(
            model_name="pawnloancurrentbalance",
            name="interest_position",
            field=models.JSONField(blank=True, editable=False, null=True),
        )
    ]
