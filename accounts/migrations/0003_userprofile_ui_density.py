from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("accounts", "0002_initial")]

    operations = [
        migrations.AddField(
            model_name="userprofile",
            name="ui_density",
            field=models.CharField(
                choices=[("guided", "Guided"), ("compact", "Compact")],
                default="guided",
                max_length=7,
            ),
        ),
        migrations.AddConstraint(
            model_name="userprofile",
            constraint=models.CheckConstraint(
                condition=models.Q(ui_density__in=["guided", "compact"]),
                name="accounts_profile_ui_density_valid",
            ),
        ),
    ]
