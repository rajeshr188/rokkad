"""Allow an accepted closed position to receive its exact derived ticket identity."""

from importlib import import_module

from django.db import migrations


PREVIOUS_GUARD = import_module(
    "apps.tenant_apps.loans.migrations.0082_party_merge_borrowers"
).NEW_CLOSED

CLOSED_POSITION_CHECK = "IF OLD.is_imported_closed_position OR NEW.is_imported_closed_position THEN"
UPDATED_GUARD = PREVIOUS_GUARD.replace(
    CLOSED_POSITION_CHECK,
    """
 IF OLD.is_imported_closed_position AND NEW.is_imported_closed_position
   AND OLD.sequence_number IS NULL AND NEW.sequence_number > 0
   AND OLD.loan_date IS NOT NULL
   AND (to_jsonb(NEW)-'sequence_number')=(to_jsonb(OLD)-'sequence_number')
   AND EXISTS (
      SELECT 1 FROM loans_loannumbersequence s
      WHERE s.workspace_id=OLD.workspace_id AND s.series_id=OLD.series_id
        AND s.document_kind='PAWN_LOAN' AND s.is_active AND NOT s.chronological
        AND NEW.sequence_number <= s.maximum_number
        AND OLD.loan_number = s.prefix || lpad(
          NEW.sequence_number::text,
          greatest(s.width, length(NEW.sequence_number::text)),
          '0'
        )
   )
 THEN RETURN NEW; END IF;
 """ + CLOSED_POSITION_CHECK,
)


class Migration(migrations.Migration):
    dependencies = [("loans", "0129_auction_later_remittance")]
    operations = [migrations.RunSQL(UPDATED_GUARD, PREVIOUS_GUARD)]
