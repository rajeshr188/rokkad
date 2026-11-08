from django.db import migrations, models


def use_simple_for_automatic_defaults(apps, schema_editor):
    Company = apps.get_model("orgs", "Company")
    PreferenceAuditLog = apps.get_model("configuration", "PreferenceAuditLog")
    automatic_ids = list(
        Company._base_manager.filter(loan_workflow="EXTENDED")
        .exclude(
            pk__in=PreferenceAuditLog.objects.filter(
                scope="workspace", key="loan.workflow", workspace_id__isnull=False
            ).values("workspace_id")
        )
        .values_list("pk", flat=True)
    )
    if not automatic_ids:
        return
    Company._base_manager.filter(pk__in=automatic_ids).update(loan_workflow="SIMPLE")
    PreferenceAuditLog.objects.bulk_create(
        [
            PreferenceAuditLog(
                scope="workspace",
                key="loan.workflow",
                workspace_id=workspace_id,
                old_value="EXTENDED",
                new_value="SIMPLE",
            )
            for workspace_id in automatic_ids
        ],
        batch_size=500,
    )


class Migration(migrations.Migration):
    dependencies = [
        ("orgs", "0013_business_phone_revision_guard"),
        ("configuration", "0003_retain_legacy_preference_data"),
    ]

    operations = [
        migrations.AlterField(
            model_name="company",
            name="loan_workflow",
            field=models.CharField(
                choices=[
                    ("EXTENDED", "Separate approval and disbursal"),
                    ("SIMPLE", "Save, approve and record payout together"),
                ],
                default="SIMPLE",
                max_length=10,
            ),
        ),
        migrations.RunPython(
            use_simple_for_automatic_defaults,
            migrations.RunPython.noop,
        ),
    ]