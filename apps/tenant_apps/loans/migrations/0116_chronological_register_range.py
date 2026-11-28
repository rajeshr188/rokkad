from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("loans", "0115_chronological_ticket_register")]
    operations = [
        migrations.RemoveConstraint(
            model_name="loannumbersequence", name="loans_sequence_live_boundary_valid"
        ),
        migrations.AddConstraint(
            model_name="loannumbersequence",
            constraint=models.CheckConstraint(
                condition=(
                    models.Q(starting_number__isnull=True, live_start_date__isnull=True)
                    | models.Q(
                        document_kind="PAWN_LOAN",
                        starting_number__isnull=False,
                        live_start_date__isnull=False,
                        starting_number__gt=0,
                        starting_number__lte=models.F("next_number"),
                    )
                    & (
                        models.Q(chronological=True)
                        | models.Q(maximum_number__gte=models.F("starting_number"))
                    )
                ),
                name="loans_sequence_live_boundary_valid",
            ),
        ),
    ]
