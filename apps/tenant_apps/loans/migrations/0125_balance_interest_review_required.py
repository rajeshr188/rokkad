from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("loans", "0124_payment_paid_by")]

    operations = [
        migrations.AddField(
            model_name="pawnloancurrentbalance",
            name="interest_review_required",
            field=models.BooleanField(default=False, editable=False),
        ),
    ]
