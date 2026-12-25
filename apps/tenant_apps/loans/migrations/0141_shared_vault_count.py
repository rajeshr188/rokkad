from django.contrib.postgres.fields import ArrayField
from django.db import migrations, models


GUARD = """CREATE OR REPLACE FUNCTION loans_verification_session_guard() RETURNS trigger AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION 'Physical-verification sessions cannot be deleted.';
    END IF;
    IF OLD.status <> 'OPEN' OR NEW.status <> 'COMPLETED'
       OR OLD.workspace_id <> NEW.workspace_id
       OR OLD.scope_location_id IS DISTINCT FROM NEW.scope_location_id
       OR OLD.scope_license_id IS DISTINCT FROM NEW.scope_license_id
       OR OLD.scope_series_id IS DISTINCT FROM NEW.scope_series_id
       OR OLD.public_id <> NEW.public_id
       OR OLD.started_by_id IS DISTINCT FROM NEW.started_by_id
       OR OLD.started_at <> NEW.started_at
       OR NEW.completed_at IS NULL THEN
        RAISE EXCEPTION 'Invalid physical-verification session mutation.';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;"""


class Migration(migrations.Migration):
    dependencies = [("loans", "0140_packet_guards")]
    operations = [
        migrations.AddField(
            model_name="pawnphysicalverificationsession",
            name="counter_membership_ids",
            field=ArrayField(models.BigIntegerField(), default=list, editable=False),
        ),
        migrations.RunSQL(
            GUARD.replace(
                "OR NEW.completed_at IS NULL",
                "OR OLD.counter_membership_ids IS DISTINCT FROM NEW.counter_membership_ids"
                " OR NEW.completed_at IS NULL",
            ),
            reverse_sql=GUARD,
        ),
    ]
