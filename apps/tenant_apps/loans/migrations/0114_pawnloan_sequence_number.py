"""Add numeric ticket identity alongside retained printable references."""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("loans", "0113_current_state_dated_release")]

    operations = [
        migrations.AddField(
            model_name="pawnloan",
            name="sequence_number",
            field=models.PositiveBigIntegerField(null=True, blank=True, editable=False),
        ),
        migrations.AddConstraint(
            model_name="pawnloan",
            constraint=models.UniqueConstraint(
                fields=("series", "sequence_number"),
                condition=models.Q(sequence_number__isnull=False),
                name="loans_pawn_series_sequence_uniq",
            ),
        ),
        migrations.AddConstraint(
            model_name="pawnloan",
            constraint=models.CheckConstraint(
                condition=models.Q(sequence_number__isnull=True)
                | (
                    models.Q(
                        sequence_number__gt=0,
                        loan_date__isnull=False,
                        loan_number__isnull=False,
                    )
                    & ~models.Q(loan_number="")
                ),
                name="loans_pawn_sequence_has_issue",
            ),
        ),
    ]
