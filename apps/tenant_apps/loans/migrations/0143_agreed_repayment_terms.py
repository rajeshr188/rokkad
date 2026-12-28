"""Freeze schedule inputs from the original version, including retired agreements."""

from django.db import migrations, models

FORWARD = """
CREATE FUNCTION loans_repayment_terms(v loans_loanproductversion) RETURNS jsonb
LANGUAGE sql IMMUTABLE STRICT AS $$
    SELECT jsonb_build_object(
        'repayment_structure', v.repayment_structure,
        'amortisation_method', v.amortisation_method,
        'payment_frequency', v.payment_frequency,
        'extra_payment_rule', v.extra_payment_rule,
        'operational_grace_days', v.operational_grace_days,
        'calculation_contract_version', v.calculation_contract_version
    )
$$;

-- Fail rather than silently backfilling a filtered subset under forced RLS.
DO $$
BEGIN
    IF row_security_active('loans_pawnloan') OR row_security_active('loans_loanproductversion')
       OR row_security_active('loans_loanproduct') THEN
        RAISE EXCEPTION 'Agreement backfill requires the owner migration role with unfiltered reads';
    END IF;
END $$;

UPDATE loans_pawnloan l
SET agreed_repayment_terms = loans_repayment_terms(v)
FROM loans_loanproductversion v JOIN loans_loanproduct p
  ON p.id = v.product_id AND p.workspace_id = v.workspace_id
WHERE l.product_version_id = v.id AND l.workspace_id = v.workspace_id;

DO $$
BEGIN
    IF EXISTS (
        SELECT FROM loans_pawnloan l
        LEFT JOIN loans_loanproductversion v ON v.id = l.product_version_id
        WHERE l.product_version_id IS NOT NULL AND (
            l.agreed_repayment_terms IS NULL OR
            l.agreed_repayment_terms IS DISTINCT FROM loans_repayment_terms(v)
        )
    ) THEN
        RAISE EXCEPTION 'Missing or mismatched repayment evidence';
    END IF;
END $$;
SET CONSTRAINTS ALL IMMEDIATE;

CREATE FUNCTION loans_freeze_repayment_terms() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE
    expected jsonb;
BEGIN
    IF TG_OP = 'UPDATE' AND NEW.product_version_id IS NOT DISTINCT FROM OLD.product_version_id THEN
        IF NEW.agreed_repayment_terms IS DISTINCT FROM OLD.agreed_repayment_terms THEN
            RAISE EXCEPTION 'Saved repayment terms are immutable' USING ERRCODE = '23514';
        END IF;
        RETURN NEW;
    END IF;
    -- The number-stage guard separately prohibits rebinding issued agreements.
    IF NEW.product_version_id IS NOT NULL THEN
        SELECT loans_repayment_terms(v) INTO expected
        FROM loans_loanproductversion v JOIN loans_loanproduct p
          ON p.id = v.product_id AND p.workspace_id = v.workspace_id
        WHERE v.id = NEW.product_version_id AND v.workspace_id = NEW.workspace_id;
        IF NOT FOUND THEN
            RAISE EXCEPTION 'Missing Workspace repayment terms' USING ERRCODE = '23514';
        END IF;
    END IF;
    IF TG_OP = 'INSERT' AND NEW.agreed_repayment_terms IS NOT NULL
       AND NEW.agreed_repayment_terms IS DISTINCT FROM expected THEN
        RAISE EXCEPTION 'Repayment terms disagree with source' USING ERRCODE = '23514';
    END IF;
    NEW.agreed_repayment_terms := expected;
    RETURN NEW;
END $$;
CREATE TRIGGER loans_freeze_repayment_terms
BEFORE INSERT OR UPDATE OF product_version_id, agreed_repayment_terms ON loans_pawnloan
FOR EACH ROW EXECUTE FUNCTION loans_freeze_repayment_terms();
"""

REVERSE = """
DROP TRIGGER loans_freeze_repayment_terms ON loans_pawnloan;
DROP FUNCTION loans_freeze_repayment_terms();
DROP FUNCTION loans_repayment_terms(loans_loanproductversion);
"""


class Migration(migrations.Migration):
    dependencies = [("loans", "0142_audit_controls")]
    operations = [
        migrations.AddField(
            model_name="pawnloan",
            name="agreed_repayment_terms",
            # A plain db_default=None stores JSON null on unbound older loans.
            field=models.JSONField(
                blank=True,
                db_default=models.Value(None, output_field=models.TextField()),
                default=None,
                editable=False,
                null=True,
            ),
        ),
        migrations.RunSQL(FORWARD, REVERSE),
    ]
