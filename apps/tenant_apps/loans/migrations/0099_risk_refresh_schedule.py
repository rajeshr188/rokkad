from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("loans", "0098_recording_preparation")]

    operations = [
        migrations.AddField(
            model_name="loanrisksnapshot", name="refresh_due_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="loanrisksnapshot", name="failure_count",
            field=models.PositiveSmallIntegerField(db_default=0, default=0),
        ),
        migrations.AddIndex(
            model_name="loanrisksnapshot",
            index=models.Index(fields=["workspace", "refresh_due_at", "loan"], name="loans_risk_due_idx"),
        ),
    ]
