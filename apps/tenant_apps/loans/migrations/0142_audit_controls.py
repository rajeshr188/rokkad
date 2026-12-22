from importlib import import_module

from django.db import migrations, models


previous = import_module("apps.tenant_apps.loans.migrations.0141_shared_vault_count")
guard = previous.Migration.operations[-1].sql

# Only append one audit event, or complete once with a frozen signed report.
new_guard = """
CREATE OR REPLACE FUNCTION loans_verification_session_guard() RETURNS trigger AS $$
BEGIN
    IF TG_OP = 'DELETE' OR OLD.status <> 'OPEN' THEN
        RAISE EXCEPTION 'Physical verification is immutable.';
    END IF;
    IF NEW.status = 'OPEN'
       AND (to_jsonb(OLD) - 'count_events') = (to_jsonb(NEW) - 'count_events')
       AND jsonb_typeof(NEW.count_events) = 'array'
       AND jsonb_array_length(NEW.count_events) = jsonb_array_length(OLD.count_events) + 1
       AND (NEW.count_events - (-1)) = OLD.count_events
       AND NEW.count_events -> -1 ->> 'kind' IN ('reveal', 'assign', 'recount', 'waive') THEN
        RETURN NEW;
    END IF;
    IF NEW.status = 'COMPLETED' AND NEW.completed_at IS NOT NULL
       AND NEW.completed_by_id IS NOT NULL AND NEW.signed_report <> ''
       AND (to_jsonb(OLD) - ARRAY['status','completed_at','completed_by_id','signed_report'])
         = (to_jsonb(NEW) - ARRAY['status','completed_at','completed_by_id','signed_report']) THEN
        RETURN NEW;
    END IF;
    RAISE EXCEPTION 'Invalid physical-verification session mutation.';
END;
$$ LANGUAGE plpgsql;
"""


class Migration(migrations.Migration):
    dependencies = [("loans", "0141_shared_vault_count")]
    operations = [
        migrations.AddField(
            model_name="pawnphysicalverificationsession",
            name="count_policy",
            field=models.JSONField(default=dict, editable=False),
        ),
        migrations.AddField(
            model_name="pawnphysicalverificationsession",
            name="count_events",
            field=models.JSONField(default=list, editable=False),
        ),
        migrations.AddField(
            model_name="pawnphysicalverificationsession",
            name="signed_report",
            field=models.TextField(default="", editable=False),
        ),
        migrations.RunSQL(new_guard, reverse_sql=guard),
    ]
