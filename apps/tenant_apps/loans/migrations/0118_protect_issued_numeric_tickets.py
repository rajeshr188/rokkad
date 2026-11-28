"""Retain issued numeric identities even through direct database writes."""

from django.db import migrations


FORWARD = """
CREATE FUNCTION loans_guard_issued_numeric_ticket() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        IF OLD.sequence_number IS NOT NULL THEN
            RAISE EXCEPTION 'Issued pawn tickets cannot be deleted' USING ERRCODE = '23514';
        END IF;
        RETURN OLD;
    END IF;

    IF OLD.sequence_number IS NOT NULL AND
        (NEW.id, NEW.series_id, NEW.sequence_number, NEW.loan_number) IS DISTINCT FROM
        (OLD.id, OLD.series_id, OLD.sequence_number, OLD.loan_number) THEN
        RAISE EXCEPTION 'Issued pawn ticket identity cannot be changed' USING ERRCODE = '23514';
    END IF;
    RETURN NEW;
END $$;

CREATE TRIGGER loans_issued_numeric_ticket_guard
BEFORE UPDATE OF id, series_id, sequence_number, loan_number OR DELETE ON loans_pawnloan
FOR EACH ROW EXECUTE FUNCTION loans_guard_issued_numeric_ticket();
"""

REVERSE = """
DROP TRIGGER loans_issued_numeric_ticket_guard ON loans_pawnloan;
DROP FUNCTION loans_guard_issued_numeric_ticket();
"""


class Migration(migrations.Migration):
    dependencies = [("loans", "0117_scope_pawn_ticket_references")]
    operations = [migrations.RunSQL(FORWARD, REVERSE)]
