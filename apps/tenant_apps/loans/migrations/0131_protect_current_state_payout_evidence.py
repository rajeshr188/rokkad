"""Keep confirmed payout evidence on the original origination record."""

from django.db import migrations


FORWARD = """
CREATE UNIQUE INDEX loans_current_payout_evidence_uniq
ON loans_loanchangelog (loan_id)
WHERE event_kind = 'CURRENT_STATE_ORIGINATED' AND metadata ? 'payout';

CREATE FUNCTION loans_current_payout_evidence_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF (OLD.event_kind = 'CURRENT_STATE_ORIGINATED' AND OLD.metadata ? 'payout')
        OR (TG_OP = 'UPDATE' AND NEW.event_kind = 'CURRENT_STATE_ORIGINATED'
            AND NEW.metadata ? 'payout') THEN
        RAISE EXCEPTION 'Current-state payout evidence is append only';
    END IF;
    IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
    RETURN NEW;
END $$;

CREATE TRIGGER loans_current_payout_evidence_guard
BEFORE UPDATE OR DELETE ON loans_loanchangelog
FOR EACH ROW EXECUTE FUNCTION loans_current_payout_evidence_guard();
"""

REVERSE = """
DROP TRIGGER loans_current_payout_evidence_guard ON loans_loanchangelog;
DROP FUNCTION loans_current_payout_evidence_guard();
DROP INDEX loans_current_payout_evidence_uniq;
"""


class Migration(migrations.Migration):
    dependencies = [("loans", "0130_reconcile_closed_position_ticket_identity")]
    operations = [migrations.RunSQL(FORWARD, REVERSE)]
