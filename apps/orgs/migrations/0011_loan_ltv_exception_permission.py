"""Owners may explicitly delegate the new lending-exception authority."""

from django.db import migrations


def seed(apps, schema_editor):
    Permission = apps.get_model("auth", "Permission")
    ContentType = apps.get_model("contenttypes", "ContentType")
    Company = apps.get_model("orgs", "Company")
    Local = apps.get_model("orgs", "WorkspaceRole")
    Grant = apps.get_model("orgs", "WorkspaceRoleGrant")
    ct, _ = ContentType.objects.get_or_create(app_label="orgs", model="company")
    permission, _ = Permission.objects.get_or_create(
        content_type=ct,
        codename="loan_ltv_override",
        defaults={"name": "Can authorize loan LTV exceptions"},
    )
    with schema_editor.connection.cursor() as cursor:
        cursor.execute("SELECT current_setting('app.workspace_id', true)")
        previous = cursor.fetchone()[0]
        try:
            for workspace_id in Company._base_manager.values_list(
                "pk", flat=True
            ).iterator():
                cursor.execute(
                    "SELECT set_config('app.workspace_id', %s, true)",
                    [str(workspace_id)],
                )
                for role in Local.objects.filter(
                    workspace_id=workspace_id, role__name="Owner"
                ):
                    Grant.objects.get_or_create(
                        workspace_id=workspace_id,
                        workspace_role_id=role.pk,
                        permission_id=permission.pk,
                    )
        finally:
            cursor.execute(
                "SELECT set_config('app.workspace_id', %s, true)", [previous or ""]
            )


class Migration(migrations.Migration):
    dependencies = [("orgs", "0010_storage_inventory")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
