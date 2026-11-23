from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("loans", "0108_sequence_live_boundary")]

    operations = [
        migrations.AddField(
            model_name="loannumbersequence",
            name="skipped_earlier_numbers",
            field=models.JSONField(blank=True, default=list),
        ),
    ]
