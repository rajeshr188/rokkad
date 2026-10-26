from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("notify_v2", "0004_whatsappcloudintegration_configuration_revision_and_more"),
        ("orgs", "0013_business_phone_revision_guard"),
    ]
    operations = [migrations.RunSQL("""
CREATE FUNCTION notify_v2_sender_identity_revision_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF (NEW.api_version,NEW.phone_number_id,NEW.access_token_ciphertext,NEW.app_secret_ciphertext,
     NEW.webhook_verify_token_ciphertext,NEW.is_enabled)
  IS DISTINCT FROM
    (OLD.api_version,OLD.phone_number_id,OLD.access_token_ciphertext,OLD.app_secret_ciphertext,
     OLD.webhook_verify_token_ciphertext,OLD.is_enabled)
 THEN
  NEW.configuration_revision := OLD.configuration_revision+1;
  NEW.verified_phone := '';
  NEW.verified_business_revision := 0;
  NEW.verified_configuration_revision := 0;
  NEW.identity_checked_at := NULL;
 ELSE NEW.configuration_revision := OLD.configuration_revision; END IF;
 RETURN NEW;
END; $$;
CREATE TRIGGER notify_v2_sender_identity_revision_guard BEFORE UPDATE ON notify_v2_whatsappcloudintegration
FOR EACH ROW EXECUTE FUNCTION notify_v2_sender_identity_revision_guard();
""", """
DROP TRIGGER notify_v2_sender_identity_revision_guard ON notify_v2_whatsappcloudintegration;
DROP FUNCTION notify_v2_sender_identity_revision_guard();
""")]
