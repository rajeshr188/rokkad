"""Keep ordinary inserts from older readers valid during a coordinated upgrade."""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("loans", "0095_loan_ltv_exception")]
    operations = [
        migrations.AlterField(
            model_name="pawnloan",
            name="ltv_override_reason",
            field=models.CharField(
                max_length=500, blank=True, default="", db_default=""
            ),
        )
    ]
