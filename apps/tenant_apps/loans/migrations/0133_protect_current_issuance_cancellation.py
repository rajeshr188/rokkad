from django.db import migrations


FORWARD = """
CREATE UNIQUE INDEX loans_current_issuance_cancellation_uniq ON loans_loanchangelog (loan_id)
WHERE metadata->>'profile' = 'current-state-issuance-cancellation/1';

CREATE FUNCTION loans_current_issuance_cancellation_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP <> 'INSERT' AND OLD.metadata->>'profile' = 'current-state-issuance-cancellation/1' THEN
        RAISE EXCEPTION 'Current-state issuance cancellation evidence is immutable';
    END IF;
    IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
    IF NEW.metadata->>'profile' = 'current-state-issuance-cancellation/1' AND (
        TG_OP <> 'INSERT' OR NEW.event_kind <> 'CANCELLED'
        OR NEW.from_state <> 'ACTIVE' OR NEW.to_state <> 'CANCELLED'
        OR NEW.actor_id IS NULL OR btrim(NEW.reason) = ''
        OR NEW.metadata->'no_cash_paid' IS DISTINCT FROM 'true'::jsonb
        OR NEW.metadata->'no_pledge_received' IS DISTINCT FROM 'true'::jsonb
        OR NOT EXISTS (
            SELECT 1 FROM loans_loanchangelog origin
            WHERE origin.id = (NEW.metadata->>'origination_id')::bigint
            AND origin.loan_id = NEW.loan_id AND origin.workspace_id = NEW.workspace_id
            AND origin.event_kind = 'CURRENT_STATE_ORIGINATED' AND origin.metadata ? 'payout'
        )
    ) THEN
        RAISE EXCEPTION 'Current-state issuance cancellation does not match its origination';
    END IF;
    RETURN NEW;
END $$;

CREATE TRIGGER loans_current_issuance_cancellation_guard BEFORE INSERT OR UPDATE OR DELETE
ON loans_loanchangelog FOR EACH ROW EXECUTE FUNCTION loans_current_issuance_cancellation_guard();
"""


class Migration(migrations.Migration):
    dependencies = [("loans", "0132_current_state_release_correction")]

    operations = [migrations.RunSQL(
        FORWARD,
        "DROP TRIGGER loans_current_issuance_cancellation_guard ON loans_loanchangelog;"
        "DROP FUNCTION loans_current_issuance_cancellation_guard();"
        "DROP INDEX loans_current_issuance_cancellation_uniq;",
    )]
