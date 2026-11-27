from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("loans", "0123_payment_principal_allocation")]

    operations = [
        migrations.AddField(
            model_name="pawnloanpayment",
            name="paid_by",
            field=models.CharField(blank=True, default="", max_length=255),
        ),
    ]
