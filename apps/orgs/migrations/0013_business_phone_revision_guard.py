from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("orgs", "0012_company_business_phone_company_phone_revision_and_more")]
    operations = [migrations.RunSQL("""
CREATE FUNCTION orgs_business_phone_revision_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF (NEW.business_phone,NEW.whatsapp_phone) IS DISTINCT FROM (OLD.business_phone,OLD.whatsapp_phone)
 THEN NEW.phone_revision := OLD.phone_revision+1;
 ELSE NEW.phone_revision := OLD.phone_revision; END IF;
 RETURN NEW;
END; $$;
CREATE TRIGGER orgs_business_phone_revision_guard BEFORE UPDATE ON orgs_company
FOR EACH ROW EXECUTE FUNCTION orgs_business_phone_revision_guard();
""", """
DROP TRIGGER orgs_business_phone_revision_guard ON orgs_company;
DROP FUNCTION orgs_business_phone_revision_guard();
""")]
