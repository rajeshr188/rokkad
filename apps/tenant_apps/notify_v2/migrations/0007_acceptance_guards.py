from django.db import migrations
from apps.tenancy.rls import EnableWorkspaceRLS


FORWARD = """
CREATE OR REPLACE FUNCTION notify_v2_sender_identity_revision_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF (NEW.api_version,NEW.phone_number_id,NEW.business_account_id,NEW.access_token_ciphertext,NEW.app_secret_ciphertext,
     NEW.webhook_verify_token_ciphertext,NEW.is_enabled)
  IS DISTINCT FROM
    (OLD.api_version,OLD.phone_number_id,OLD.business_account_id,OLD.access_token_ciphertext,OLD.app_secret_ciphertext,
     OLD.webhook_verify_token_ciphertext,OLD.is_enabled)
 THEN
  NEW.configuration_revision := OLD.configuration_revision+1;
  NEW.verified_phone := '';
  NEW.verified_business_revision := 0;
  NEW.verified_configuration_revision := 0;
  NEW.identity_checked_at := NULL;
  NEW.callback_verified_revision := 0;
  NEW.callback_verified_at := NULL;
 ELSE NEW.configuration_revision := OLD.configuration_revision; END IF;
 RETURN NEW;
END; $$;

CREATE UNIQUE INDEX notify_wa_integration_scope ON notify_v2_whatsappcloudintegration(id, workspace_id);
CREATE UNIQUE INDEX notify_wa_template_scope ON notify_v2_notificationtemplate(id, workspace_id);
CREATE UNIQUE INDEX notify_wa_job_scope ON notify_v2_notificationjob(id, workspace_id);
ALTER TABLE notify_v2_whatsappacceptancerun ADD CONSTRAINT notify_wa_run_integration_fk
 FOREIGN KEY (integration_id,workspace_id) REFERENCES notify_v2_whatsappcloudintegration(id,workspace_id) DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE notify_v2_whatsappacceptancerun ADD CONSTRAINT notify_wa_run_template_fk
 FOREIGN KEY (template_id,workspace_id) REFERENCES notify_v2_notificationtemplate(id,workspace_id) DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE notify_v2_whatsappacceptancerun ADD CONSTRAINT notify_wa_run_job_fk
 FOREIGN KEY (job_id,workspace_id) REFERENCES notify_v2_notificationjob(id,workspace_id) DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE notify_v2_whatsappacceptanceresult ADD CONSTRAINT notify_wa_result_run_fk
 FOREIGN KEY (run_id,workspace_id) REFERENCES notify_v2_whatsappacceptancerun(id,workspace_id) DEFERRABLE INITIALLY DEFERRED;

CREATE FUNCTION notify_wa_run_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF TG_OP='DELETE' THEN RAISE EXCEPTION 'WhatsApp test evidence is immutable'; END IF;
 IF TG_OP='UPDATE' THEN
  IF (to_jsonb(NEW)-'claimed_at'-'reserved_inr') IS DISTINCT FROM (to_jsonb(OLD)-'claimed_at'-'reserved_inr')
    OR OLD.claimed_at IS NOT NULL OR NEW.claimed_at IS NULL OR NEW.reserved_inr<=0
  THEN RAISE EXCEPTION 'Only one WhatsApp test claim is permitted'; END IF;
 ELSE
  IF NEW.claimed_at IS NOT NULL OR NEW.reserved_inr<>0 OR NEW.consent_version<>'connection-test-v1'
   OR NOT EXISTS (
     SELECT 1 FROM notify_v2_whatsappcloudintegration i JOIN orgs_company w ON w.id=i.workspace_id
     WHERE i.id=NEW.integration_id AND i.workspace_id=NEW.workspace_id AND i.is_enabled
      AND i.configuration_revision=NEW.configuration_revision
      AND i.phone_number_id=NEW.phone_number_id AND i.verified_phone=NEW.sender_phone
      AND i.verified_configuration_revision=i.configuration_revision
      AND i.verified_business_revision=w.phone_revision AND NEW.business_revision=w.phone_revision
      AND i.identity_checked_at IS NOT NULL AND i.callback_verified_at IS NOT NULL
      AND i.callback_verified_revision=i.configuration_revision
   ) OR NOT EXISTS (
     SELECT 1 FROM platform_whatsapp_contact c WHERE c.id=NEW.contact_id AND c.user_id=NEW.actor_id
      AND c.phone=NEW.recipient_phone AND c.revision=NEW.contact_revision AND c.state='verified'
   ) OR NOT EXISTS (
     SELECT 1 FROM notify_v2_notificationjob j JOIN notify_v2_notificationevent e ON e.id=j.event_id
     JOIN notify_v2_notificationrecipient r ON r.id=e.recipient_id
     JOIN notify_v2_notificationtemplate t ON t.id=j.template_id
     WHERE j.id=NEW.job_id AND j.workspace_id=NEW.workspace_id AND j.channel='WHATSAPP'
      AND j.status='QUEUED' AND j.template_id=NEW.template_id AND t.version=NEW.template_version
      AND t.workspace_id=NEW.workspace_id AND t.body_template=NEW.message_body
      AND e.source_app='notify_v2' AND e.source_model='WhatsAppAcceptanceRun'
      AND e.source_pk=NEW.id::text AND r.phone=NEW.recipient_phone
   ) THEN RAISE EXCEPTION 'WhatsApp test requires current same-Workspace source evidence'; END IF;
 END IF;
 RETURN NEW;
END; $$;
CREATE TRIGGER notify_wa_run_guard BEFORE INSERT OR UPDATE OR DELETE ON notify_v2_whatsappacceptancerun
 FOR EACH ROW EXECUTE FUNCTION notify_wa_run_guard();

CREATE FUNCTION notify_wa_result_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF TG_OP<>'INSERT' THEN RAISE EXCEPTION 'WhatsApp test outcomes are immutable'; END IF;
 IF NOT EXISTS (SELECT 1 FROM notify_v2_whatsappacceptancerun r
   JOIN notify_v2_notificationjob j ON j.id=r.job_id
   WHERE r.id=NEW.run_id AND r.workspace_id=NEW.workspace_id AND r.claimed_at IS NOT NULL
    AND ((NEW.outcome='accepted' AND NEW.provider_message_id<>'' AND j.provider_message_id=NEW.provider_message_id)
      OR (NEW.outcome='unknown' AND NEW.provider_message_id='')))
 THEN RAISE EXCEPTION 'WhatsApp outcome requires its committed claim and exact provider ID'; END IF;
 RETURN NEW;
END; $$;
CREATE TRIGGER notify_wa_result_guard BEFORE INSERT OR UPDATE OR DELETE ON notify_v2_whatsappacceptanceresult
 FOR EACH ROW EXECUTE FUNCTION notify_wa_result_guard();
"""

REVERSE = """
DROP TRIGGER notify_wa_result_guard ON notify_v2_whatsappacceptanceresult;
DROP FUNCTION notify_wa_result_guard();
DROP TRIGGER notify_wa_run_guard ON notify_v2_whatsappacceptancerun;
DROP FUNCTION notify_wa_run_guard();
ALTER TABLE notify_v2_whatsappacceptanceresult DROP CONSTRAINT notify_wa_result_run_fk;
ALTER TABLE notify_v2_whatsappacceptancerun DROP CONSTRAINT notify_wa_run_integration_fk;
ALTER TABLE notify_v2_whatsappacceptancerun DROP CONSTRAINT notify_wa_run_template_fk;
ALTER TABLE notify_v2_whatsappacceptancerun DROP CONSTRAINT notify_wa_run_job_fk;
DROP INDEX notify_wa_integration_scope;
DROP INDEX notify_wa_template_scope;
DROP INDEX notify_wa_job_scope;
CREATE OR REPLACE FUNCTION notify_v2_sender_identity_revision_guard() RETURNS trigger LANGUAGE plpgsql AS $$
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
"""


class Migration(migrations.Migration):
    dependencies = [("notify_v2", "0006_acceptance_evidence")]
    operations = [
        EnableWorkspaceRLS("WhatsAppAcceptanceRun"),
        EnableWorkspaceRLS("WhatsAppAcceptanceResult"),
        migrations.RunSQL(FORWARD, REVERSE),
    ]
