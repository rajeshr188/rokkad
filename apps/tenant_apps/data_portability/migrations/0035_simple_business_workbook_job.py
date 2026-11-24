import uuid

from django.conf import settings
from django.db import migrations, models

from apps.tenancy.rls import EnableWorkspaceRLS


class Migration(migrations.Migration):
    dependencies = [
        ("data_portability", "0034_mistaken_closure_profile"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="SimpleBusinessWorkbookJob",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("operation", models.CharField(choices=[("EXPORT", "Export"), ("IMPORT", "Import"), ("PREVIEW", "Preview")], max_length=8)),
                ("status", models.CharField(choices=[("QUEUED", "Queued"), ("READY", "Ready"), ("FAILED", "Failed")], default="QUEUED", max_length=8)),
                ("parameters", models.JSONField(default=dict)),
                ("workbook", models.BinaryField(default=bytes)),
                ("counts", models.JSONField(default=dict)),
                ("message", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("expires_at", models.DateTimeField(db_index=True)),
                ("requested_by", models.ForeignKey(on_delete=models.PROTECT, to=settings.AUTH_USER_MODEL)),
                ("workspace", models.ForeignKey(editable=False, on_delete=models.PROTECT, related_name="+", to="orgs.company")),
            ],
            options={"constraints": [
                models.UniqueConstraint(fields=("workspace",), condition=models.Q(status="QUEUED"), name="portability_one_queued_workbook"),
            ]},
        ),
        EnableWorkspaceRLS("SimpleBusinessWorkbookJob"),
    ]
