from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("loans", "0125_balance_interest_review_required")]

    operations = [
        migrations.AddField(
            model_name="pawnloancurrentbalance",
            name="release_hold_reference",
            field=models.CharField(
                blank=True, default="", editable=False, max_length=255
            ),
        ),
        migrations.AddField(
            model_name="pawnloancurrentbalance",
            name="release_hold_reason",
            field=models.CharField(
                blank=True, default="", editable=False, max_length=500
            ),
        ),
    ]
