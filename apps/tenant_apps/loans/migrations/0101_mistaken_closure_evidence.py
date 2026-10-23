"""Bind append-only whole-closure corrections to their financial/custody graph."""
from django.db import migrations

FORWARD = """
CREATE FUNCTION loans_mistaken_closure_audit_guard() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE d jsonb; e loans_pawnloanevent%ROWTYPE; r loans_pawnloanrelease%ROWTYPE; rr bigint; ids jsonb; n integer;
BEGIN
 IF TG_OP <> 'INSERT' AND OLD.metadata ? 'mistaken_closure'
 THEN RAISE EXCEPTION 'Whole-closure correction evidence is immutable'; END IF;
 IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
 IF NOT (NEW.metadata ? 'mistaken_closure') THEN RETURN NEW; END IF;
 d := NEW.metadata->'mistaken_closure'; ids := d->'custody_event_ids';
 IF TG_OP <> 'INSERT' OR d->>'profile' IS DISTINCT FROM 'mistaken-closure-correction/1'
   OR d->'cash_received' IS DISTINCT FROM 'false'::jsonb OR d->'collateral_never_left' IS DISTINCT FROM 'true'::jsonb
   OR NEW.event_kind <> 'REVERSAL_RECORDED' OR NEW.from_state <> 'CLOSED' OR NEW.to_state <> 'ACTIVE'
   OR jsonb_typeof(ids) IS DISTINCT FROM 'array' OR jsonb_array_length(ids)=0
   OR btrim(COALESCE(d->>'reason',''))='' OR btrim(COALESCE(d->>'reference',''))=''
   OR btrim(COALESCE(d->>'request_key',''))='' OR NEW.actor_id IS NULL
 THEN RAISE EXCEPTION 'Invalid whole-closure correction facts'; END IF;
 SELECT * INTO e FROM loans_pawnloanevent WHERE id=(NEW.metadata->>'reversal_event_id')::bigint
   AND loan_id=NEW.loan_id AND workspace_id=NEW.workspace_id;
 SELECT * INTO r FROM loans_pawnloanrelease WHERE id=(d->>'release_id')::bigint
   AND loan_id=NEW.loan_id AND workspace_id=NEW.workspace_id;
 SELECT id INTO rr FROM loans_pawnloanreleasereversal WHERE release_id=r.id AND loan_event_id=e.id AND workspace_id=NEW.workspace_id;
 IF e.id IS NULL OR r.id IS NULL OR rr IS NULL OR NOT r.is_full_release
   OR e.event_kind <> 'REVERSAL' OR e.reversal_of_id <> r.loan_event_id
   OR e.effective_date <> r.effective_date OR e.payload->'mistaken_closure' IS DISTINCT FROM d
   OR NEW.reason IS DISTINCT FROM d->>'reason' OR e.created_by_id IS DISTINCT FROM NEW.actor_id
 THEN RAISE EXCEPTION 'Whole-closure correction graph does not match its audit'; END IF;
 SELECT count(*) INTO n FROM loans_pawncollateralcustodyevent c
   JOIN loans_pawncollateralitem i ON i.id=c.collateral_item_id
   WHERE c.id IN (SELECT value::bigint FROM jsonb_array_elements_text(ids))
   AND c.workspace_id=NEW.workspace_id AND c.release_id=r.id AND i.loan_id=NEW.loan_id AND c.release_reversal_id IS NULL;
 IF n <> jsonb_array_length(ids) THEN RAISE EXCEPTION 'Whole-closure custody sources differ'; END IF;
 SELECT count(*) INTO n FROM loans_pawncollateralcustodyevent c
   JOIN loans_pawncollateralitem i ON i.id=c.collateral_item_id
   WHERE c.release_reversal_id=rr AND c.release_id=r.id AND c.workspace_id=NEW.workspace_id
   AND i.loan_id=NEW.loan_id AND c.to_state='IN_VAULT' AND c.effective_date=e.effective_date;
 IF n=0 OR n <> (SELECT count(*) FROM loans_pawnloanreleaseitem WHERE release_id=r.id)
 THEN RAISE EXCEPTION 'Whole-closure restored custody is incomplete'; END IF;
 RETURN NEW;
END; $$;
CREATE TRIGGER loans_mistaken_closure_audit_guard BEFORE INSERT OR UPDATE OR DELETE ON loans_loanchangelog
 FOR EACH ROW EXECUTE FUNCTION loans_mistaken_closure_audit_guard();
CREATE UNIQUE INDEX loans_mistaken_closure_request_uniq ON loans_loanchangelog
 (loan_id, (metadata#>>'{mistaken_closure,request_key}')) WHERE metadata ? 'mistaken_closure';
CREATE FUNCTION loans_mistaken_closure_event_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.payload ? 'mistaken_closure' AND NOT EXISTS (
   SELECT 1 FROM loans_loanchangelog l WHERE l.loan_id=NEW.loan_id AND l.workspace_id=NEW.workspace_id
   AND l.metadata->'mistaken_closure'=NEW.payload->'mistaken_closure'
   AND (l.metadata->>'reversal_event_id')::bigint=NEW.id)
 THEN RAISE EXCEPTION 'Whole-closure correction requires complete reviewed evidence'; END IF;
 RETURN NEW;
END; $$;
CREATE CONSTRAINT TRIGGER loans_mistaken_closure_event_guard AFTER INSERT ON loans_pawnloanevent
 DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION loans_mistaken_closure_event_guard();
"""

REVERSE = """
DO $$ BEGIN
 IF EXISTS (SELECT 1 FROM loans_pawnloanevent WHERE payload ? 'mistaken_closure')
 THEN RAISE EXCEPTION 'Retained whole-closure corrections require compatible readers'; END IF;
END $$;
DROP TRIGGER loans_mistaken_closure_event_guard ON loans_pawnloanevent;
DROP FUNCTION loans_mistaken_closure_event_guard();
DROP INDEX loans_mistaken_closure_request_uniq;
DROP TRIGGER loans_mistaken_closure_audit_guard ON loans_loanchangelog;
DROP FUNCTION loans_mistaken_closure_audit_guard();
"""


class Migration(migrations.Migration):
    dependencies = [("loans", "0100_loan_report_job")]
    operations = [migrations.RunSQL(FORWARD, REVERSE)]
