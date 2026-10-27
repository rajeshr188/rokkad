from django.db import migrations

from apps.tenancy.rls import EnableWorkspaceRLS


SQL = """
CREATE UNIQUE INDEX party_phone_party_workspace ON party_party(id, workspace_id);
CREATE UNIQUE INDEX party_phone_contact_workspace ON party_partycontactmethod(id, workspace_id);
ALTER TABLE party_partyphonechallenge ADD CONSTRAINT party_phone_challenge_party_ws
 FOREIGN KEY (party_id,workspace_id) REFERENCES party_party(id,workspace_id) DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE party_partyphonechallenge ADD CONSTRAINT party_phone_challenge_contact_ws
 FOREIGN KEY (contact_id,workspace_id) REFERENCES party_partycontactmethod(id,workspace_id) DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE party_partycontactconsent ADD CONSTRAINT party_phone_consent_party_ws
 FOREIGN KEY (party_id,workspace_id) REFERENCES party_party(id,workspace_id) DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE party_partycontactconsent ADD CONSTRAINT party_phone_consent_contact_ws
 FOREIGN KEY (contact_id,workspace_id) REFERENCES party_partycontactmethod(id,workspace_id) DEFERRABLE INITIALLY DEFERRED;
CREATE FUNCTION party_phone_revision_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF (NEW.value, NEW.contact_type, NEW.party_id) IS DISTINCT FROM (OLD.value, OLD.contact_type, OLD.party_id) THEN
  NEW.phone_revision := OLD.phone_revision + 1;
  NEW.is_verified := FALSE;
 ELSE NEW.phone_revision := OLD.phone_revision;
 END IF;
 RETURN NEW;
END; $$;
CREATE TRIGGER party_phone_revision_guard BEFORE UPDATE ON party_partycontactmethod
FOR EACH ROW EXECUTE FUNCTION party_phone_revision_guard();

CREATE FUNCTION party_phone_evidence_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF TG_OP='DELETE' THEN RAISE EXCEPTION 'Phone evidence is retained'; END IF;
 IF TG_OP='UPDATE' THEN
  IF TG_TABLE_NAME='party_partycontactconsent' THEN RAISE EXCEPTION 'Consent evidence is append-only'; END IF;
  IF (NEW.id, NEW.workspace_id, NEW.party_id, NEW.contact_id, NEW.phone, NEW.phone_revision,
      NEW.channel, NEW.relationship, NEW.requested_by_id, NEW.code_digest, NEW.issued_at,
      NEW.expires_at, NEW.sender_phone_id, NEW.sender_revision, NEW.sender_business_revision)
     IS DISTINCT FROM
     (OLD.id, OLD.workspace_id, OLD.party_id, OLD.contact_id, OLD.phone, OLD.phone_revision,
      OLD.channel, OLD.relationship, OLD.requested_by_id, OLD.code_digest, OLD.issued_at,
      OLD.expires_at, OLD.sender_phone_id, OLD.sender_revision, OLD.sender_business_revision)
  THEN RAISE EXCEPTION 'Phone challenge source is immutable'; END IF;
  IF NEW.guesses <> OLD.guesses + 1 OR NEW.guesses > 5 OR
    (OLD.verified_at IS NOT NULL AND (NEW.verified_at,NEW.guesses) IS DISTINCT FROM (OLD.verified_at,OLD.guesses))
  THEN RAISE EXCEPTION 'Phone proof cannot be replayed or reset'; END IF;
 ELSE
  IF TG_TABLE_NAME='party_partyphonechallenge' THEN
   IF NEW.verified_at IS NOT NULL OR NEW.guesses <> 0 THEN RAISE EXCEPTION 'New challenge requires an unconsumed state'; END IF;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM party_partycontactmethod c WHERE c.id=NEW.contact_id
      AND c.workspace_id=NEW.workspace_id AND c.party_id=NEW.party_id
      AND c.phone_revision=NEW.phone_revision AND c.contact_type IN ('PHONE','MOBILE','WHATSAPP'))
  THEN RAISE EXCEPTION 'Phone evidence requires its exact current Workspace contact'; END IF;
 END IF;
 IF NEW.channel <> 'WHATSAPP' OR NEW.relationship NOT IN ('self','representative') OR NEW.phone !~ '^\\+[1-9][0-9]{6,14}$'
 THEN RAISE EXCEPTION 'Invalid phone evidence'; END IF;
 IF TG_TABLE_NAME='party_partycontactconsent' THEN
  IF NOT ((NEW.source='attended' AND NEW.recorded_by_id IS NOT NULL AND NEW.provider_event_id='') OR
          (NEW.source='customer_whatsapp' AND NEW.recorded_by_id IS NULL AND NOT NEW.granted AND NEW.channel='WHATSAPP' AND NEW.provider_event_id<>''))
  THEN RAISE EXCEPTION 'Invalid consent source'; END IF;
  IF NEW.purpose <> 'requested_documents' OR NEW.text_version <> 'requested-documents-v1'
  THEN RAISE EXCEPTION 'Unsupported messaging choice'; END IF;
 ELSE
  IF NEW.guesses > 5 OR NEW.expires_at <= NEW.issued_at OR
     (NEW.verified_at IS NOT NULL AND (NEW.verified_at < NEW.issued_at OR NEW.verified_at > NEW.expires_at))
  THEN RAISE EXCEPTION 'Invalid phone challenge lifecycle'; END IF;
 END IF;
 RETURN NEW;
END; $$;
CREATE TRIGGER party_phone_challenge_guard BEFORE INSERT OR UPDATE OR DELETE ON party_partyphonechallenge
FOR EACH ROW EXECUTE FUNCTION party_phone_evidence_guard();
CREATE TRIGGER party_phone_consent_guard BEFORE INSERT OR UPDATE OR DELETE ON party_partycontactconsent
FOR EACH ROW EXECUTE FUNCTION party_phone_evidence_guard();
"""

REVERSE = """
DROP TRIGGER party_phone_consent_guard ON party_partycontactconsent;
DROP TRIGGER party_phone_challenge_guard ON party_partyphonechallenge;
DROP FUNCTION party_phone_evidence_guard();
DROP TRIGGER party_phone_revision_guard ON party_partycontactmethod;
DROP FUNCTION party_phone_revision_guard();
ALTER TABLE party_partycontactconsent DROP CONSTRAINT party_phone_consent_contact_ws;
ALTER TABLE party_partycontactconsent DROP CONSTRAINT party_phone_consent_party_ws;
ALTER TABLE party_partyphonechallenge DROP CONSTRAINT party_phone_challenge_contact_ws;
ALTER TABLE party_partyphonechallenge DROP CONSTRAINT party_phone_challenge_party_ws;
DROP INDEX party_phone_contact_workspace;
DROP INDEX party_phone_party_workspace;
"""


def prevent_populated_reverse(apps, schema_editor):
    from apps.tenancy.context import workspace_context

    # Global reads can silently see zero under forced RLS; inspect every scope.
    for workspace_id in apps.get_model("orgs", "Company")._base_manager.order_by("pk").values_list("pk", flat=True):
        with workspace_context(workspace_id):
            for name in ("PartyPhoneChallenge", "PartyContactConsent"):
                if apps.get_model("party", name).objects.filter(workspace_id=workspace_id).exists():
                    raise RuntimeError("Retained customer phone evidence blocks schema downgrade")


class Migration(migrations.Migration):
    dependencies = [("party", "0007_partycontactmethod_phone_revision_and_more")]
    operations = [EnableWorkspaceRLS("PartyPhoneChallenge"), EnableWorkspaceRLS("PartyContactConsent"), migrations.RunSQL(SQL, REVERSE), migrations.RunPython(migrations.RunPython.noop, prevent_populated_reverse)]
