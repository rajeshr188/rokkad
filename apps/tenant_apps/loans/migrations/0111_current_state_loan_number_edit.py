"""Allow an audited current-state correction of a loan's register number."""

from importlib import import_module

from django.db import migrations


BASE = import_module("apps.tenant_apps.loans.migrations.0094_number_at_approval")
REVERSE = BASE.FORWARD.split("CREATE TRIGGER loans_number_stage_guard")[0].replace(
    "CREATE FUNCTION", "CREATE OR REPLACE FUNCTION", 1
)
FORWARD = REVERSE.replace(
    "     IF OLD.state <> 'ACTIVE' OR NEW.state <> 'ACTIVE'",
    """     IF NOT (
       OLD.state = 'ACTIVE' AND NEW.state = 'ACTIVE'
       AND EXISTS (
         SELECT 1 FROM loans_pawnloancurrentbalance AS b
         JOIN loans_loanchangelog AS c ON c.loan_id=b.loan_id AND c.workspace_id=b.workspace_id
         WHERE b.loan_id=OLD.id AND b.workspace_id=OLD.workspace_id
           AND b.source='CURRENT_STATE'
           AND c.event_kind='CURRENT_STATE_CORRECTED' AND c.actor_id=NEW.updated_by_id
           AND c.metadata->>'profile'='current-state-loan-edit/1'
           AND c.metadata#>>'{before,loan_number}'=OLD.loan_number
           AND c.metadata#>>'{after,loan_number}'=NEW.loan_number
           AND c.metadata->>'balance_revision'=(b.revision+1)::text
       )
     ) AND (OLD.state <> 'ACTIVE' OR NEW.state <> 'ACTIVE'""",
).replace(
    "AND l.action='PRINT') THEN",
    "AND l.action='PRINT')) THEN",
)
assert FORWARD != REVERSE


class Migration(migrations.Migration):
    dependencies = [("loans", "0110_current_state_renewal")]
    operations = [migrations.RunSQL(FORWARD, REVERSE)]
