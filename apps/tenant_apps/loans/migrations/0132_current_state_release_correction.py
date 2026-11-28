from django.db import migrations, models
import django.db.models.deletion


FORWARD = """
CREATE FUNCTION loans_current_release_reversal_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP <> 'INSERT' AND OLD.loan_event_id IS NULL THEN
        RAISE EXCEPTION 'Current-state release corrections are immutable';
    END IF;
    IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
    IF NEW.loan_event_id IS NULL AND (
        TG_OP <> 'INSERT' OR NEW.catch_up_reversal_event_id IS NOT NULL
        OR NEW.created_by_id IS NULL OR btrim(NEW.reason) = ''
        OR NOT EXISTS (
            SELECT 1 FROM loans_pawnloanrelease r
            WHERE r.id = NEW.release_id AND r.workspace_id = NEW.workspace_id
            AND r.loan_event_id IS NULL AND r.is_full_release
            AND r.valuation_snapshot->>'profile' = 'current-state-release/1'
        )
    ) THEN
        RAISE EXCEPTION 'Current-state release correction must match its release and Workspace';
    END IF;
    RETURN NEW;
END $$;

CREATE TRIGGER loans_current_release_reversal_guard BEFORE INSERT OR UPDATE OR DELETE
ON loans_pawnloanreleasereversal FOR EACH ROW EXECUTE FUNCTION loans_current_release_reversal_guard();
"""


class Migration(migrations.Migration):
    dependencies = [("loans", "0131_protect_current_state_payout_evidence")]

    operations = [
        migrations.AlterField(
            model_name="pawnloanreleasereversal",
            name="loan_event",
            field=models.OneToOneField(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="release_reversal",
                to="loans.pawnloanevent",
            ),
        ),
        migrations.RunSQL(
            FORWARD,
            "DROP TRIGGER loans_current_release_reversal_guard ON loans_pawnloanreleasereversal;"
            "DROP FUNCTION loans_current_release_reversal_guard();",
        ),
    ]
