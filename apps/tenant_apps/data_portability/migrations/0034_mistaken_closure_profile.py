"""Add the explicit whole-closure correction transfer boundary."""
from importlib import import_module
from django.db import migrations

OLD = import_module("apps.tenant_apps.data_portability.migrations.0033_loan_ltv_exception_profile").NEW
NEW = OLD.replace("'loan-servicing-bundle/9',", "'loan-servicing-bundle/9','loan-servicing-bundle/10',")
assert NEW != OLD


class Migration(migrations.Migration):
    dependencies = [("data_portability", "0033_loan_ltv_exception_profile"), ("loans", "0101_mistaken_closure_evidence")]
    operations = [migrations.RunSQL(NEW, """
      DO $$ BEGIN
        IF EXISTS (SELECT 1 FROM data_portability_loanrestorebatch WHERE profile='loan-servicing-bundle/10')
        THEN RAISE EXCEPTION 'Retained whole-closure restores require compatible readers'; END IF;
      END $$;
    """ + OLD)]
