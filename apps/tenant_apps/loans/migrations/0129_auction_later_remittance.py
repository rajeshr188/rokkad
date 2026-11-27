from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("loans", "0128_auction_surplus_evidence")]

    operations = [
        migrations.AddField(
            model_name="pawnloanauction",
            name="current_state_remittance",
            field=models.JSONField(blank=True, editable=False, null=True),
        ),
        migrations.RunSQL(
            """
            CREATE FUNCTION loans_auction_cash_evidence_guard() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN
                IF (OLD.current_state_sale IS NOT NULL AND
                    (TG_OP = 'DELETE' OR OLD.current_state_sale IS DISTINCT FROM NEW.current_state_sale))
                    OR (OLD.current_state_remittance IS NOT NULL AND
                    (TG_OP = 'DELETE' OR OLD.current_state_remittance IS DISTINCT FROM NEW.current_state_remittance)) THEN
                    RAISE EXCEPTION 'Auction sale and remittance evidence cannot be rewritten';
                END IF;
                IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
                RETURN NEW;
            END $$;
            CREATE TRIGGER loans_auction_cash_evidence_guard BEFORE UPDATE OR DELETE ON loans_pawnloanauction
                FOR EACH ROW EXECUTE FUNCTION loans_auction_cash_evidence_guard();
            """,
            """
            DROP TRIGGER loans_auction_cash_evidence_guard ON loans_pawnloanauction;
            DROP FUNCTION loans_auction_cash_evidence_guard();
            """,
        ),
    ]
