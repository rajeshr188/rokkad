"""Draft exception inputs and immutable accepted limit evidence."""

from django.db import migrations, models

GUARD = """
CREATE FUNCTION loans_guard_ltv_exception() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF (NEW.ltv_override_ratio,NEW.ltv_override_reason) IS DISTINCT FROM (OLD.ltv_override_ratio,OLD.ltv_override_reason)
   AND (OLD.state <> 'DRAFT' OR NEW.state <> 'DRAFT') THEN
   RAISE EXCEPTION 'Only a draft can change its LTV exception' USING ERRCODE='23514';
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER loans_ltv_exception_guard BEFORE UPDATE ON loans_pawnloan
FOR EACH ROW EXECUTE FUNCTION loans_guard_ltv_exception();
CREATE FUNCTION loans_guard_approved_ltv_exception() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE e jsonb; c jsonb; l loans_pawnloan%ROWTYPE;
BEGIN
 c:=NEW.payload->'collateral_economics'; e:=c->'ltv_exception';
 SELECT * INTO l FROM loans_pawnloan WHERE id=NEW.loan_id AND workspace_id=NEW.workspace_id;
 IF e IS NOT NULL THEN
   IF jsonb_typeof(e) IS DISTINCT FROM 'object'
     OR NOT (e ?& ARRAY['profile','normal_ltv_ratio','approved_ltv_ratio','reason'])
     OR e->>'profile' IS DISTINCT FROM 'loan-ltv-exception/1'
     OR nullif(btrim(e->>'reason'),'') IS NULL
     OR NOT ((e->>'normal_ltv_ratio')::numeric>0
       AND (e->>'normal_ltv_ratio')::numeric<(e->>'approved_ltv_ratio')::numeric
       AND (e->>'approved_ltv_ratio')::numeric<=1)
     OR (e->>'approved_ltv_ratio')::numeric IS DISTINCT FROM (c->>'maximum_ltv_ratio')::numeric THEN
     RAISE EXCEPTION 'Invalid frozen LTV exception' USING ERRCODE='23514';
   END IF;
 END IF;
 IF NOT (NEW.payload ? 'restore') AND NOT (NEW.payload ? 'historical_approval') THEN
   IF (e IS NOT NULL) IS DISTINCT FROM (l.ltv_override_ratio IS NOT NULL)
      OR (e IS NOT NULL AND ((e->>'approved_ltv_ratio')::numeric IS DISTINCT FROM l.ltv_override_ratio
        OR e->>'reason' IS DISTINCT FROM l.ltv_override_reason
        OR NEW.approved_by_id IS NULL
        OR NEW.payload#>>'{ltv_exception_authorization,profile}' IS DISTINCT FROM 'loan-ltv-exception/1'
        OR (NEW.payload#>>'{ltv_exception_authorization,actor_id}')::bigint IS DISTINCT FROM NEW.approved_by_id
        OR nullif(NEW.payload#>>'{ltv_exception_authorization,actor_label}','') IS NULL
        OR nullif(NEW.payload#>>'{ltv_exception_authorization,authorized_at}','') IS NULL)) THEN
     RAISE EXCEPTION 'Approval must freeze the reviewed loan LTV exception' USING ERRCODE='23514';
   END IF;
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER loans_approved_ltv_exception_guard BEFORE INSERT ON loans_pawnloanapprovalsnapshot
FOR EACH ROW EXECUTE FUNCTION loans_guard_approved_ltv_exception();
"""

REVERSE = """
DO $$ BEGIN
 IF EXISTS (SELECT 1 FROM loans_pawnloan WHERE ltv_override_ratio IS NOT NULL)
 OR EXISTS (SELECT 1 FROM loans_pawnloanapprovalsnapshot WHERE payload#>'{collateral_economics,ltv_exception}' IS NOT NULL)
 THEN RAISE EXCEPTION 'Retained LTV exceptions require compatible readers'; END IF;
END $$;
DROP TRIGGER loans_approved_ltv_exception_guard ON loans_pawnloanapprovalsnapshot;
DROP FUNCTION loans_guard_approved_ltv_exception();
DROP TRIGGER loans_ltv_exception_guard ON loans_pawnloan;
DROP FUNCTION loans_guard_ltv_exception();
"""


class Migration(migrations.Migration):
    dependencies = [
        ("loans", "0094_number_at_approval"),
        ("orgs", "0011_loan_ltv_exception_permission"),
    ]
    operations = [
        migrations.AddField(
            model_name="pawnloan",
            name="ltv_override_ratio",
            field=models.DecimalField(
                max_digits=7, decimal_places=6, null=True, blank=True
            ),
        ),
        migrations.AddField(
            model_name="pawnloan",
            name="ltv_override_reason",
            field=models.CharField(max_length=500, blank=True, default=""),
        ),
        migrations.AddConstraint(
            model_name="pawnloan",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ltv_override_ratio__isnull=True, ltv_override_reason=""
                )
                | (
                    models.Q(ltv_override_ratio__gt=0, ltv_override_ratio__lte=1)
                    & ~models.Q(ltv_override_reason="")
                ),
                name="loans_pawn_ltv_exception_pair",
            ),
        ),
        migrations.RunSQL(GUARD, REVERSE),
    ]
