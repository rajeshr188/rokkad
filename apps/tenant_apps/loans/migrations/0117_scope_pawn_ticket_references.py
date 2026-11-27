from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("loans", "0116_chronological_register_range")]

    operations = [
        migrations.AddConstraint(
            model_name="pawnloan",
            constraint=models.UniqueConstraint(
                fields=("series", "loan_number"),
                name="loans_pawn_series_printed_uniq",
            ),
        ),
        migrations.AddConstraint(
            model_name="pawnloan",
            constraint=models.UniqueConstraint(
                fields=("workspace", "loan_number"),
                condition=models.Q(sequence_number__isnull=True),
                name="loans_pawn_legacy_number_uniq",
            ),
        ),
        migrations.RemoveConstraint(
            model_name="pawnloan", name="loans_pawn_workspace_number_uniq"
        ),
    ]
