from django.db import migrations, models
from django.utils import timezone


class Migration(migrations.Migration):
    dependencies = [("loans", "0126_current_balance_release_hold")]

    operations = [
        migrations.AddField(
            model_name="pawnloanauction",
            name="current_state_sale",
            field=models.JSONField(blank=True, editable=False, null=True),
        ),
        migrations.AlterField(
            model_name="pawnloanauctionitem",
            name="disposed_at",
            field=models.DateTimeField(blank=True, default=timezone.now, null=True),
        ),
    ]
