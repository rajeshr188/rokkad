"""Keep historical schedule identities and RLS, retire catalogue administration."""

from django.conf import settings
from django.db import migrations, models

COPY = """
DO $$
BEGIN
    IF row_security_active('loans_legacyrepaymentterms') OR row_security_active('loans_loanproduct')
       OR row_security_active('loans_pawnloan') THEN
        RAISE EXCEPTION 'Schedule conversion requires the unfiltered migration owner';
    END IF;
    IF EXISTS (
        SELECT FROM loans_loanproduct p WHERE NOT EXISTS (
            SELECT FROM loans_legacyrepaymentterms v
            WHERE v.product_id=p.id AND v.workspace_id=p.workspace_id
        )
    ) THEN
        RAISE EXCEPTION 'Unversioned catalogue evidence requires review before conversion';
    END IF;
    IF EXISTS (
        SELECT FROM loans_pawnloan l
        LEFT JOIN loans_legacyrepaymentterms v
          ON v.id=l.product_version_id AND v.workspace_id=l.workspace_id
        WHERE (l.product_version_id IS NULL) <> (l.agreed_repayment_terms IS NULL)
           OR l.agreed_repayment_terms IS DISTINCT FROM loans_repayment_terms(v)
    ) THEN
        RAISE EXCEPTION 'Repayment evidence must reconcile before catalogue retirement';
    END IF;
END $$;
UPDATE loans_legacyrepaymentterms v
SET code=p.code, name=p.name, is_active=p.is_active,
    source_catalogue_id=p.id, source_created_at=p.created_at,
    source_updated_at=p.updated_at, source_created_by_id=p.created_by_id,
    source_updated_by_id=p.updated_by_id
FROM loans_loanproduct p
WHERE p.id=v.product_id AND p.workspace_id=v.workspace_id;
DO $$
BEGIN
    IF EXISTS (
        SELECT FROM loans_legacyrepaymentterms v
        LEFT JOIN loans_loanproduct p ON p.id=v.product_id
        WHERE p.id IS NULL OR v.workspace_id <> p.workspace_id OR
          (v.source_catalogue_id,v.code,v.name,v.is_active,v.source_created_at,
           v.source_updated_at,v.source_created_by_id,v.source_updated_by_id)
          IS DISTINCT FROM
          (p.id,p.code,p.name,p.is_active,p.created_at,p.updated_at,p.created_by_id,p.updated_by_id)
    ) THEN
        RAISE EXCEPTION 'Schedule provenance did not reconcile';
    END IF;
    IF NOT EXISTS (
        SELECT FROM pg_class WHERE oid='loans_legacyrepaymentterms'::regclass
          AND relrowsecurity AND relforcerowsecurity
    ) THEN
        RAISE EXCEPTION 'Forced RLS missing on historical terms';
    END IF;
END $$;
SET CONSTRAINTS ALL IMMEDIATE;
DROP TRIGGER loans_freeze_repayment_terms ON loans_pawnloan;
DROP FUNCTION loans_freeze_repayment_terms();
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
        FROM loans_legacyrepaymentterms v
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

TERMS = "legacyrepaymentterms"


def actor():
    return models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )


class Migration(migrations.Migration):
    dependencies = [("loans", "0143_agreed_repayment_terms")]
    operations = [
        migrations.RenameModel("LoanProductVersion", "LegacyRepaymentTerms"),
        migrations.AddField(TERMS, "code", models.CharField(max_length=40, null=True)),
        migrations.AddField(TERMS, "name", models.CharField(max_length=120, null=True)),
        migrations.AddField(TERMS, "is_active", models.BooleanField(default=True)),
        migrations.AddField(
            TERMS,
            "source_catalogue_id",
            models.BigIntegerField(blank=True, editable=False, null=True),
        ),
        migrations.AddField(
            TERMS,
            "source_created_at",
            models.DateTimeField(blank=True, editable=False, null=True),
        ),
        migrations.AddField(
            TERMS,
            "source_updated_at",
            models.DateTimeField(blank=True, editable=False, null=True),
        ),
        migrations.AddField(TERMS, "source_created_by", actor()),
        migrations.AddField(TERMS, "source_updated_by", actor()),
        migrations.RunSQL(COPY),
        migrations.AlterField(TERMS, "code", models.CharField(max_length=40)),
        migrations.AlterField(TERMS, "name", models.CharField(max_length=120)),
        migrations.AlterField(TERMS, "created_by", actor()),
        migrations.AlterModelOptions(
            TERMS, {"ordering": ("workspace_id", "code", "version")}
        ),
        migrations.RemoveIndex(TERMS, "loans_product_ready_idx"),
        migrations.RemoveConstraint(TERMS, "loans_product_version_uniq"),
        migrations.RemoveConstraint(TERMS, "loans_product_one_active_uniq"),
        migrations.RemoveConstraint(TERMS, "loans_product_tenor_range_valid"),
        migrations.RemoveConstraint(TERMS, "loans_product_grace_reasonable"),
        migrations.AddConstraint(
            TERMS,
            models.UniqueConstraint(
                fields=("workspace", "code", "version"), name="loans_legacy_terms_uniq"
            ),
        ),
        migrations.AddConstraint(
            TERMS,
            models.UniqueConstraint(
                fields=("workspace", "code"),
                condition=models.Q(status="ACTIVE"),
                name="loans_legacy_one_active_uniq",
            ),
        ),
        migrations.AddConstraint(
            TERMS,
            models.CheckConstraint(
                condition=models.Q(
                    maximum_tenor_months__gte=models.F("minimum_tenor_months")
                ),
                name="loans_legacy_tenor_range",
            ),
        ),
        migrations.AddConstraint(
            TERMS,
            models.CheckConstraint(
                condition=models.Q(operational_grace_days__lte=30),
                name="loans_legacy_grace_days",
            ),
        ),
        migrations.AddIndex(
            TERMS,
            models.Index(
                fields=("workspace", "status", "available_from"),
                name="loans_legacy_terms_idx",
            ),
        ),
        migrations.RemoveField(TERMS, "product"),
        migrations.DeleteModel("LoanProduct"),
    ]
