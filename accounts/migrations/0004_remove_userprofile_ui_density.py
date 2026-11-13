from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("accounts", "0003_userprofile_ui_density")]

    operations = [
        migrations.RemoveConstraint(
            model_name="userprofile",
            name="accounts_profile_ui_density_valid",
        ),
        migrations.RemoveField(
            model_name="userprofile",
            name="ui_density",
        ),
    ]
