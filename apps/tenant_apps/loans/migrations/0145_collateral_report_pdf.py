from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("loans", "0144_consolidate_legacy_schedules")]
    operations = [
        migrations.RemoveConstraint(
            model_name="loanreportjob", name="loans_report_job_section"
        ),
        migrations.AddConstraint(
            model_name="loanreportjob",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    section__in=("monthly_business", "summary", "collateral_exposure")
                ),
                name="loans_report_job_section",
            ),
        ),
    ]
