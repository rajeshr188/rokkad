from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("loans", "0133_protect_current_issuance_cancellation")]

    operations = [
        migrations.AddField(
            model_name="loannumbersequence",
            name="chronological_cutoff",
            field=models.DateField(blank=True, editable=False, null=True),
        ),
        migrations.AddConstraint(
            model_name="loannumbersequence",
            constraint=models.CheckConstraint(
                condition=models.Q(chronological_cutoff__isnull=True)
                | models.Q(chronological=True, document_kind="PAWN_LOAN"),
                name="loans_chronological_cutoff_mode",
            ),
        ),
    ]
