from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("loans", "0105_current_state_origination_event")]

    operations = [
        migrations.AlterField(
            model_name="pawnloanrelease",
            name="loan_event",
            field=models.OneToOneField(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="release",
                to="loans.pawnloanevent",
            ),
        )
    ]
