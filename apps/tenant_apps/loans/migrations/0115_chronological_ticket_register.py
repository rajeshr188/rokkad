from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("loans", "0114_pawnloan_sequence_number")]

    operations = [
        migrations.AddField(
            model_name="loannumbersequence",
            name="minimum_number",
            field=models.PositiveBigIntegerField(default=1),
        ),
        migrations.AddField(
            model_name="loannumbersequence",
            name="chronological",
            field=models.BooleanField(default=False, editable=False),
        ),
        migrations.AddConstraint(
            model_name="loannumbersequence",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    minimum_number__gt=0, maximum_number__gte=models.F("minimum_number")
                ),
                name="loans_sequence_minimum_range",
            ),
        ),
        migrations.AddConstraint(
            model_name="loannumbersequence",
            constraint=models.CheckConstraint(
                condition=models.Q(chronological=False) | models.Q(document_kind="PAWN_LOAN"),
                name="loans_chronological_ticket_only",
            ),
        ),
    ]
