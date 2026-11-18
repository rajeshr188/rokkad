"""Remove financial-total grants previously delegated to other Workspace roles."""

from django.db import migrations


def restrict_grants(apps, schema_editor):
    Company = apps.get_model("orgs", "Company")
    Grant = apps.get_model("orgs", "WorkspaceRoleGrant")
    alias = schema_editor.connection.alias
    with schema_editor.connection.cursor() as cursor:
        cursor.execute("SELECT current_setting('app.workspace_id', true)")
        previous = cursor.fetchone()[0]
        try:
            workspace_ids = Company._base_manager.using(alias).values_list("pk", flat=True)
            for workspace_id in workspace_ids.iterator():
                cursor.execute(
                    "SELECT set_config('app.workspace_id', %s, true)",
                    [str(workspace_id)],
                )
                Grant.objects.using(alias).filter(
                    workspace_id=workspace_id,
                    permission__codename="dashboard_view_business",
                ).exclude(workspace_role__role__name__in=("Owner", "Admin")).delete()
        finally:
            cursor.execute(
                "SELECT set_config('app.workspace_id', %s, true)", [previous or ""]
            )


class Migration(migrations.Migration):
    dependencies = [("orgs", "0015_dashboard_business_permission")]
    operations = [migrations.RunPython(restrict_grants, migrations.RunPython.noop)]
