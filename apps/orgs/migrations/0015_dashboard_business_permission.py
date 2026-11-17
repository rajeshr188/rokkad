"""Give Owner and Admin access to Business overview by default."""

from django.db import migrations


def seed(apps, schema_editor):
    Permission = apps.get_model("auth", "Permission")
    ContentType = apps.get_model("contenttypes", "ContentType")
    Company = apps.get_model("orgs", "Company")
    Local = apps.get_model("orgs", "WorkspaceRole")
    Grant = apps.get_model("orgs", "WorkspaceRoleGrant")
    alias = schema_editor.connection.alias
    ct, _ = ContentType.objects.using(alias).get_or_create(
        app_label="orgs", model="company"
    )
    permission, _ = Permission.objects.using(alias).get_or_create(
        content_type=ct,
        codename="dashboard_view_business",
        defaults={"name": "Can view business overview"},
    )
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
                roles = Local.objects.using(alias).filter(
                    workspace_id=workspace_id, role__name__in=("Owner", "Admin")
                )
                for role_id in roles.values_list("pk", flat=True):
                    Grant.objects.using(alias).get_or_create(
                        workspace_id=workspace_id,
                        workspace_role_id=role_id,
                        permission_id=permission.pk,
                    )
        finally:
            cursor.execute(
                "SELECT set_config('app.workspace_id', %s, true)", [previous or ""]
            )


class Migration(migrations.Migration):
    dependencies = [("orgs", "0014_company_simple_loan_workflow_default")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
