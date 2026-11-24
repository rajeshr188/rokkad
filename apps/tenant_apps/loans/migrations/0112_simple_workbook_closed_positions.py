"""Allow a zero accepted balance to support a restored closed position."""

from importlib import import_module

from django.db import migrations


PREVIOUS = import_module(
    "apps.tenant_apps.loans.migrations.0068_compact_closed_position_evidence"
).NEW_COMPLETE
ANCHOR = " IF NOT l.is_imported_closed_position THEN RETURN NEW; END IF;"
CURRENT_STATE = """
 IF EXISTS (
  SELECT 1 FROM loans_pawnloancurrentbalance b
   WHERE b.loan_id=l.id AND b.workspace_id=l.workspace_id
    AND b.source='CURRENT_STATE'
    AND b.source_fingerprint='simple-business-import-closed-position'
    AND b.principal_outstanding=0 AND b.interest_outstanding=0 AND b.fees_outstanding=0
 ) THEN RETURN NEW; END IF;"""
FORWARD = PREVIOUS.replace(ANCHOR, ANCHOR + CURRENT_STATE, 1)
assert FORWARD != PREVIOUS


class Migration(migrations.Migration):
    dependencies = [("loans", "0111_current_state_loan_number_edit")]
    operations = [migrations.RunSQL(FORWARD, PREVIOUS)]
