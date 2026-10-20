"""Keep completed-payout preparations in the ordinary unnumbered draft lifecycle."""

from django.db import migrations, models

GUARD = r"""
CREATE FUNCTION loans_guard_recording_preparation() RETURNS trigger AS $$
BEGIN
    IF jsonb_typeof(NEW.recording_preparation) IS DISTINCT FROM 'object'
       OR (NEW.recording_preparation <> '{}'::jsonb AND (
          NEW.state NOT IN ('DRAFT','CANCELLED')
          OR NEW.loan_number IS NOT NULL
          OR NEW.recording_preparation->>'profile' IS DISTINCT FROM 'completed-payout-preparation/1'
          OR jsonb_typeof(NEW.recording_preparation->'data') IS DISTINCT FROM 'object'
       )) THEN
        RAISE EXCEPTION 'Completed payout preparation requires an unnumbered unconfirmed draft';
    END IF;
    RETURN NEW;
END; $$ LANGUAGE plpgsql;
CREATE TRIGGER loans_recording_preparation_guard
BEFORE INSERT OR UPDATE ON loans_pawnloan
FOR EACH ROW EXECUTE FUNCTION loans_guard_recording_preparation();

CREATE FUNCTION loans_check_recording_preparation_confirmation() RETURNS trigger AS $$
BEGIN
    IF OLD.recording_preparation <> '{}'::jsonb AND NEW.recording_preparation = '{}'::jsonb
       AND NOT EXISTS (
         SELECT 1 FROM loans_pawnloandisbursalsnapshot s
         WHERE s.loan_id=NEW.id AND s.workspace_id=NEW.workspace_id AND s.basis='RECORDED'
       ) THEN
        RAISE EXCEPTION 'Confirm the completed payout before clearing its preparation';
    END IF;
    RETURN NEW;
END; $$ LANGUAGE plpgsql;
CREATE CONSTRAINT TRIGGER loans_recording_preparation_confirmation
AFTER UPDATE ON loans_pawnloan DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW EXECUTE FUNCTION loans_check_recording_preparation_confirmation();

CREATE FUNCTION loans_guard_recording_preparation_approval() RETURNS trigger AS $$
BEGIN
    IF EXISTS (SELECT 1 FROM loans_pawnloan l
               WHERE l.id=NEW.loan_id AND l.workspace_id=NEW.workspace_id
               AND l.recording_preparation <> '{}'::jsonb) THEN
        RAISE EXCEPTION 'Record the completed payout; do not invent a new approval';
    END IF;
    RETURN NEW;
END; $$ LANGUAGE plpgsql;
CREATE TRIGGER loans_recording_preparation_approval
BEFORE INSERT ON loans_pawnloanapprovalsnapshot
FOR EACH ROW EXECUTE FUNCTION loans_guard_recording_preparation_approval();
"""

REVERSE = r"""
DO $$ BEGIN
    IF EXISTS (SELECT 1 FROM loans_pawnloan WHERE recording_preparation <> '{}'::jsonb) THEN
        RAISE EXCEPTION 'Saved completed-payout preparations prevent downgrade';
    END IF;
END $$;
DROP TRIGGER loans_recording_preparation_approval ON loans_pawnloanapprovalsnapshot;
DROP FUNCTION loans_guard_recording_preparation_approval();
DROP TRIGGER loans_recording_preparation_confirmation ON loans_pawnloan;
DROP FUNCTION loans_check_recording_preparation_confirmation();
DROP TRIGGER loans_recording_preparation_guard ON loans_pawnloan;
DROP FUNCTION loans_guard_recording_preparation();
"""


class Migration(migrations.Migration):
    dependencies = [("loans", "0097_pledge_book_report_job")]
    operations = [
        migrations.AddField(
            model_name="pawnloan",
            name="recording_preparation",
            field=models.JSONField(blank=True, db_default={}, default=dict),
        ),
        migrations.RunSQL(GUARD, REVERSE),
    ]
