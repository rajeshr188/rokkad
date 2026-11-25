"""Allow an actual release day with no asserted handover time."""
from django.db import migrations

FORWARD = r"""
CREATE OR REPLACE FUNCTION loans_paper_release_guard() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN
              IF TG_TABLE_NAME = 'loans_pawnreleasebatch' THEN
                IF NEW.mode NOT IN ('COUNTER', 'PAPER') THEN RAISE EXCEPTION 'Invalid batch mode'; END IF;
              ELSIF TG_TABLE_NAME = 'loans_pawnreleasebatchline' THEN
                IF EXISTS (SELECT 1 FROM loans_pawnreleasebatch WHERE id=NEW.batch_id AND mode='PAPER')
                   AND btrim(NEW.paid_by) = '' AND NOT EXISTS (SELECT 1 FROM loans_pawnreleasebatch b JOIN loans_pawnloanrelease r ON r.id=NEW.release_id JOIN loans_pawnloanevent e ON e.id=r.loan_event_id
 WHERE b.id=NEW.batch_id AND b.mode='PAPER' AND b.workspace_id=NEW.workspace_id AND r.workspace_id=NEW.workspace_id
 AND e.workspace_id=NEW.workspace_id AND e.payload#>>'{release,paper_closure,profile}'='recorded-history-closure/1'
 AND e.payload#>>'{release,paper_closure,closure_basis}'='PAPER_SETTLEMENT'
 AND e.payload#>>'{release,paper_closure,batch_id}'=NEW.batch_id::text) THEN RAISE EXCEPTION 'Paper closure payer required'; END IF;
              ELSIF NEW.returned_at IS NULL THEN
                IF NOT EXISTS (SELECT 1 FROM loans_pawnloanrelease r JOIN loans_pawnloanevent e ON e.id=r.loan_event_id
                    WHERE r.id=NEW.release_id AND e.payload->'release'->'paper_closure'->>'date_precision'='DAY')
                AND NOT EXISTS (
                    SELECT 1 FROM loans_pawnloanrelease r
                    JOIN loans_pawncollateralitem item ON item.id = NEW.collateral_item_id
                    WHERE r.id = NEW.release_id AND r.workspace_id = NEW.workspace_id
                      AND item.workspace_id = NEW.workspace_id AND item.loan_id = r.loan_id
                      AND r.loan_event_id IS NULL
                      AND r.valuation_snapshot->>'profile' IN (
                          'current-state-release/1', 'simple-business-data-release/1'
                      )
                      AND r.valuation_snapshot->>'date_precision' = 'DAY'
                )
                THEN RAISE EXCEPTION 'Date-only return requires a dated release record'; END IF;
              END IF;
              RETURN NEW;
            END $$;
"""

REVERSE = r"""

DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM loans_pawnloanreleaseitem item
        JOIN loans_pawnloanrelease r ON r.id = item.release_id
        WHERE item.returned_at IS NULL AND r.loan_event_id IS NULL
    ) THEN
        RAISE EXCEPTION 'Date-only current-state releases require migration 0113';
    END IF;
END $$;
CREATE OR REPLACE FUNCTION loans_paper_release_guard() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN
              IF TG_TABLE_NAME = 'loans_pawnreleasebatch' THEN
                IF NEW.mode NOT IN ('COUNTER', 'PAPER') THEN RAISE EXCEPTION 'Invalid batch mode'; END IF;
              ELSIF TG_TABLE_NAME = 'loans_pawnreleasebatchline' THEN
                IF EXISTS (SELECT 1 FROM loans_pawnreleasebatch WHERE id=NEW.batch_id AND mode='PAPER')
                   AND btrim(NEW.paid_by) = '' AND NOT EXISTS (SELECT 1 FROM loans_pawnreleasebatch b JOIN loans_pawnloanrelease r ON r.id=NEW.release_id JOIN loans_pawnloanevent e ON e.id=r.loan_event_id
 WHERE b.id=NEW.batch_id AND b.mode='PAPER' AND b.workspace_id=NEW.workspace_id AND r.workspace_id=NEW.workspace_id
 AND e.workspace_id=NEW.workspace_id AND e.payload#>>'{release,paper_closure,profile}'='recorded-history-closure/1'
 AND e.payload#>>'{release,paper_closure,closure_basis}'='PAPER_SETTLEMENT'
 AND e.payload#>>'{release,paper_closure,batch_id}'=NEW.batch_id::text) THEN RAISE EXCEPTION 'Paper closure payer required'; END IF;
              ELSIF NEW.returned_at IS NULL THEN
                IF NOT EXISTS (SELECT 1 FROM loans_pawnloanrelease r JOIN loans_pawnloanevent e ON e.id=r.loan_event_id
                    WHERE r.id=NEW.release_id AND e.payload->'release'->'paper_closure'->>'date_precision'='DAY')
                THEN RAISE EXCEPTION 'Date-only return requires paper closure evidence'; END IF;
              END IF;
              RETURN NEW;
            END $$;
"""


class Migration(migrations.Migration):
    dependencies = [("loans", "0112_simple_workbook_closed_positions")]
    operations = [migrations.RunSQL(FORWARD, REVERSE)]
