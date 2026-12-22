"""Keep older origin checks and admit signed owner copies of ordinary loans."""
from importlib import import_module
from django.db import migrations, models

OLD = import_module("apps.tenant_apps.data_portability.migrations.0032_entry_preference_profile").NEW
NEW = OLD.replace("'rokkad-business-package/5')","'rokkad-business-package/5','rokkad-business-package/6')").replace(
    "OR NOT EXISTS (SELECT 1 FROM loans_historicalloanimport h WHERE h.workspace_id=NEW.workspace_id AND h.loan_id=(item::text)::bigint)",
    """OR (CASE WHEN NEW.summary->>'profile'='rokkad-business-package/6'
    THEN NOT EXISTS (SELECT 1 FROM loans_pawnloan p WHERE p.workspace_id=NEW.workspace_id AND p.id=(item::text)::bigint)
    ELSE NOT EXISTS (SELECT 1 FROM loans_historicalloanimport h WHERE h.workspace_id=NEW.workspace_id AND h.loan_id=(item::text)::bigint) END)""")
assert "FROM loans_pawnloan" in NEW and "package/6')" in NEW


class Migration(migrations.Migration):
    dependencies=[("data_portability","0035_simple_business_workbook_job"),("loans","0137_earlier_unknown_rules")]
    operations=[
        migrations.AlterField(model_name="simplebusinessworkbookjob",name="operation",field=models.CharField(choices=[("EXPORT","Export"),("IMPORT","Import"),("PREVIEW","Preview"),("COPY","Business copy"),("CHECK","Check copy"),("RESTORE","Restore copy")],max_length=8)),
        migrations.RunSQL(NEW,"""DO $$ BEGIN
        IF EXISTS (SELECT 1 FROM data_portability_businesspackagereceipt WHERE summary->>'profile'='rokkad-business-package/6')
        THEN RAISE EXCEPTION 'Retained owner copies must remain supported'; END IF;
        END; $$;"""+OLD)]
