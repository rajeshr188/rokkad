from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("loans", "0119_pawn_lending_settings")]

    operations = [
        migrations.AddField(
            model_name="pawnloan",
            name="agreed_interest_terms",
            field=models.JSONField(blank=True, editable=False, null=True),
        ),
    ]
