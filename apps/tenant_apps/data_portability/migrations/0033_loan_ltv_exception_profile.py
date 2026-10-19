"""Carry approved lending exceptions without changing earlier portable meanings."""

from importlib import import_module
from django.db import migrations

OLD = import_module(
    "apps.tenant_apps.data_portability.migrations.0031_aggregate_correction_profile"
).NEW
NEW = OLD.replace(
    "'loan-servicing-bundle/8',", "'loan-servicing-bundle/8','loan-servicing-bundle/9',"
)
assert NEW != OLD


class Migration(migrations.Migration):
    dependencies = [
        ("data_portability", "0032_entry_preference_profile"),
        ("loans", "0095_loan_ltv_exception"),
    ]
    operations = [
        migrations.RunSQL(
            NEW,
            """
      DO $$ BEGIN
        IF EXISTS (SELECT 1 FROM data_portability_loanrestorebatch WHERE profile='loan-servicing-bundle/9')
        THEN RAISE EXCEPTION 'Retained LTV exception restores require compatible readers'; END IF;
      END $$;
    """ + OLD,
        )
    ]
